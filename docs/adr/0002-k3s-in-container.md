# ADR-0002: k3s をコンテナ内で動かす

**Status**: Accepted
**Date**: 2024-12-10

## Context

Helm チャートと Kubernetes マニフェストをローカルでテストするために、開発マシン上で動く軽量 Kubernetes クラスタが必要だった。選択肢：

1. **rancher/k3s Docker イメージ** — k3s をコンテナ内で起動。docker-compose.yml に収まる
2. **k3d** — k3s-in-Docker を管理する CLI ラッパー。便利だが CLI 依存が増える
3. **kind (Kubernetes IN Docker)** — CNCF プロジェクト。k3s より設定が複雑
4. **minikube** — VM またはコンテナで k8s を起動。重く、CI との相性が悪い
5. **実クラスタ** — 開発に cloud コストがかかる。ローカルテストに向かない

## Decision

**`rancher/k3s` Docker イメージを docker-compose.yml のサービスとして使う。**

k3s は:
- バイナリが約 60MB と小さい
- SQLite 組み込みデータベースで etcd 不要
- Kubernetes 本番ディストリビューションの一つであり、開発・本番で同一のマニフェストが動く

k3d は便利だが、「docker compose up で全部起動」という方針のために別 CLI を追加したくなかった。

## Consequences

- コンテナは `privileged: true` で起動する必要がある（k3s が cgroup/iptables を操作するため）
- k3s の kubeconfig は `dev/kubeconfig/kubeconfig.yaml` に書き出される（`dev/kubeconfig/` は .gitignore 済み）
- デフォルトの k3s Traefik と ServiceLB は無効化する（`--disable=traefik --disable=servicelb`）。代わりに Sekisho が ingress-nginx または Traefik を Helm でインストールする
- Mac の Docker Desktop では `/dev/kmsg` が利用できないため `--kubelet-arg=feature-gates=LocalStorageCapacityIsolation=false` オプションが必要な場合がある
