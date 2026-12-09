# ADR-0001: ローカル開発に Docker Compose を使用する

**Status**: Accepted
**Date**: 2024-12-10

## Context

開発者がプロジェクトをクローンしてすぐに Honmaru の全スタック（PostgreSQL・Qdrant・k3s）を起動できる方法が必要だった。選択肢として以下を検討した。

1. **Docker Compose** — 単一の YAML で複数コンテナを管理し、`docker compose up` 一発で起動できる
2. **Makefile + 個別 docker run** — 自由度が高いが、コマンドを覚える必要があり、ポータビリティが低い
3. **devcontainer** — VSCode に特化しており、CLI 開発者や CI には不向き
4. **minikube / kind** — Kubernetes のみで、PostgreSQL・Qdrant を別途管理する必要がある

## Decision

**Docker Compose を採用する。**

すべての infrastructure サービス（k3s・postgres・qdrant）を `docker-compose.yml` で定義し、`docker compose up -d` でローカル環境が完成する。

## Consequences

- 開発者の前提ツールは Docker Desktop（または Docker Engine + Compose plugin）のみ
- CI でも `docker compose up -d postgres qdrant && pytest` のようなシンプルなコマンドで統合テストが実行できる
- k3s・PostgreSQL・Qdrant 各コンテナのバージョンは `docker-compose.yml` で固定されるため再現性が高い
- k3s は privileged モードを要求するため、一部の CI 環境（GitHub Actions の Ubuntu ランナーは可）で制限がかかる場合がある
