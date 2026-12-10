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
              │  cert-manager     │  selfsigned CA / Let's Encrypt ACME
              │  (sekisho-system) │  or user-provided PEM
              └───────────────────┘
                       │
       ┌───────────────┼───────────────┐
       │               │               │
 ┌─────▼─────┐  ┌──────▼──────┐  ┌────▼────┐
 │  honmaru  │  │  monitoring │  │  ...    │
 │ namespace │  │  namespace  │  │         │
 └─────┬─────┘  └──────┬──────┘  └─────────┘
       │                │
  ┌────┴──────────────────────┐   ┌──────────────────────┐
  │  Honmaru workloads        │   │  Node Exporter (DS)  │
  │  ┌────────────────┐       │   │  Prometheus           │
  │  │  Next.js front │       │   │  Grafana              │
  │  │  (Deployment)  │       │   └──────────────────────┘
  │  └────────────────┘       │
  │  ┌────────────────┐       │   ┌──────────────────────┐
  │  │  FastAPI back  │       │   │  Wazuh Manager        │  (--profile wazuh)
  │  │  (Deployment)  │       │   │  Wazuh Indexer        │
  │  └────────────────┘       │   │  Wazuh Dashboard      │
  │  ┌────────────────┐       │   │  Wazuh Agent sidecar  │
  │  │  PostgreSQL    │       │   │  Alerts Collector     │
  │  │  + pgvector    ◄───────┼───┤  (→ wazuh_alerts DB) │
  │  │  (StatefulSet) │       │   └──────────────────────┘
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
| `k3s` | `rancher/k3s:v1.29.3-k3s1` | 127.0.0.1:6443 | Local Kubernetes node |
| `postgres` | `pgvector/pgvector:pg16` | 127.0.0.1:5432 | Relational DB + pgvector |
| `qdrant` | `qdrant/qdrant:v1.9.2` | 127.0.0.1:6333/6334 | Vector search engine |

**Wazuh プロファイル** (`docker compose --profile wazuh up -d`):

| Service | Image | Ports | Purpose |
|---------|-------|-------|---------|
| `wazuh-manager` | `wazuh/wazuh-manager:4.7.3` | 127.0.0.1:1514/1515/55000 | Wazuh Manager + API |
| `wazuh-indexer` | `wazuh/wazuh-indexer:4.7.3` | 127.0.0.1:9200 | OpenSearch ベースのインデックス |
| `wazuh-dashboard` | `wazuh/wazuh-dashboard:4.7.3` | 127.0.0.1:443 | Kibana ベースの管理 UI |
| `wazuh-agent` | （postgres コンテナに同梱） | — | PostgreSQL ログの収集・フィルタリング |
| `wazuh-collector` | （自作、既刊実装） | — | Wazuh アラート → PostgreSQL 書き込み |

Wazuh は既定では起動しない。軽量な開発環境を保つため、明示的に `--profile wazuh` を指定する。

### Linux ホスト前提条件（Wazuh Indexer）

Wazuh Indexer は OpenSearch をベースとしており、**Linux カーネルの `vm.max_map_count` が 262144 以上**でないと起動しない。

```bash
# 一時的に設定（再起動で元に戻る）
sudo sysctl -w vm.max_map_count=262144

# 永続化（/etc/sysctl.conf に追記）
echo 'vm.max_map_count=262144' | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

`dev/init.sh` は `--profile wazuh` 起動前に `vm.max_map_count` を確認し、
262144 未満の場合は上記コマンドを案内して中断する。

> macOS / Windows (Docker Desktop) ではホスト OS ではなく Docker VM 内で設定が必要。
> Docker Desktop 4.x は起動時に自動設定するため通常は手動設定不要。

### Wazuh 必要メモリ

Wazuh を `--profile wazuh` で起動する場合、以下の RAM が必要:

| コンポーネント | 最小 | 推奨 |
|--------------|------|------|
| Wazuh Manager | 1 GB | 2 GB |
| Wazuh Indexer (OpenSearch) | 4 GB | 8 GB |
| Wazuh Dashboard | 512 MB | 1 GB |
| **合計** | **~6 GB** | **~11 GB** |

Wazuh なし（既定構成）では k3s + postgres + qdrant の合計で **~2 GB** あれば動作する。

### Quick start

```bash
# Full stack (k3s + postgres + qdrant)
docker compose up -d

