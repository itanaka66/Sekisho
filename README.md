# Sekisho (関所)

**Sekisho** は「AI は提案し、関所（ポリシー＋人の承認）が実行を決める」AI 防衛プラットフォームです。
Kubernetes 上に Ingress・TLS・観測基盤・ローカル LLM 提案エンジン・承認 UI・ハッシュチェーン監査ログを段階的に構築します。

The name 関所 (*sekisho*) means "checkpoint" or "barrier gate" in Japanese — an entry point where nothing passes without authorization.

## 設計思想

| 役割 | コンポーネント | 説明 |
|------|--------------|------|
| 守る対象 | **Honmaru** (本丸) | WordPress → AI CMS サンプルアプリ |
| 入口管理 | **Otemon** (大手門) | HA LB 2台 + 仮想IP |
| 見張り台 | **Yagura** (矢倉) | Node Exporter / Prometheus / Grafana + Wazuh SIEM |
| 目付役 | **Metsuke** (目付) | Ollama ローカル LLM による構造化提案 |
| 奉行所 | **Bugyo** (奉行) | YAML ポリシー + 人の承認 UI |
| 御用帳 | **Goyocho** (御用帳) | ハッシュチェーン監査ログ |
| 石垣 | **Ishigaki** (石垣) | Action Gateway — 模擬実行 → 本実行・最小権限 RBAC |

## Repository layout

```
installer/          Go CLI — interactive installer
charts/sekisho/     Helm chart — Sekisho control plane
charts/honmaru/     Helm chart — Honmaru sample application
samples/honmaru/    Sample app (WordPress migration → AI-enhanced CMS)
  backend/          Python FastAPI (PostgreSQL + Qdrant)
  frontend/         Next.js TypeScript
  migrate/          WordPress XML → Honmaru import scripts
docs/               Architecture, milestones, ADRs
dev/                Local development helpers
```

## Quick start (local development)

```bash
# 1. Generate passwords (once)
bash dev/init.sh

# 2. Start infrastructure (k3s + PostgreSQL + Qdrant)
docker compose up -d

# 3. Use the local k3s cluster
export KUBECONFIG=$(pwd)/dev/kubeconfig/kubeconfig.yaml
kubectl get nodes

# 4. (Optional) Wazuh SIEM — requires RAM 6 GB+, vm.max_map_count=262144
docker compose --profile wazuh up -d
```

See [docs/DESIGN.md](docs/DESIGN.md) for architecture details and [docs/MILESTONES.md](docs/MILESTONES.md) for the roadmap.

## 関連書籍

本プロジェクトは次の既刊書籍の実装・設計を組み込んでいます。

<!-- リンクは後で追加 -->

| 書籍 | 組み込んだ内容 |
|------|--------------|
| 『AI自律型サイバー防御システム 構築マニュアル』 | Wazuh Agent フィルター・相関ルール (rule 100100〜100106)・Alerts Collector・Action Gateway 設計 |

## 書籍サンプルコード

各章のスタート地点は Git タグ `ch1`〜`ch4` から始められます。

## License

Apache-2.0 — see [LICENSE](LICENSE).
