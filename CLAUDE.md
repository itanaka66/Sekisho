# Sekisho — Developer Guide

## Project summary

Sekisho is a Kubernetes platform installer. It provisions Ingress, TLS, and optional sample workloads on k3s or generic Kubernetes clusters. This file is the entry point for Claude Code and human contributors.

## Repository layout

| Path | Language | Purpose |
|------|----------|---------|
| `installer/` | Go 1.22+ | Interactive CLI that installs the platform |
| `charts/sekisho/` | Helm 3 | Kubernetes manifests for the Sekisho control plane |
| `samples/honmaru/backend/` | Python 3.12 / FastAPI | Honmaru API server |
| `samples/honmaru/frontend/` | TypeScript / Next.js 14 | Honmaru web UI |
| `samples/honmaru/migrate/` | Python | WordPress XML → Honmaru import |
| `docs/` | Markdown | Design, milestones, ADRs |

## Language and tooling conventions

### Go (installer)
- Module path: `github.com/itanaka66/sekisho`
- Formatter: `gofmt` (enforced in CI)
- Linter: `golangci-lint` with default config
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
- Linter: ESLint with Next.js config
- Formatter: Prettier
- Type checking: `npm run typecheck` (tsc --noEmit)
- Tests: Vitest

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

See [docs/DESIGN.md](docs/DESIGN.md) for the full design. Short summary:

- **Installer language**: Go — natural fit for Kubernetes API, Helm SDK, single-binary distribution
- **Ingress**: ingress-nginx (default) or Traefik — user selects at install time
- **TLS**: cert-manager + Let's Encrypt ACME, or user-supplied PEM — prompted at install time
- **Firewall scope**: Ingress level (NetworkPolicy within cluster, Ingress for north-south)
- **Honmaru vector storage**: pgvector extension on PostgreSQL — one less service to operate in M2; a standalone Qdrant can replace it at scale
