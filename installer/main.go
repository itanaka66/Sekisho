// Copyright 2026 Isamu Tanaka
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

package main

import (
	"fmt"
	"os"

	"github.com/spf13/cobra"
)

var version = "dev"

func main() {
	root := &cobra.Command{
		Use:     "sekisho",
		Short:   "Sekisho — Kubernetes platform installer",
		Version: version,
	}

	root.AddCommand(newInstallCmd())
	root.AddCommand(newStatusCmd())
	root.AddCommand(newUninstallCmd())

	if err := root.Execute(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

func newInstallCmd() *cobra.Command {
	return &cobra.Command{
		Use:   "install",
		Short: "Bootstrap Sekisho on the current Kubernetes cluster",
		RunE: func(cmd *cobra.Command, args []string) error {
			// TODO(M1): implement interactive install flow
			fmt.Println("sekisho install — not yet implemented (target: M1)")
			return nil
		},
	}
}

func newStatusCmd() *cobra.Command {
	return &cobra.Command{
		Use:   "status",
		Short: "Report the health of the installed platform",
		RunE: func(cmd *cobra.Command, args []string) error {
			// TODO(M1): query cluster and report Ingress, cert, pod status
			fmt.Println("sekisho status — not yet implemented (target: M1)")
			return nil
		},
	}
}

func newUninstallCmd() *cobra.Command {
	return &cobra.Command{
		Use:   "uninstall",
		Short: "Remove Sekisho from the cluster",
		RunE: func(cmd *cobra.Command, args []string) error {
			// TODO(M1): helm uninstall + namespace cleanup
			fmt.Println("sekisho uninstall — not yet implemented (target: M1)")
			return nil
		},
	}
}
