# Sekisho — Architecture Design

## Overview

Sekisho (関所) is a platform installer that turns a bare Kubernetes cluster into a production-ready web hosting environment. It configures Ingress, TLS certificate management, and namespace isolation, then optionally deploys sample workloads to demonstrate the platform.

## Goals

- One-command platform bootstrap on k3s or any CNCF-conformant cluster
- Zero-trust network boundary at the Ingress level
- TLS for all public-facing services, managed automatically or via user-provided certificates
- A reference sample application (Honmaru) demonstrating AI-enhanced CMS capabilities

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
  ┌────┴──────────────────┐
  │  Honmaru workloads    │
  │  ┌────────────────┐   │
  │  │  Next.js front │   │
  │  │  (Deployment)  │   │
  │  └────────────────┘   │
  │  ┌────────────────┐   │
  │  │  FastAPI back  │   │
  │  │  (Deployment)  │   │
  │  └────────────────┘   │
  │  ┌────────────────┐   │
  │  │  PostgreSQL    │   │
  │  │  + pgvector    │   │
  │  │  (StatefulSet) │   │
  │  └────────────────┘   │
  └───────────────────────┘
```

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
- PostgreSQL StatefulSet with pgvector extension
- Ingress resource pointing to frontend (backend routes via path prefix `/api`)
- PersistentVolumeClaim for PostgreSQL data

---

## Honmaru — Sample Application

Honmaru (本丸, the main keep of a Japanese castle) is a reference application showing how to migrate a WordPress site to a modern, AI-capable CMS and deploy it on Sekisho.

### Design goals

- Full-fidelity import of WordPress XML export (posts, pages, categories, tags, authors, media)
- Fast page delivery via Next.js static generation (ISR) backed by the FastAPI read API
- AI-powered features using PostgreSQL pgvector for semantic search and content recommendations
- Minimal operational complexity — one PostgreSQL instance with pgvector covers both relational and vector needs

### Data model

```
posts          id, slug, title, body_html, author_id, published_at, status
post_meta      post_id, key, value
terms          id, slug, name, taxonomy   (category / tag / custom)
post_terms     post_id, term_id
authors        id, login, display_name, email
media          id, post_id, url, alt_text, mime_type
embeddings     id, post_id, chunk_index, embedding vector(1536), chunk_text
```

`embeddings.embedding` is a `vector(1536)` column (pgvector). The FastAPI service generates embeddings via the OpenAI embeddings API (or a compatible local model) during import and on new content.

### WordPress migration flow

```
wp-export.xml
     │
     └─ migrate/wp_import.py
           ├─ Parse XML (posts, pages, media, taxonomies)
           ├─ Insert into PostgreSQL (posts, terms, authors, media)
           ├─ Chunk post body text
           ├─ Call embedding API for each chunk
           └─ Insert into embeddings table
```

### Backend (FastAPI)

Endpoints:

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/posts` | List posts (paginated) |
| GET | `/api/posts/{slug}` | Single post |
| GET | `/api/search?q=` | Semantic search via pgvector cosine similarity |
| GET | `/api/recommendations/{slug}` | Related posts via embedding nearest-neighbour |
| GET | `/health` | Health check |

### Frontend (Next.js)

- Pages: `/` (listing), `/[slug]` (post), `/search` (search results)
- ISR with 60-second revalidation for post pages
- Fetches data from FastAPI at build time and on revalidation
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
- `honmaru`: frontend may reach backend; backend may reach PostgreSQL; no other pod-to-pod paths allowed by default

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
