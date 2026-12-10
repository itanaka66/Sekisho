// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

package main

import (
	"fmt"
	"os"

	"github.com/spf13/cobra"

	"github.com/itanaka66/sekisho/internal/cluster"
	"github.com/itanaka66/sekisho/internal/helm"
	"github.com/itanaka66/sekisho/internal/prompt"
)

func newInstallCmd() *cobra.Command {
	var (
		kubeconfig  string
		chartDir    string
		clusterType string
	)

	cmd := &cobra.Command{
		Use:   "install",
		Short: "Bootstrap Sekisho on the current Kubernetes cluster",
		Long: `install runs an interactive wizard that:
  1. Detects (or asks) the cluster type (k3s / generic)
  2. Prompts for Ingress controller, TLS mode, and optional Honmaru deployment
  3. Runs helm upgrade --install for each selected component`,
		RunE: func(cmd *cobra.Command, args []string) error {
			out := cmd.OutOrStdout()
			errOut := cmd.ErrOrStderr()

			// ── 1. Detect cluster type ────────────────────────────────────────
			detected := clusterType
			if detected == "" {
				fmt.Fprint(errOut, "Detecting cluster type... ")
				ct, err := cluster.Detect(kubeconfig)
				if err != nil {
					fmt.Fprintln(errOut, "could not detect:", err)
					fmt.Fprintln(errOut, "You will be asked to choose manually.")
				} else {
					detected = string(ct)
					fmt.Fprintln(errOut, detected)
				}
			}

			// ── 2. Interactive wizard ─────────────────────────────────────────
			ic, err := prompt.Run(detected)
			if err != nil {
				return fmt.Errorf("install wizard: %w", err)
			}
			ic.ChartDir = chartDir + "/sekisho"
			ic.HonmaruChartDir = chartDir + "/honmaru"

			// ── 3. Install Sekisho chart ──────────────────────────────────────
			fmt.Fprintln(out, "\nInstalling Sekisho control plane...")
			hc, err := helm.New(ic.Namespace, kubeconfig, out)
			if err != nil {
				return fmt.Errorf("helm client: %w", err)
			}
			vals := helm.ValuesFromConfig(ic)
			rel, err := hc.Install("sekisho", ic.ChartDir, vals)
			if err != nil {
				return fmt.Errorf("helm install sekisho: %w", err)
			}
			fmt.Fprintf(out, "✓ sekisho installed (revision %d, status: %s)\n", rel.Version, rel.Info.Status)

			// ── 4. Optionally install Honmaru ─────────────────────────────────
			if ic.DeployHonmaru {
				fmt.Fprintln(out, "\nInstalling Honmaru sample application...")
				hcH, err := helm.New("honmaru", kubeconfig, out)
				if err != nil {
					return fmt.Errorf("helm client (honmaru): %w", err)
				}
				relH, err := hcH.Install("honmaru", ic.HonmaruChartDir, map[string]interface{}{})
				if err != nil {
					return fmt.Errorf("helm install honmaru: %w", err)
				}
				fmt.Fprintf(out, "✓ honmaru installed (revision %d, status: %s)\n", relH.Version, relH.Info.Status)
			}

			fmt.Fprintln(out, "\nDone. Run 'sekisho status' to verify.")
			return nil
		},
	}

	flags := cmd.Flags()
	flags.StringVar(&kubeconfig, "kubeconfig", os.Getenv("KUBECONFIG"),
		"path to kubeconfig (default: $KUBECONFIG, then ~/.kube/config)")
	flags.StringVar(&chartDir, "chart-dir", "./charts",
		"directory containing sekisho and honmaru chart subdirectories")
	flags.StringVar(&clusterType, "cluster-type", "",
		"override cluster type detection: k3s | generic")

	return cmd
}
