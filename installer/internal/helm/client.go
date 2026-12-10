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
	"fmt"
	"io"
	"os"
	"time"

	"helm.sh/helm/v3/pkg/action"
	"helm.sh/helm/v3/pkg/chart/loader"
	"helm.sh/helm/v3/pkg/cli"
	"helm.sh/helm/v3/pkg/release"

	"github.com/itanaka66/sekisho/internal/config"
)

// Client wraps helm actions scoped to a single namespace.
type Client struct {
	cfg       *action.Configuration
	namespace string
	out       io.Writer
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
	logf := func(format string, v ...interface{}) {
		// Helm debug output is suppressed unless the caller redirects out explicitly.
	}
	if err := cfg.Init(settings.RESTClientGetter(), namespace, os.Getenv("HELM_DRIVER"), logf); err != nil {
		return nil, fmt.Errorf("helm init (ns=%s): %w", namespace, err)
	}
	return &Client{cfg: cfg, namespace: namespace, out: out}, nil
}

// Install performs helm upgrade --install --create-namespace --wait.
func (c *Client) Install(releaseName, chartPath string, vals map[string]interface{}) (*release.Release, error) {
	chart, err := loader.Load(chartPath)
	if err != nil {
		return nil, fmt.Errorf("load chart %q: %w", chartPath, err)
	}

	up := action.NewUpgrade(c.cfg)
	up.Install = true
	up.Namespace = c.namespace
	up.CreateNamespace = true
	up.Wait = true
	up.Timeout = 5 * time.Minute
	// Fetch sub-chart tarballs (ingress-nginx, cert-manager) if not present.
	up.DependencyUpdate = true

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
	}

	switch ic.TLSMode {
	case "letsencrypt":
		vals["tls"].(map[string]interface{})["letsencrypt"] = map[string]interface{}{
			"email":  ic.ACMEEmail,
			"server": ic.ACMEServer,
		}
	case "custom":
		vals["tls"].(map[string]interface{})["custom"] = map[string]interface{}{
			"certSecret": ic.CertFile, // installer creates the secret; this is a placeholder
		}
	// selfsigned: no extra values needed; the chart creates the SelfSigned issuer.
	}

	return vals
}
