// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

// Package prompt provides interactive CLI prompts for the installation wizard.
package prompt

import (
	"fmt"
	"net"
	"strconv"
	"strings"

	"github.com/manifoldco/promptui"

	"github.com/itanaka66/sekisho/internal/config"
)

// Run presents the interactive installation wizard and returns the collected
// configuration.  detected is the auto-detected cluster type ("k3s" | "generic" | "").
func Run(detected string) (*config.InstallConfig, error) {
	cfg := &config.InstallConfig{Namespace: "sekisho-system"}

	// ── 1. Cluster type ──────────────────────────────────────────────────────
	clusterItems := []string{"k3s", "generic"}
	cursorCluster := 0
	if detected == "generic" {
		cursorCluster = 1
	}
	sel := promptui.Select{
		Label:     fmt.Sprintf("Cluster type (detected: %s)", orUnknown(detected)),
		Items:     clusterItems,
		CursorPos: cursorCluster,
	}
	_, ct, err := sel.Run()
	if err != nil {
		return nil, fmt.Errorf("cluster type: %w", err)
	}
	cfg.ClusterType = ct

	// ── 2. Ingress controller ────────────────────────────────────────────────
	// nginx is always listed first.  On this project's k3s setup Traefik is
	// disabled (--disable=traefik), so nginx is the right default everywhere.
	ingressItems := []string{
		"nginx    (ingress-nginx — recommended)",
		"traefik",
	}
	sel = promptui.Select{Label: "Ingress controller", Items: ingressItems}
	_, ic, err := sel.Run()
	if err != nil {
		return nil, fmt.Errorf("ingress controller: %w", err)
	}
	if strings.HasPrefix(ic, "traefik") {
		cfg.IngressController = "traefik"
	} else {
		cfg.IngressController = "nginx"
	}

	// ── 3. TLS mode ──────────────────────────────────────────────────────────
	// selfsigned is listed first: it works on any local cluster with no domain.
	tlsItems := []string{
		"selfsigned   (cert-manager self-signed — local dev, no domain needed)",
		"letsencrypt  (auto-renew via ACME — requires public domain)",
		"custom       (provide your own PEM files)",
	}
	sel = promptui.Select{Label: "TLS certificate source", Items: tlsItems}
	_, tlsChoice, err := sel.Run()
	if err != nil {
		return nil, fmt.Errorf("TLS mode: %w", err)
	}

	switch {
	case strings.HasPrefix(tlsChoice, "selfsigned"):
		cfg.TLSMode = "selfsigned"

	case strings.HasPrefix(tlsChoice, "letsencrypt"):
		cfg.TLSMode = "letsencrypt"

		p := promptui.Prompt{
			Label:    "Let's Encrypt email address",
			Validate: validateEmail,
		}
		cfg.ACMEEmail, err = p.Run()
		if err != nil {
			return nil, fmt.Errorf("ACME email: %w", err)
		}

		acmeItems := []string{
			"staging  (testing — avoids rate limits)",
			"prod     (live certificates)",
		}
		sel = promptui.Select{Label: "ACME server", Items: acmeItems}
		_, sv, err := sel.Run()
		if err != nil {
			return nil, fmt.Errorf("ACME server: %w", err)
		}
		if strings.HasPrefix(sv, "prod") {
			cfg.ACMEServer = "prod"
		} else {
			cfg.ACMEServer = "staging"
		}

	default:
		cfg.TLSMode = "custom"

		p := promptui.Prompt{Label: "Path to certificate PEM file"}
		cfg.CertFile, err = p.Run()
		if err != nil {
			return nil, fmt.Errorf("cert file: %w", err)
		}

		p = promptui.Prompt{Label: "Path to private key PEM file"}
		cfg.KeyFile, err = p.Run()
		if err != nil {
			return nil, fmt.Errorf("key file: %w", err)
		}
	}

	// ── 4. Honmaru sample app ────────────────────────────────────────────────
	sel = promptui.Select{
		Label: "Deploy Honmaru sample application? (WordPress → AI CMS)",
		Items: []string{"Yes", "No"},
	}
	_, hon, err := sel.Run()
	if err != nil {
		return nil, fmt.Errorf("honmaru: %w", err)
	}
	cfg.DeployHonmaru = hon == "Yes"

	// ── 5. Load balancer (HA entry point — M5 Otemon) ─────────────────────
	lbItems := []string{
		"none         (single node or cloud LB — no VIP management)",
		"metallb      (MetalLB L2 mode — allocates VIP from a local address pool)",
		"keepalived   (external keepalived — Sekisho configures VIP address only)",
	}
	sel = promptui.Select{Label: "Load balancer mode", Items: lbItems}
	_, lbChoice, err := sel.Run()
	if err != nil {
		return nil, fmt.Errorf("load balancer mode: %w", err)
	}

	switch {
	case strings.HasPrefix(lbChoice, "metallb"):
		cfg.LBMode = "metallb"
	case strings.HasPrefix(lbChoice, "keepalived"):
		cfg.LBMode = "keepalived"
	default:
		cfg.LBMode = "none"
	}

	if cfg.LBMode != "none" {
		p := promptui.Prompt{
			Label:    "Virtual IP address (VIP) for the Ingress load balancer",
			Validate: validateIP,
		}
		cfg.VIPAddress, err = p.Run()
		if err != nil {
			return nil, fmt.Errorf("VIP address: %w", err)
		}

		p = promptui.Prompt{
			Label:    "Number of load balancer nodes",
			Default:  "2",
			Validate: validatePositiveInt,
		}
		nodeCountStr, err := p.Run()
		if err != nil {
			return nil, fmt.Errorf("LB node count: %w", err)
		}
		cfg.LBNodeCount, err = strconv.Atoi(strings.TrimSpace(nodeCountStr))
		if err != nil {
			return nil, fmt.Errorf("parse LB node count: %w", err)
		}
	} else {
		cfg.LBNodeCount = 1
	}

	return cfg, nil
}

func validateEmail(s string) error {
	if s == "" {
		return fmt.Errorf("email address is required")
	}
	if !strings.Contains(s, "@") || !strings.Contains(s, ".") {
		return fmt.Errorf("not a valid email address")
	}
	return nil
}

func validateIP(s string) error {
	if net.ParseIP(strings.TrimSpace(s)) == nil {
		return fmt.Errorf("not a valid IP address")
	}
	return nil
}

func validatePositiveInt(s string) error {
	n, err := strconv.Atoi(strings.TrimSpace(s))
	if err != nil || n < 1 {
		return fmt.Errorf("must be a positive integer (got %q)", s)
	}
	return nil
}

func orUnknown(s string) string {
	if s == "" {
		return "unknown"
	}
	return s
}
