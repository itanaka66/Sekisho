// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0

package helm

import (
	"testing"

	"github.com/itanaka66/sekisho/internal/config"
)

func TestValuesFromConfig_LBNone(t *testing.T) {
	ic := &config.InstallConfig{
		IngressController: "nginx",
		TLSMode:           "selfsigned",
		LBMode:            "none",
		LBNodeCount:       1,
	}
	vals := ValuesFromConfig(ic)

	lb := vals["loadBalancer"].(map[string]interface{})
	if lb["mode"] != "none" {
		t.Errorf("mode: got %q, want %q", lb["mode"], "none")
	}
	metallb := lb["metallb"].(map[string]interface{})
	if metallb["enabled"] != false {
		t.Errorf("metallb.enabled: got %v, want false", metallb["enabled"])
	}
	if metallb["addressPool"] != "" {
		t.Errorf("metallb.addressPool: got %q, want empty", metallb["addressPool"])
	}
	if lb["vip"] != "" {
		t.Errorf("vip: got %q, want empty", lb["vip"])
	}
}

func TestValuesFromConfig_LBMetalLB(t *testing.T) {
	ic := &config.InstallConfig{
		IngressController: "nginx",
		TLSMode:           "selfsigned",
		LBMode:            "metallb",
		VIPAddress:        "192.168.1.100",
		LBNodeCount:       2,
	}
	vals := ValuesFromConfig(ic)

	lb := vals["loadBalancer"].(map[string]interface{})
	if lb["mode"] != "metallb" {
		t.Errorf("mode: got %q, want %q", lb["mode"], "metallb")
	}
	metallb := lb["metallb"].(map[string]interface{})
	if metallb["enabled"] != true {
		t.Errorf("metallb.enabled: got %v, want true", metallb["enabled"])
	}
	if metallb["addressPool"] != "192.168.1.100/32" {
		t.Errorf("metallb.addressPool: got %q, want %q", metallb["addressPool"], "192.168.1.100/32")
	}
	if lb["vip"] != "192.168.1.100" {
		t.Errorf("vip: got %q, want %q", lb["vip"], "192.168.1.100")
	}
	if lb["nodeCount"] != 2 {
		t.Errorf("nodeCount: got %v, want 2", lb["nodeCount"])
	}
}

func TestValuesFromConfig_LBKeepalived(t *testing.T) {
	ic := &config.InstallConfig{
		IngressController: "nginx",
		TLSMode:           "selfsigned",
		LBMode:            "keepalived",
		VIPAddress:        "10.0.0.50",
		LBNodeCount:       3,
	}
	vals := ValuesFromConfig(ic)

	lb := vals["loadBalancer"].(map[string]interface{})
	if lb["mode"] != "keepalived" {
		t.Errorf("mode: got %q, want %q", lb["mode"], "keepalived")
	}
	metallb := lb["metallb"].(map[string]interface{})
	if metallb["enabled"] != false {
		t.Errorf("metallb.enabled: got %v, want false (keepalived mode)", metallb["enabled"])
	}
	if lb["vip"] != "10.0.0.50" {
		t.Errorf("vip: got %q, want %q", lb["vip"], "10.0.0.50")
	}
	if lb["nodeCount"] != 3 {
		t.Errorf("nodeCount: got %v, want 3", lb["nodeCount"])
	}
}

func TestVipCIDR(t *testing.T) {
	cases := []struct {
		vip  string
		want string
	}{
		{"192.168.1.100", "192.168.1.100/32"},
		{"10.0.0.1", "10.0.0.1/32"},
		{"", ""},
	}
	for _, c := range cases {
		got := vipCIDR(c.vip)
		if got != c.want {
			t.Errorf("vipCIDR(%q) = %q, want %q", c.vip, got, c.want)
		}
	}
}