# Wazuh SIEM を追加（要 vm.max_map_count=262144、RAM 6GB 以上）
docker compose --profile wazuh up -d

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
  ├─ Prompt: Ingress controller (nginx — 既定 / Traefik)
  ├─ Prompt: TLS mode
  │     ├─ selfsigned    → cert-manager SelfSigned CA (ドメイン不要、ローカル開発向け)
  │     ├─ letsencrypt   → email address, staging(既定)/prod ACME
  │     └─ custom        → PEM file paths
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
- **cert-manager** with ClusterIssuer（selfsigned CA / Let's Encrypt staging + prod）
- **NetworkPolicy** baseline for `sekisho-system`

Key values:

```yaml
ingress:
  controller: nginx   # nginx | traefik

tls:
  mode: selfsigned    # selfsigned | letsencrypt | custom
  letsencrypt:
    email: ""
    server: staging   # staging | prod
  custom:
    certSecret: ""    # 既存の kubernetes.io/tls Secret 名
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

## Yagura — オブザーバビリティ & SIEM

> 実装詳細は M6 チェックリスト ([MILESTONES.md](MILESTONES.md)) を参照。

### メトリクス監視スタック

| コンポーネント | 名前空間 | 役割 |
|--------------|---------|------|
| Node Exporter | `monitoring` (DaemonSet) | ホスト CPU / メモリ / ディスク メトリクス |
| Prometheus | `monitoring` | メトリクス収集・アラート評価 |
| Grafana | `monitoring` | ダッシュボード・アラート可視化 |

### Wazuh SIEM 構成

Wazuh は `docker compose --profile wazuh` で起動するオプションコンポーネント。

#### PostgreSQL Agent + フィルター

Honmaru の PostgreSQL コンテナには Wazuh Agent をサイドカーとして付与する。
Agent は PostgreSQL のログを監視し、ログ転送前に次のフィルターを適用する:

- **SQL フィルター**: `statement:` を含む行をドロップしてクエリ本文を送信しない
  （既刊『AI自律型サイバー防御システム 構築マニュアル』実装を再利用）
- **認証失敗ルール** rule 100100〜100106: 一定時間内の認証失敗を相関検知し
  Wazuh アラートを発火する（既刊実装を再利用）

#### Wazuh アラート Collector

Collector は Wazuh Manager の REST API からアラートを取得し、PostgreSQL の
`wazuh_alerts` スキーマに保存する。

**セキュリティ設計**:

```
原則                  実装
──────────────        ─────────────────────────────────────────
最小権限ロール         wazuh_collector ロールは INSERT のみ
                      SELECT / UPDATE / DELETE は GRANT しない
TLS 接続              PostgreSQL 接続は sslmode=verify-full
                      Wazuh API 接続は TLS 証明書検証あり
fail-closed           Wazuh API または PostgreSQL に接続できない場合
                      Collector は起動せず即座に終了する
                      —「確認できないなら書かない」
```

---

## Metsuke — ローカル LLM 構造化提案

Yagura が収集したデータを Metsuke（目付）が読み、構造化提案 (YAML) を生成する。

### Ollama デプロイモード

インストール時に 3 モードから選択する:

| モード | 説明 |
|--------|------|
| `bundled` | Sekisho が Ollama コンテナを同梱・管理する。GPU あり/なし自動切り替え。 |
| `external` | 既存 Ollama サーバーの URL を指定する（`HONMARU_OLLAMA_BASE_URL`）。 |
| `none` | LLM 機能を無効化する。Metsuke は起動するが提案生成は行わない。 |

#### GPU サポート（bundled モード）

NVIDIA GPU がある場合は Compose オーバーライドで有効化する:

```bash
# GPU あり
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d

# GPU なし（CPU フォールバック）
docker compose up -d
```

`docker-compose.gpu.yml` は `ollama` サービスだけを上書きし、
`deploy.resources.reservations.devices` で NVIDIA GPU を予約する。
`nvidia-container-toolkit` が導入されていない場合はエラーになるため、
インストーラーは起動前に `nvidia-smi` の存在を確認し、GPU モードを選択可能にする。

```yaml
# docker-compose.gpu.yml（抜粋）
services:
  ollama:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

