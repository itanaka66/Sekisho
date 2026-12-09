# Sekisho — Architecture Design

## Overview

Sekisho (関所) is a platform installer that turns a bare Kubernetes cluster into a production-ready web hosting environment. It configures Ingress, TLS certificate management, and namespace isolation, then optionally deploys sample workloads to demonstrate the platform.

## Goals

- One-command platform bootstrap on k3s or any CNCF-conformant cluster
- Zero-trust network boundary at the Ingress level
- TLS for all public-facing services, managed automatically or via user-provided certificates
- A reference sample application (Honmaru) demonstrating AI-enhanced CMS capabilities with both relational and vector search

## Non-Goals

- Cloud-provider-specific infrastructure (IAM, load balancers, managed DBs) — Sekisho is cloud-agnostic
- Multi-cluster management
- Application-level observability beyond basic health checks (observability stack is a future milestone)

---

## Component Architecture

```
                     Internet
                        │
              ┌─────────▼─────────┐
              │  Ingress (L7)      │  ← firewall boundary
              │  nginx-ingress     │
              │  or Traefik        │
              └────────┬──────────┘
                       │  TLS terminated here
              ┌────────▼──────────┐
              │  cert-manager     │  Let's Encrypt ACME
              │  (sekisho-system) │  or user-provided PEM
              └───────────────────┘
                       │
       ┌───────────────┼───────────────┐
       │               │               │
 ┌─────▼─────┐  ┌──────▼──────┐  ┌────▼────┐
 │  honmaru  │  │  (future    │  │  ...    │
 │ namespace │  │   tenants)  │  │         │
 └─────┬─────┘  └─────────────┘  └─────────┘
       │
  ┌────┴──────────────────────┐
  │  Honmaru workloads        │
  │  ┌────────────────┐       │
  │  │  Next.js front │       │
  │  │  (Deployment)  │       │
  │  └────────────────┘       │
  │  ┌────────────────┐       │
  │  │  FastAPI back  │       │
  │  │  (Deployment)  │       │
  │  └────────────────┘       │
  │  ┌────────────────┐       │
  │  │  PostgreSQL    │       │
  │  │  + pgvector    │       │
  │  │  (StatefulSet) │       │
  │  └────────────────┘       │
  │  ┌────────────────┐       │
  │  │  Qdrant        │       │
  │  │  (StatefulSet) │       │
  │  └────────────────┘       │
  └───────────────────────────┘
```

---

## Local Development

Sekisho uses Docker Compose to run the full stack locally. This avoids the need for a cloud cluster during development and CI.
See [ADR-0001](adr/0001-local-dev-docker-compose.md) and [ADR-0002](adr/0002-k3s-in-container.md).

### Services

| Service | Image | Ports | Purpose |
|---------|-------|-------|---------|
| `k3s` | `rancher/k3s:v1.29.3-k3s1` | 6443 | Local Kubernetes node |
| `postgres` | `pgvector/pgvector:pg16` | 5432 | Relational DB + pgvector |
| `qdrant` | `qdrant/qdrant:v1.9.2` | 6333 (HTTP), 6334 (gRPC) | Vector search engine |

### Quick start

```bash
# Full stack (k3s + postgres + qdrant)
docker compose up -d

# Databases only (backend dev without k3s)
docker compose up -d postgres qdrant

# Get k3s kubeconfig
export KUBECONFIG=$(pwd)/dev/kubeconfig/kubeconfig.yaml
kubectl get nodes
```

k3s writes its kubeconfig to `dev/kubeconfig/kubeconfig.yaml` on startup. `dev/kubeconfig/` is in `.gitignore`.

---

## Sekisho Installer (CLI)

**Language**: Go 1.22+
**Binary**: `sekisho`
**Module**: `github.com/itanaka66/sekisho`

### Install flow

```
sekisho install
  │
  ├─ Detect cluster type (k3s / generic) or prompt user
  ├─ Prompt: Ingress controller (ingress-nginx / Traefik)
  ├─ Prompt: TLS mode
  │     ├─ Let's Encrypt  → email address, staging/prod ACME
  │     └─ Custom cert    → PEM file paths
  ├─ Prompt: Deploy Honmaru sample? (yes/no)
  │
  ├─ helm upgrade --install sekisho charts/sekisho \
  │     --set ingress.controller=<choice> \
  │     --set tls.mode=<choice> \
  │     --namespace sekisho-system --create-namespace
  │
  └─ (if Honmaru) helm upgrade --install honmaru charts/honmaru \
        --namespace honmaru --create-namespace
```

### Cluster detection heuristics

| Signal | Verdict |
|--------|---------|
| Node label `node.kubernetes.io/instance-type` missing + `k3s` in `--version` | k3s |
| Traefik pods in `kube-system` | k3s with default Traefik |
| Otherwise | generic |

---

## Helm Charts

### `charts/sekisho`

