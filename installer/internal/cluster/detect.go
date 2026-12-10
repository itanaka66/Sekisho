// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

// Package cluster provides heuristic detection of the Kubernetes distribution.
package cluster

import (
	"context"
	"strings"

	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/tools/clientcmd"
)

// Type identifies the Kubernetes distribution.
type Type string

const (
	K3s     Type = "k3s"
	Generic Type = "generic"
)

// Detect examines the connected cluster and returns its distribution type.
// It falls back to Generic on any API error so callers can offer a manual override.
func Detect(kubeconfig string) (Type, error) {
	cfg, err := clientcmd.BuildConfigFromFlags("", kubeconfig)
	if err != nil {
		return Generic, err
	}
	cs, err := kubernetes.NewForConfig(cfg)
	if err != nil {
		return Generic, err
	}

	// Primary signal: "k3s" appears in the server GitVersion string.
	info, err := cs.ServerVersion()
	if err != nil {
		return Generic, err
	}
	if strings.Contains(strings.ToLower(info.GitVersion), "k3s") {
		return K3s, nil
	}

	// Secondary signal: Traefik DaemonSet in kube-system (default on k3s).
	pods, err := cs.CoreV1().Pods("kube-system").List(
		context.Background(),
		metav1.ListOptions{LabelSelector: "app.kubernetes.io/name=traefik"},
	)
	if err == nil && len(pods.Items) > 0 {
		return K3s, nil
	}

	return Generic, nil
}