**必要条件**: NVIDIA GPU、CUDA ドライバー、nvidia-container-toolkit。
GPU なしの場合は CPU でも動作するが、推論速度は大幅に低下する
（Llama 3.1 8B 相当で GPU 約 5 token/s、CPU 約 1 token/s が目安）。

### 入力ソース

| ソース | 取得方法 | 追加時期 |
|--------|---------|---------|
| Prometheus メトリクス | PromQL API | M7 |
| Grafana ログサマリー | Loki API | M7 |
| Wazuh アラート | `wazuh_alerts` スキーマ (PostgreSQL) | M7 |
| Wazuh エージェント状態 | Wazuh REST API | M7 |

### プロンプトインジェクション対策

Wazuh アラートの `description` / `data` フィールドは外部入力（攻撃者が制御可能）。
LLM に渡す前に:

1. アラートフィールドをシステムプロンプトから分離し、ユーザーターンとして渡す
2. 文字列長を上限（例: 2048 文字）でクリップ
3. 制御文字・埋め込みプロンプト開始パターン（`<|`, `###`, `---` 等）をサニタイズ

---

## Bugyo — ポリシー & 承認

### Wazuh RBAC との対応

| Wazuh ロール | Bugyo 権限 |
|-------------|-----------|
| `wazuh-admin` | `bugyo-approver` — 承認・却下・ポリシー編集 |
| `wazuh-readonly` | `bugyo-viewer` — 提案・アラートの閲覧のみ |

Bugyo は Wazuh の JWT トークンを検証し、ロールを Kubernetes RBAC に変換する。

---

## Ishigaki — Action Gateway

> 既刊『AI自律型サイバー防御システム 構築マニュアル』の Action Gateway 設計を反映。

### 設計原則

承認済み提案は **Action Gateway** を唯一の実行経路として通過する。
直接 kubectl を呼び出すパスは存在しない。

```
Bugyo 承認キュー
      │
      ▼
 Action Gateway
  ├─ dry-run フェーズ:  kubectl apply --dry-run=server
  │   └─ 差分を Bugyo UI に表示 → 人が最終確認
  └─ 本実行フェーズ:  kubectl / helm（人が最終承認後のみ）
      ├─ 最小権限 ServiceAccount で実行
      ├─ シェルコマンド直接実行・eval 禁止
      └─ 結果（成功 / 失敗 / ロールバック）を Goyocho に記録
```

**fail-closed**: Gateway が停止・到達不能のとき、Bugyo は承認キューへの書き込みを拒否する。
提案はキューに積まれたまま保留され、Gateway 復旧後に処理される。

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
- `monitoring`: Prometheus may scrape all namespaces; Grafana may query Prometheus; no inbound traffic from other namespaces by default

### Secrets

- Certificates are stored as Kubernetes TLS secrets managed by cert-manager (selfsigned CA / Let's Encrypt) or created by the installer from user-provided PEM files
- Database credentials are stored as Kubernetes Secrets; never in `values.yaml` or committed files
- The installer generates random passwords at install time and prints them once
- Wazuh 認証情報（Manager API キー、Indexer パスワード）は `docker compose --profile wazuh` 起動時に `dev/init.sh` で生成し `.env` に保存する

---

## TLS Decision

At install time the user chooses:

**Self-signed CA（既定、ローカル開発向け）**
- cert-manager に SelfSigned ClusterIssuer を作成し、自己署名 CA 証明書を発行
- CA 証明書を OS のトラストストアに追加することでブラウザ警告を消せる
- 公開ドメイン不要 — ローカル k3s 環境でそのまま動作する

**Let's Encrypt**
- cert-manager is installed with a `ClusterIssuer` pointing to Let's Encrypt ACME v2
- **Staging が既定**: 本番ドメインで試す前にステージングで検証する（レートリミット回避）
- Certificates auto-renew 30 days before expiry

**User-provided certificate**
- Installer reads `--cert-file` and `--key-file` PEM paths
- Creates a `kubernetes.io/tls` Secret in `sekisho-system`
- cert-manager is still installed but the Let's Encrypt issuer is not created
- User is responsible for renewal

---

## Milestones

See [MILESTONES.md](MILESTONES.md).
