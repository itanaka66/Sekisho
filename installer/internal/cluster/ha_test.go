// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

// Integration tests for HA / VIP failover.
//
// These tests require a live k3s cluster with:
//   - MetalLB installed and operating in L2 mode
//   - At least 2 nodes labelled sekisho.io/lb-node=true
//   - KUBECONFIG env var or --kubeconfig pointing to the cluster
//   - The VIP in TEST_VIP env var
//
// Run with:
//
//	go test -v -tags integration ./internal/cluster/... \
//	    -run TestVIPFailover \
//	    -timeout 120s

//go:build integration

package cluster_test

import (
	"context"
	"fmt"
	"net/http"
	"os"
	"testing"
	"time"

	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/tools/clientcmd"
)

// TestVIPFailover cordons one LB node and verifies the VIP remains reachable.
// It restores the node unconditionally via t.Cleanup.
func TestVIPFailover(t *testing.T) {
	vip := os.Getenv("TEST_VIP")
	if vip == "" {
		t.Skip("TEST_VIP not set; skipping VIP failover test")
	}

	cs := mustBuildClientset(t)
	ctx := context.Background()

	// Find nodes labelled as LB nodes.
	nodes, err := cs.CoreV1().Nodes().List(ctx, metav1.ListOptions{
		LabelSelector: "sekisho.io/lb-node=true",
	})
	if err != nil {
		t.Fatalf("list LB nodes: %v", err)
	}
	if len(nodes.Items) < 2 {
		t.Skipf("need >= 2 LB nodes labelled sekisho.io/lb-node=true, found %d", len(nodes.Items))
	}

	// Pre-check: VIP must be reachable before we start.
	if err := waitHTTP(vip, 10*time.Second); err != nil {
		t.Fatalf("VIP %s not reachable before test: %v", vip, err)
	}
	t.Logf("VIP %s reachable — cordoning node %s", vip, nodes.Items[0].Name)

	// Cordon the first LB node so the scheduler won't schedule new pods there.
	targetNode := nodes.Items[0].Name
	if err := cordonNode(ctx, cs, targetNode, true); err != nil {
		t.Fatalf("cordon %s: %v", targetNode, err)
	}
	t.Cleanup(func() {
		if err := cordonNode(context.Background(), cs, targetNode, false); err != nil {
			t.Errorf("uncordon %s: %v", targetNode, err)
		}
		t.Logf("uncordoned %s", targetNode)
	})

	// VIP must still be reachable within 30 s while the node is cordoned.
	// (L2 ARP failover in MetalLB typically completes in a few seconds.)
	if err := waitHTTP(vip, 30*time.Second); err != nil {
		t.Errorf("VIP %s not reachable after cordoning %s: %v", vip, targetNode, err)
	} else {
		t.Logf("VIP %s still reachable after cordoning %s ✓", vip, targetNode)
	}
}

// TestMetalLBPodsRunning checks that all MetalLB pods in metallb-system are Ready.
func TestMetalLBPodsRunning(t *testing.T) {
	cs := mustBuildClientset(t)
	ctx := context.Background()

	pods, err := cs.CoreV1().Pods("metallb-system").List(ctx, metav1.ListOptions{})
	if err != nil {
		t.Fatalf("list metallb-system pods: %v", err)
	}
	if len(pods.Items) == 0 {
		t.Fatal("no pods in metallb-system; is MetalLB installed?")
	}
	for i := range pods.Items {
		p := &pods.Items[i]
		if !podReady(p) {
			t.Errorf("pod %s/%s is not Ready", p.Namespace, p.Name)
		}
	}
}

// ── helpers ───────────────────────────────────────────────────────────────────

func mustBuildClientset(t *testing.T) *kubernetes.Clientset {
	t.Helper()
	kubeconfig := os.Getenv("KUBECONFIG")
	restCfg, err := clientcmd.BuildConfigFromFlags("", kubeconfig)
	if err != nil {
		t.Fatalf("build kubeconfig: %v", err)
	}
	cs, err := kubernetes.NewForConfig(restCfg)
	if err != nil {
		t.Fatalf("build clientset: %v", err)
	}
	return cs
}

func cordonNode(ctx context.Context, cs *kubernetes.Clientset, name string, cordon bool) error {
	node, err := cs.CoreV1().Nodes().Get(ctx, name, metav1.GetOptions{})
	if err != nil {
		return err
	}
	node.Spec.Unschedulable = cordon
	_, err = cs.CoreV1().Nodes().Update(ctx, node, metav1.UpdateOptions{})
	return err
}

// waitHTTP polls http://vip until it gets any response (or 503) within deadline.
func waitHTTP(vip string, deadline time.Duration) error {
	url := fmt.Sprintf("http://%s/healthz", vip)
	client := &http.Client{Timeout: 2 * time.Second}
	end := time.Now().Add(deadline)
	for time.Now().Before(end) {
		resp, err := client.Get(url)
		if err == nil {
			resp.Body.Close()
			return nil
		}
		time.Sleep(500 * time.Millisecond)
	}
	return fmt.Errorf("timed out after %s waiting for %s", deadline, url)
}

func podReady(p *corev1.Pod) bool {
	for _, c := range p.Status.Conditions {
		if c.Type == corev1.PodReady {
			return c.Status == corev1.ConditionTrue
		}
	}
	return false
}
