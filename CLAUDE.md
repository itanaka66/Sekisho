# Sekisho — Developer Guide

## Project summary

Sekisho is a Kubernetes platform installer. It provisions Ingress, TLS, and optional sample workloads on k3s or generic Kubernetes clusters. This file is the entry point for Claude Code and human contributors.

## Repository layout

| Path | Language | Purpose |
|------|----------|---------|
| `installer/` | Go 1.22+ | Interactive CLI that installs the platform |
| `charts/sekisho/` | Helm 3 | Kubernetes manifests for the Sekisho control plane |
| `charts/honmaru/` | Helm 3 | Kubernetes manifests for the Honmaru sample application |
| `samples/honmaru/backend/` | Python 3.12 / FastAPI | Honmaru API server |
| `samples/honmaru/frontend/` | TypeScript / Next.js 15 | Honmaru web UI |
| `samples/honmaru/migrate/` | Python | WordPress XML → Honmaru import scripts |
| `docs/` | Markdown | Design, milestones, ADRs |
| `dev/` | — | Local development helpers (kubeconfig output, seed data) |

## Local development

```bash
# Start all infrastructure services (k3s + postgres + qdrant)
docker compose up -d

# Backend only (skip k3s)
docker compose up -d postgres qdrant

# Installer (Go)
cd installer && go run .

# Honmaru backend
cd samples/honmaru/backend && uvicorn honmaru.main:app --reload

# Honmaru frontend
cd samples/honmaru/frontend && npm run dev
```

See [docs/DESIGN.md](docs/DESIGN.md) for port assignments and service details.

## Language and tooling conventions

### Go (installer)
- Module path: `github.com/itanaka66/sekisho`
- Formatter: `gofmt` (enforced in CI via `gofmt -l .`)
- Linter: `go vet ./...` (enforced in CI)
  > **Note — golangci-lint**: replaced by `gofmt + go vet` in CI because
  > golangci-lint's SSA analysis of Helm v3.22.2's transitive dependency tree
  > (~120 packages) exhausts the GitHub Actions free-runner memory (7 GB).
  > To reinstate golangci-lint, two conditions must be met:
  > 1. **Runner memory**: use a self-hosted runner with ≥ 16 GB RAM, or a paid
  >    GitHub-hosted runner (`runs-on: ubuntu-latest-16core`).
  > 2. **Linter scope**: add `installer/.golangci.yml` with `disable-all: true`
  >    and explicitly enable only the desired linters (e.g. `gofmt`, `govet`,
  >    `errcheck`, `ineffassign`, `staticcheck`); avoid linters that run
  >    type-based analysis on all transitive imports (e.g. `unused`, `typecheck`
  >    in full mode).
- Tests: `go test ./...`
- Error handling: explicit; never ignore returned errors

### Python (Honmaru backend + migrate)
- Package manager: `uv`
- Linter/formatter: `ruff check && ruff format`
- Type checking: `mypy --strict`
- Tests: `pytest`
- FastAPI: use `async def` for all route handlers

### TypeScript (Honmaru frontend)
- Package manager: `npm`
- Linter: ESLint 8 with Next.js config (`eslint --ext .ts,.tsx src/`)
- Formatter: Prettier
- Type checking: `npm run typecheck` (tsc --noEmit)
- Tests: Vitest
- Next.js 15: `params` and `searchParams` are `Promise<…>` — always `await` them in Server Components; `headers()` from `next/headers` is also async

## Kubernetes conventions

- All Sekisho resources go in the `sekisho-system` namespace.
- Honmaru workloads go in the `honmaru` namespace.
- Every Deployment must have resource requests and limits.
- NetworkPolicy must be applied to every namespace Sekisho creates.
- Secrets are never stored in the repository; use Kubernetes Secret objects or cert-manager.

## Helm chart conventions

- Chart version follows SemVer; bump on every change.
- `values.yaml` documents every configurable field with a comment.
- Templates must pass `helm lint` before commit.

## Branching and PR process

- Default branch: `main`
- Feature branches: `feat/<slug>`, bug fixes: `fix/<slug>`
- PRs require passing CI before merge
- Reference the milestone in the PR description (e.g. "Part of M1")

## Milestones

See [docs/MILESTONES.md](docs/MILESTONES.md). Tag each completed milestone: `git tag m0`, `git tag m1`, etc.

## Key architecture decisions

See [docs/DESIGN.md](docs/DESIGN.md) for the full design. See [docs/adr/](docs/adr/) for ADRs. Short summary:

- **Installer language**: Go — natural fit for Kubernetes API, Helm SDK, single-binary distribution
- **Local dev runtime**: Docker Compose + k3s-in-container — full stack testable with `docker compose up` (ADR-0001, ADR-0002)
- **Ingress**: ingress-nginx (default) or Traefik — user selects at install time
- **TLS**: cert-manager + Let's Encrypt ACME, or user-supplied PEM — prompted at install time
- **Firewall scope**: Ingress level (NetworkPolicy within cluster, Ingress for north-south)
- **Honmaru backend**: Python / FastAPI — richer AI/ML ecosystem than Go or Node.js (ADR-0003)
- **Honmaru data stores**: PostgreSQL (relational) + Qdrant (vector search) as separate services (ADR-0003)

---

## 旧 M0 からの引き継ぎ

旧 M0 (commit `338a6ce`) から本 M0 への変更方針です。M1 以降でこの節は削除してください。

### 引き継ぐもの（変更なし）

| ファイル | 状態 |
|---------|------|
| `LICENSE` | Apache-2.0 — そのまま |
| `installer/go.mod` + `main.go` | Go CLI スタブ — そのまま |
| `samples/honmaru/frontend/package.json` + `tsconfig.json` | Next.js 骨格 — そのまま |
| `charts/sekisho/Chart.yaml` + `values.yaml` | Helm スケルトン — そのまま |

### 更新するもの

| ファイル | 変更内容 |
|---------|---------|
| `CLAUDE.md` | 本節追加、Docker Compose 手順追加、Qdrant を正とする |
| `docs/DESIGN.md` | ローカル開発節追加、Qdrant 追加、charts/honmaru 追記 |
| `docs/MILESTONES.md` | M0 チェックリスト更新 |
| `samples/honmaru/backend/pyproject.toml` | qdrant-client 追加 |
| `.github/workflows/ci.yml` | go.sum キャッシュパス修正 |

### 追加するもの

| ファイル | 理由 |
|---------|------|
| `docker-compose.yml` | k3s + postgres + qdrant のローカル開発環境 |
| `charts/honmaru/` | Honmaru の Helm チャート骨格 |
| `samples/honmaru/migrate/` | 移行スクリプトディレクトリ |
| `charts/sekisho/templates/NOTES.txt` | helm lint を通すために必要 |
| `dev/kubeconfig/` | k3s が kubeconfig を書き出す先 |
| `docs/adr/` | 設計判断の記録 (ADR-0001〜0004) |

### 廃止するもの

旧 M0 で pgvector「のみ」と記載していた方針を撤廃します。Vector DB は Qdrant をプライマリとし、pgvector は PostgreSQL 内の補助的なベクタ演算にとどめます（詳細: ADR-0003）。
