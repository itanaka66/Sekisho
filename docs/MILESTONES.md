# Sekisho — Milestones

## M0 · Bootstrap ✅

**Goal**: Establish the repository skeleton, documentation, local dev environment, and project conventions.

- [x] Apache-2.0 license
- [x] CLAUDE.md (developer guide + 旧 M0 からの引き継ぎ)
- [x] docs/DESIGN.md (architecture including local dev, Qdrant)
- [x] docs/MILESTONES.md (this file)
- [x] docs/adr/ — ADR-0001〜0004
- [x] README.md
- [x] .gitignore
- [x] docker-compose.yml (k3s + postgres + qdrant)
- [x] dev/kubeconfig/ (k3s kubeconfig output directory)
- [x] Go module for installer (`installer/`)
- [x] Python project for Honmaru backend (`samples/honmaru/backend/`) with qdrant-client
- [x] Next.js project for Honmaru frontend (`samples/honmaru/frontend/`)
- [x] Migration scripts placeholder (`samples/honmaru/migrate/`)
- [x] Helm chart skeleton (`charts/sekisho/` + `charts/honmaru/`)
- [x] GitHub Actions CI skeleton (`.github/workflows/ci.yml`)
- [x] git tag `m0`

---

## M1 · Installer Core

**Goal**: A working `sekisho install` command that bootstraps a cluster end-to-end.

- [ ] Cluster type detection (k3s vs generic) with override flag
- [ ] Interactive prompt: Ingress controller (ingress-nginx / Traefik)
- [ ] Interactive prompt: TLS mode (Let's Encrypt email / custom PEM paths)
- [ ] Interactive prompt: deploy Honmaru sample (yes/no)
- [ ] `helm upgrade --install` for Sekisho chart
- [ ] `sekisho status` command (reports Ingress ready, cert issued, pods healthy)
- [ ] `sekisho uninstall` command
- [ ] CI: installer builds on Linux/macOS/Windows
- [ ] git tag `m1`

---

## M2 · Honmaru — WordPress Migration & Core API

**Goal**: Import a WordPress XML export and serve content via FastAPI + PostgreSQL.

- [ ] `migrate/wp_import.py` — parse WP XML, insert posts/pages/taxonomies/authors
- [ ] PostgreSQL StatefulSet with pgvector extension enabled
- [ ] Alembic migrations for all tables (posts, terms, authors, media, embeddings)
- [ ] FastAPI endpoints: list posts, single post, health check
- [ ] Helm chart: `charts/honmaru/` with Deployment, Service, Ingress, PVC
- [ ] Integration tests against real PostgreSQL
- [ ] git tag `m2`

---

## M3 · Honmaru — AI Features

**Goal**: Semantic search and content recommendations powered by pgvector.

- [ ] Embedding pipeline: chunk post body, call embedding API, store in `embeddings` table
- [ ] `GET /api/search?q=` — cosine similarity search over embeddings
- [ ] `GET /api/recommendations/{slug}` — nearest-neighbour related posts
- [ ] Configurable embedding provider (OpenAI / local via Ollama)
- [ ] Rate-limiting and caching for embedding API calls
- [ ] git tag `m3`

---

## M4 · Honmaru — Next.js Frontend

**Goal**: Full public-facing website served by Next.js with ISR.

- [ ] Post listing page (`/`) with pagination
- [ ] Single post page (`/[slug]`) with ISR (60 s revalidation)
- [ ] Search page (`/search`) backed by `/api/search`
- [ ] Category and tag archive pages
- [ ] Media handling (images served from object storage or inline)
- [ ] Tailwind CSS responsive layout
- [ ] Vitest unit tests for components
- [ ] git tag `m4`

---

## M5 · Hardening & Documentation

**Goal**: Production-ready security, observability, and user documentation.

- [ ] NetworkPolicy for `sekisho-system` and `honmaru` namespaces
- [ ] Resource requests and limits on all Deployments
- [ ] PodDisruptionBudget for critical workloads
- [ ] Prometheus ServiceMonitor (opt-in)
- [ ] cert-manager staging/prod issuer switching documented
- [ ] `docs/quickstart.md` — end-to-end install guide
- [ ] `docs/honmaru-import.md` — WordPress migration guide
- [ ] git tag `m5`
