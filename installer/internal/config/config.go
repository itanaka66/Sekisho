// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

// Package config defines the installation parameters gathered from the user.
package config

// InstallConfig holds every parameter that drives a Sekisho installation.
type InstallConfig struct {
	// ClusterType is "k3s" or "generic".
	ClusterType string
	// IngressController is "nginx" or "traefik".
	IngressController string
	// TLSMode is "letsencrypt" or "custom".
	TLSMode string
	// ACMEEmail is the Let's Encrypt registration address (letsencrypt mode only).
	ACMEEmail string
	// ACMEServer is "prod" or "staging".
	ACMEServer string
	// CertFile is the path to a PEM certificate file (custom mode only).
	CertFile string
	// KeyFile is the path to the matching PEM private key (custom mode only).
	KeyFile string
	// DeployHonmaru controls whether the Honmaru sample app is installed.
	DeployHonmaru bool

	// LBMode is "metallb", "keepalived", or "none".
	LBMode string
	// VIPAddress is the virtual IP assigned to the Ingress load balancer.
	// Required for metallb and keepalived modes.
	VIPAddress string
	// LBNodeCount is the number of Ingress/LB nodes used for anti-affinity scheduling.
	LBNodeCount int

	// Namespace is the target namespace for the Sekisho control plane.
	Namespace string
	// ChartDir is the path to the charts/sekisho directory.
	ChartDir string
	// HonmaruChartDir is the path to the charts/honmaru directory.
	HonmaruChartDir string
}
