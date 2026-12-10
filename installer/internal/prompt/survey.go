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
	// On k3s, Traefik is already the default; list it first.
	var ingressItems []string
	if ct == "k3s" {
		ingressItems = []string{"traefik  (k3s default)", "nginx  (ingress-nginx)"}
	} else {
		ingressItems = []string{"nginx  (ingress-nginx, recommended)", "traefik"}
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
	tlsItems := []string{
		"letsencrypt  (auto-renew via cert-manager)",
		"custom       (provide your own PEM files)",
	}
	sel = promptui.Select{Label: "TLS certificate source", Items: tlsItems}
	_, tlsChoice, err := sel.Run()
	if err != nil {
		return nil, fmt.Errorf("TLS mode: %w", err)
	}

	if strings.HasPrefix(tlsChoice, "letsencrypt") {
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
			"prod     (live certificates)",
			"staging  (testing — avoids rate limits)",
		}
		sel = promptui.Select{Label: "ACME server", Items: acmeItems}
		_, sv, err := sel.Run()
		if err != nil {
			return nil, fmt.Errorf("ACME server: %w", err)
		}
		if strings.HasPrefix(sv, "staging") {
			cfg.ACMEServer = "staging"
		} else {
			cfg.ACMEServer = "prod"
		}
	} else {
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

func orUnknown(s string) string {
	if s == "" {
		return "unknown"
	}
	return s
}
