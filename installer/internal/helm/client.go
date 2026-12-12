// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

// Package helm wraps helm.sh/helm/v3 actions used by the Sekisho installer.
package helm

import (
	"context"
	"fmt"
	"io"
	"os"
	"time"

	"helm.sh/helm/v3/pkg/action"
	"helm.sh/helm/v3/pkg/chart/loader"
	"helm.sh/helm/v3/pkg/cli"
	"helm.sh/helm/v3/pkg/downloader"
	"helm.sh/helm/v3/pkg/getter"
	"helm.sh/helm/v3/pkg/release"

	corev1 "k8s.io/api/core/v1"
	k8serrors "k8s.io/apimachinery/pkg/api/errors"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/tools/clientcmd"

	"github.com/itanaka66/sekisho/internal/config"
)

// Client wraps helm actions scoped to a single namespace.
type Client struct {
	cfg        *action.Configuration
	namespace  string
	kubeconfig string
	out        io.Writer
}

// New returns a Client initialised for the given namespace.
// kubeconfig may be empty, in which case the standard lookup order applies
// ($KUBECONFIG env var, then ~/.kube/config).
func New(namespace, kubeconfig string, out io.Writer) (*Client, error) {
	settings := cli.New()
	if kubeconfig != "" {
		settings.KubeConfig = kubeconfig
	}

	cfg := new(action.Configuration)
	logf := func(format string, v ...interface{}) {}
	if err := cfg.Init(settings.RESTClientGetter(), namespace, os.Getenv("HELM_DRIVER"), logf); err != nil {
		return nil, fmt.Errorf("helm init (ns=%s): %w", namespace, err)
	}
	return &Client{cfg: cfg, namespace: namespace, kubeconfig: kubeconfig, out: out}, nil
}

// Install performs helm upgrade --install --wait, creating the namespace first if needed.
func (c *Client) Install(releaseName, chartPath string, vals map[string]interface{}) (*release.Release, error) {
	if err := c.ensureNamespace(); err != nil {
		return nil, fmt.Errorf("ensure namespace %q: %w", c.namespace, err)
	}

	// Fetch sub-chart tarballs before loading so loader.Load sees them.
	// DependencyUpdate on action.Upgrade is set after the chart is already
	// in memory and cannot add missing sub-charts; we must run the update
	// against the on-disk path first.
	if err := c.updateDependencies(chartPath); err != nil {
		return nil, fmt.Errorf("update chart dependencies %q: %w", chartPath, err)
	}

	chart, err := loader.Load(chartPath)
	if err != nil {
		return nil, fmt.Errorf("load chart %q: %w", chartPath, err)
	}

	up := action.NewUpgrade(c.cfg)
	up.Install = true
	up.Namespace = c.namespace
	up.Wait = true
	up.Timeout = 5 * time.Minute

	rel, err := up.Run(releaseName, chart, vals)
	if err != nil {
		return nil, fmt.Errorf("helm upgrade --install %s: %w", releaseName, err)
	}
	return rel, nil
}

// Status returns the helm release metadata for the named release.
func (c *Client) Status(releaseName string) (*release.Release, error) {
	return action.NewStatus(c.cfg).Run(releaseName)
}

// Uninstall removes the named release and waits for deletion.
func (c *Client) Uninstall(releaseName string) error {
	un := action.NewUninstall(c.cfg)
	un.Wait = true
	un.Timeout = 3 * time.Minute
	_, err := un.Run(releaseName)
	return err
}

// updateDependencies is the equivalent of `helm dependency update chartPath`.
// It downloads missing sub-chart tarballs into chartPath/charts/ so that
// loader.Load can embed them when it reads the chart from disk.
func (c *Client) updateDependencies(chartPath string) error {
	settings := cli.New()
	if c.kubeconfig != "" {
		settings.KubeConfig = c.kubeconfig
	}
	man := &downloader.Manager{
		Out:              c.out,
		ChartPath:        chartPath,
		Keyring:          "",
		SkipUpdate:       false,
		Getters:          getter.All(settings),
		RepositoryConfig: settings.RepositoryConfig,
		RepositoryCache:  settings.RepositoryCache,
	}
	return man.Update()
}

// ensureNamespace creates c.namespace if it does not already exist.
func (c *Client) ensureNamespace() error {
	restCfg, err := clientcmd.BuildConfigFromFlags("", c.kubeconfig)
	if err != nil {
		return err
	}
	cs, err := kubernetes.NewForConfig(restCfg)
	if err != nil {
		return err
	}
	_, err = cs.CoreV1().Namespaces().Get(context.Background(), c.namespace, metav1.GetOptions{})
	if err == nil {
		return nil // already exists
	}
	if !k8serrors.IsNotFound(err) {
		return err
	}
	ns := &corev1.Namespace{ObjectMeta: metav1.ObjectMeta{Name: c.namespace}}
	_, err = cs.CoreV1().Namespaces().Create(context.Background(), ns, metav1.CreateOptions{})
	if k8serrors.IsAlreadyExists(err) {
		return nil // race: created between Get and Create
	}
	return err
}

// ValuesFromConfig converts an InstallConfig into a Helm values map.
func ValuesFromConfig(ic *config.InstallConfig) map[string]interface{} {
	vals := map[string]interface{}{
		"ingress": map[string]interface{}{
			"controller": ic.IngressController,
			"nginx": map[string]interface{}{
				"enabled": ic.IngressController == "nginx",
			},
			"traefik": map[string]interface{}{
				"enabled": ic.IngressController == "traefik",
			},
		},
		"tls": map[string]interface{}{
			"mode": ic.TLSMode,
		},
		"certManager": map[string]interface{}{
			"enabled":     true,
			"installCRDs": true,
		},
		"networkPolicy": map[string]interface{}{
			"enabled": true,
		},
		"loadBalancer": map[string]interface{}{
			"mode": ic.LBMode,
			"metallb": map[string]interface{}{
				"enabled":     ic.LBMode == "metallb",
				"addressPool": vipCIDR(ic.VIPAddress),
			},
			"vip":       ic.VIPAddress,
			"nodeCount": ic.LBNodeCount,
		},
	}

	switch ic.TLSMode {
	case "letsencrypt":
		vals["tls"].(map[string]interface{})["letsencrypt"] = map[string]interface{}{
			"email":  ic.ACMEEmail,
			"server": ic.ACMEServer,
		}
	case "custom":
		vals["tls"].(map[string]interface{})["custom"] = map[string]interface{}{
			"certSecret": ic.CertFile,
		}
		// selfsigned: no extra values needed; the chart creates the SelfSigned issuer.
	}

	return vals
}

// vipCIDR converts a bare VIP address to a /32 CIDR for MetalLB's addressPool.
// Returns an empty string if vip is empty (none mode).
func vipCIDR(vip string) string {
	if vip == "" {
		return ""
	}
	return vip + "/32"
}