Installs:
- **ingress-nginx** or **Traefik** (sub-chart, enabled by value)
- **cert-manager** with ClusterIssuer for Let's Encrypt (staging + prod)
- **NetworkPolicy** baseline for `sekisho-system`

Key values:

```yaml
ingress:
  controller: nginx   # nginx | traefik

tls:
  mode: letsencrypt   # letsencrypt | custom
  letsencrypt:
    email: ""
    server: prod      # prod | staging
  custom:
    certFile: ""      # path to PEM cert (installer inlines at deploy time)
    keyFile: ""       # path to PEM key
```

### `charts/honmaru`

Installs:
- Next.js frontend Deployment + Service
- FastAPI backend Deployment + Service
- PostgreSQL StatefulSet with pgvector extension + PersistentVolumeClaim
- Qdrant StatefulSet + PersistentVolumeClaim
- Ingress resource pointing to frontend (backend routes via path prefix `/api`)

---

## Honmaru — Sample Application

Honmaru (本丸, the main keep of a Japanese castle) is a reference application showing how to migrate a WordPress site to a modern, AI-capable CMS and deploy it on Sekisho.

### Design goals

- Full-fidelity import of WordPress XML export (posts, pages, categories, tags, authors, media)
- Fast page delivery via Next.js ISR backed by the FastAPI read API
- AI-powered features using **PostgreSQL** for relational data and **Qdrant** for vector search
- Clear separation of concerns: PostgreSQL owns structured data, Qdrant owns embeddings

### Data model

**PostgreSQL tables**

```
posts          id, slug, title, body_html, author_id, published_at, status
post_meta      post_id, key, value
terms          id, slug, name, taxonomy   (category / tag / custom)
post_terms     post_id, term_id
authors        id, login, display_name, email
media          id, post_id, url, alt_text, mime_type
```

**Qdrant collection: `honmaru_posts`**

```
id        (UUID, matches posts.id)
vector    float32[1536]   (OpenAI text-embedding-3-small or compatible)
payload   { post_id, slug, title, chunk_index, chunk_text }
```

Each post body is split into chunks; each chunk is a separate vector point. Search returns chunk points, which are grouped by `post_id` before returning results.

### WordPress migration flow

```
wp-export.xml
     │
     └─ migrate/wp_import.py
           ├─ Parse XML (posts, pages, media, taxonomies)
           ├─ Insert into PostgreSQL (posts, terms, authors, media)
           ├─ Chunk post body text (512-token windows, 64-token overlap)
           ├─ Call embedding API (OpenAI / Ollama) for each chunk
           └─ Upsert into Qdrant collection honmaru_posts
```

### Backend (FastAPI)

Endpoints:

| Method | Path | Store | Description |
|--------|------|-------|-------------|
| GET | `/api/posts` | PostgreSQL | List posts (paginated) |
| GET | `/api/posts/{slug}` | PostgreSQL | Single post with metadata |
| GET | `/api/search?q=` | Qdrant | Semantic search, returns ranked post slugs |
| GET | `/api/recommendations/{slug}` | Qdrant | Nearest-neighbour posts by embedding |
| GET | `/health` | — | Health check |

### Frontend (Next.js)

- Pages: `/` (listing), `/[slug]` (post), `/search` (search results)
- ISR with 60-second revalidation for post pages
- Fetches structured data from FastAPI `/api/posts` at build time
- Search page calls `/api/search` at request time (no ISR)
- Tailwind CSS for styling

---

## Security

### Firewall boundary: Ingress

All north-south traffic enters through the Ingress controller. Direct NodePort or LoadBalancer exposure is not created for application services. Ingress rules enforce:
- TLS only (HTTP → HTTPS redirect)
- Host-based routing

### NetworkPolicy

Sekisho applies NetworkPolicy to every namespace it creates:
- `sekisho-system`: only Ingress controller pods may receive external traffic
- `honmaru`: frontend may reach backend; backend may reach PostgreSQL and Qdrant; no other pod-to-pod paths allowed by default

### Secrets

- Certificates are stored as Kubernetes TLS secrets managed by cert-manager (Let's Encrypt) or created by the installer from user-provided PEM files
- Database credentials are stored as Kubernetes Secrets; never in `values.yaml` or committed files
- The installer generates random passwords at install time and prints them once

---

## TLS Decision

At install time the user chooses:

**Let's Encrypt (default)**
- cert-manager is installed with a `ClusterIssuer` pointing to Let's Encrypt ACME v2
- Staging issuer available for testing (avoids rate limits)
- Certificates auto-renew 30 days before expiry

**User-provided certificate**
- Installer reads `--cert-file` and `--key-file` PEM paths
- Creates a `kubernetes.io/tls` Secret in `sekisho-system`
- cert-manager is still installed but the Let's Encrypt issuer is not created
- User is responsible for renewal

---

## Milestones

See [MILESTONES.md](MILESTONES.md).
