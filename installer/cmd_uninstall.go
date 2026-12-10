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

	"github.com/manifoldco/promptui"
	"github.com/spf13/cobra"

	"github.com/itanaka66/sekisho/internal/helm"
)

func newUninstallCmd() *cobra.Command {
	var (
		kubeconfig string
		yes        bool
	)

	cmd := &cobra.Command{
		Use:   "uninstall",
		Short: "Remove Sekisho (and optionally Honmaru) from the cluster",
		RunE: func(cmd *cobra.Command, args []string) error {
			out := cmd.OutOrStdout()

			if !yes {
				prompt := promptui.Prompt{
					Label:     "This will delete the sekisho release and all related resources. Continue?",
					IsConfirm: true,
				}
				if _, err := prompt.Run(); err != nil {
					fmt.Fprintln(out, "Aborted.")
					return nil
				}
			}

			// Try to remove Honmaru first (depends on Sekisho infra).
			fmt.Fprintln(out, "Uninstalling Honmaru (if present)...")
			hcH, err := helm.New("honmaru", kubeconfig, out)
			if err == nil {
				if err := hcH.Uninstall("honmaru"); err != nil {
					fmt.Fprintf(out, "  honmaru not found or already removed: %v\n", err)
				} else {
					fmt.Fprintln(out, "  ✓ honmaru removed")
				}
			}

			fmt.Fprintln(out, "Uninstalling Sekisho control plane...")
			hc, err := helm.New("sekisho-system", kubeconfig, out)
			if err != nil {
				return fmt.Errorf("helm client: %w", err)
			}
			if err := hc.Uninstall("sekisho"); err != nil {
				return fmt.Errorf("helm uninstall sekisho: %w", err)
			}
			fmt.Fprintln(out, "  ✓ sekisho removed")
			fmt.Fprintln(out, "\nDone. Namespaces sekisho-system and honmaru may still exist; remove them manually if desired.")
			return nil
		},
	}

	flags := cmd.Flags()
	flags.StringVar(&kubeconfig, "kubeconfig", os.Getenv("KUBECONFIG"),
		"path to kubeconfig (default: $KUBECONFIG, then ~/.kube/config)")
	flags.BoolVarP(&yes, "yes", "y", false, "skip confirmation prompt")

	return cmd
}
