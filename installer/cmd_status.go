// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

package main

import (
	"context"
	"fmt"
	"os"
	"text/tabwriter"

	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/tools/clientcmd"

	"github.com/spf13/cobra"

	"github.com/itanaka66/sekisho/internal/helm"
)

func newStatusCmd() *cobra.Command {
	var kubeconfig string

	cmd := &cobra.Command{
		Use:   "status",
		Short: "Report the health of the installed Sekisho platform",
		RunE: func(cmd *cobra.Command, args []string) error {
			out := cmd.OutOrStdout()
			w := tabwriter.NewWriter(out, 0, 0, 2, ' ', 0)
			defer w.Flush()

			fmt.Fprintln(w, "COMPONENT\tNAME\tSTATUS")
			fmt.Fprintln(w, "---------\t----\t------")

			// ── Helm release status ───────────────────────────────────────────
			for _, r := range []struct{ ns, name string }{
				{"sekisho-system", "sekisho"},
				{"honmaru", "honmaru"},
			} {
				hc, err := helm.New(r.ns, kubeconfig, out)
				if err != nil {
					fmt.Fprintf(w, "helm\t%s\terror: %v\n", r.name, err)
					continue
				}
				rel, err := hc.Status(r.name)
				if err != nil {
					fmt.Fprintf(w, "helm\t%s\tnot installed\n", r.name)
					continue
				}
				fmt.Fprintf(w, "helm\t%s\t%s (rev %d)\n", rel.Name, rel.Info.Status, rel.Version)
			}

			// ── Pod health ────────────────────────────────────────────────────
			restCfg, err := clientcmd.BuildConfigFromFlags("", kubeconfig)
			if err != nil {
				fmt.Fprintln(cmd.ErrOrStderr(), "kubeconfig error:", err)
				return nil
			}
			cs, err := kubernetes.NewForConfig(restCfg)
			if err != nil {
				fmt.Fprintln(cmd.ErrOrStderr(), "kubernetes client error:", err)
				return nil
			}

			for _, ns := range []string{"sekisho-system", "honmaru"} {
				pods, err := cs.CoreV1().Pods(ns).List(context.Background(), metav1.ListOptions{})
				if err != nil {
					continue
				}
				for i := range pods.Items {
					fmt.Fprintf(w, "pod\t%s/%s\t%s\n", ns, pods.Items[i].Name, podReadiness(&pods.Items[i]))
				}
			}

			return nil
		},
	}

	cmd.Flags().StringVar(&kubeconfig, "kubeconfig", os.Getenv("KUBECONFIG"),
		"path to kubeconfig (default: $KUBECONFIG, then ~/.kube/config)")
	return cmd
}

// podReadiness returns "ready", "not ready", or "pending" for a Pod.
func podReadiness(p *corev1.Pod) string {
	for _, c := range p.Status.Conditions {
		if c.Type == corev1.PodReady {
			if c.Status == corev1.ConditionTrue {
				return "ready"
			}
			return "not ready"
		}
	}
	return "pending"
}
