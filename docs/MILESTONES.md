# Sekisho — Milestones

> **プロジェクトの中心思想**: 「AI は提案し、関所（ポリシー＋人の承認）が実行を決める」
> Honmaru は *守る対象* のサンプルです。M5 以降のコンポーネントが AI 防衛システムを構成します。

---

## M0 · Bootstrap ✅

**Goal**: Repository skeleton, documentation, local dev environment (k3s + PostgreSQL + Qdrant).

- [x] Apache-2.0 license
- [x] CLAUDE.md / docs/DESIGN.md / docs/MILESTONES.md
- [x] docs/adr/ — ADR-0001〜0004
- [x] docker-compose.yml (k3s + postgres + qdrant)
- [x] Go module for installer (`installer/`)
- [x] Python project for Honmaru backend
- [x] Next.js project for Honmaru frontend
- [x] Helm chart skeletons (`charts/sekisho/` + `charts/honmaru/`)
- [x] GitHub Actions CI skeleton
- [x] git tag `m0`

---

## M1 · Installer Core

**Goal**: `sekisho install` が k3s またはジェネリック Kubernetes クラスタに Sekisho を一発展開する。

- [ ] クラスタ種別の自動検出（k3s / generic）とオーバーライドフラグ
- [ ] 対話プロンプト: Ingress コントローラー選択 (ingress-nginx — nginx が既定 / Traefik)
- [ ] 対話プロンプト: TLS モード (selfsigned / Let's Encrypt メール入力 / カスタム PEM パス)
- [ ] 対話プロンプト: Honmaru サンプル展開 (yes/no)
- [ ] `helm upgrade --install` で Sekisho チャートを適用
- [ ] `sekisho status` コマンド（Ingress Ready・証明書発行済・Pod 正常を表示）
- [ ] `sekisho uninstall` コマンド
- [ ] CI: installer が Linux / macOS / Windows でビルド成功
- [ ] git tag `m1`

---

## M2 · Honmaru — WordPress 移行 & コア API　*(守る対象)*

**Goal**: WordPress XML エクスポートをインポートし、FastAPI + PostgreSQL でコンテンツを配信する。

- [ ] `migrate/wp_import.py` — WP XML 解析、posts / terms / authors / media を PostgreSQL に挿入
- [ ] Alembic マイグレーション (posts, terms, authors, media テーブル)
- [ ] FastAPI エンドポイント: 投稿一覧・単体・ヘルスチェック
- [ ] `charts/honmaru/` に Deployment / Service / Ingress / PVC テンプレート追加
- [ ] PostgreSQL に対する統合テスト
- [ ] git tag `m2`

---

## M3 · Honmaru — AI 機能　*(守る対象)*

**Goal**: pgvector + Qdrant による意味検索とコンテンツレコメンデーション。

- [ ] 埋め込みパイプライン: 本文をチャンク分割 → 埋め込み API 呼び出し → Qdrant upsert
- [ ] `GET /api/search?q=` — Qdrant による意味検索
- [ ] `GET /api/recommendations/{slug}` — 最近傍 (kNN) 関連投稿
- [ ] 埋め込みプロバイダー設定 (OpenAI / Ollama)
- [ ] 埋め込み API 呼び出しのレート制限とキャッシュ
- [ ] git tag `m3`

---

## M4 · Honmaru — Next.js フロントエンド　*(守る対象)*

**Goal**: ISR による高速な公開 Web サイト。

- [x] トップページ (`/`) — 投稿一覧・ページネーション
- [x] 投稿ページ (`/[slug]`) — ISR (60 秒 revalidation)
- [x] 検索ページ (`/search`) — `/api/search` を呼び出し
- [x] カテゴリ・タグアーカイブページ（`GET /api/terms?taxonomy=` + posts taxonomy filter）
- [x] メディア処理（画像配信）— Next.js Image 最適化設定
- [x] Tailwind CSS レスポンシブレイアウト
- [x] Vitest コンポーネントテスト
- [x] HTML サニタイズ（sanitize-html で script/on*/javascript: 除去）
- [x] セキュリティヘッダー（CSP / X-Content-Type-Options / Referrer-Policy / frame-ancestors）
- [x] Frontend Dockerfile（standalone + 非 root）
- [x] 検索レート制限（Next.js 内プロセス; 20 req/min/IP）
- [x] git tag `m4`

---

## M5 · Otemon (大手門) — HA エントリーポイント

**Goal**: 2 台の LB ノードと仮想 IP による高可用 Ingress。単一障害点を排除する。

- [x] MetalLB または keepalived で仮想 IP (VIP) を設定
      （`charts/sekisho/templates/metallb.yaml` — IPAddressPool + L2Advertisement post-install hook）
- [x] Ingress ノード 2 台構成 + VIP フェイルオーバー確認
      （L2Advertisement の `nodeSelectors: sekisho.io/lb-node=true`; `values.yaml` の `nodeCount`）
- [x] `sekisho install` で LB 台数・VIP アドレスをプロンプト
      （`installer/internal/prompt/survey.go` ステップ 5; `installer/internal/config/config.go`）
- [x] ヘルスチェック: LB ノード 1 台停止時に VIP が切り替わることを自動テスト
      （`installer/internal/cluster/ha_test.go` — `//go:build integration`; `TEST_VIP` を指定して実行）
- [ ] **検索レート制限を ingress-nginx へ移行**: Honmaru Ingress に
  `nginx.ingress.kubernetes.io/limit-rpm` アノテーションを追加し、
  Next.js 内の in-process rate limiter（単一インスタンスのみ有効）を削除する。
- [ ] **CSP nonce 対応**: `'unsafe-inline'` を Next.js の nonce 方式 CSP
  (`Content-Security-Policy-Report-Only` → 本番適用) に移行する。
- [ ] **Next.js 15 移行**: `async params / headers` API 変更への対応（`page.tsx` の
  props を `Promise<{…}>` に更新、`next/headers` を `await` に変換）。
  fix/deps-security で 14.2.35 に留め、15.x への更新は本タスクで実施する。
- [ ] git tag `m5`

---

## M6 · Yagura (矢倉) — ログ・メトリクス・SIEM

**Goal**: 決定論的かつ改ざん困難なオブザーバビリティ基盤と SIEM。Metsuke (M7) の入力を提供する。

### メトリクス監視

- [ ] Node Exporter を全ノードに DaemonSet で展開
- [ ] Prometheus を `monitoring` 名前空間に Helm でデプロイ（Node Exporter + Kubernetes メトリクスを収集）
- [ ] Grafana をデプロイし、Kubernetes / Honmaru ダッシュボードを設定
- [ ] アラートルール: 異常レスポンス率・Pod クラッシュ・ディスク使用率
- [ ] `sekisho status` にメトリクス概要を追加

### Wazuh SIEM（`docker compose --profile wazuh`）

> 既刊『AI自律型サイバー防御システム 構築マニュアル』の構成を組み込む。

- [ ] `docker-compose.yml` に `wazuh` プロファイルを追加:
      Wazuh Manager・Wazuh Indexer・Wazuh Dashboard（公式 Docker Compose 構成）。
      `docker compose up -d`（プロファイル未指定）では起動しない — 軽量構成を既定に保つ。
- [ ] Linux ホスト前提条件チェック: `vm.max_map_count` が 262144 未満の場合は
      起動をブロックし設定方法を案内する（`dev/init.sh` に自動チェックを追加）。
- [ ] Honmaru PostgreSQL コンテナに Wazuh Agent をサイドカーとして付与:
      - SQL 文（`statement:` を含む行）をログ転送前に除去するフィルター（既刊実装を再利用）
      - 認証失敗の相関検知ルール: rule 100100〜100106（既刊実装を再利用）
- [ ] Wazuh アラート → PostgreSQL 専用スキーマ (`wazuh_alerts`) へ保存する Collector:
      - 最小権限ロール: `INSERT` のみ付与 — `SELECT` / `UPDATE` / `DELETE` は GRANT しない
      - TLS 接続（証明書検証あり、`verify-full`）
      - Wazuh API または PostgreSQL に接続できないときは起動しない（fail-closed）
      - 既刊実装を再利用
- [ ] git tag `m6`

---

## M7 · Metsuke (目付) — ローカル LLM 構造化提案

**Goal**: Ollama 上のローカル LLM が Yagura のデータを読んで構造化提案 (YAML) を生成する。
外部 API には問い合わせない。

- [ ] Ollama デプロイモード: `bundled`（Sekisho が同梱）/ `external`（URL 指定）/ `none`（無効）
- [ ] インストール時プロンプトでモードを選択
- [ ] GPU サポート (bundled モード):
      `docker-compose.gpu.yml` を用意し、NVIDIA GPU がある場合は
      `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up -d`
      で Ollama コンテナに GPU を割り当てる。GPU なしの場合は CPU フォールバック
      （`docker-compose.yml` のみ）で動作継続する。
- [ ] 提案スキーマ定義 (`docs/proposal-schema.yaml`): アクション種別・対象・根拠・信頼度
- [ ] 入力ソース:
      - Prometheus / Grafana からメトリクス・ログサマリー
      - **Wazuh アラート**（`wazuh_alerts` スキーマ経由、M6 Collector が書き込んだデータ）
      - **Wazuh API**（リアルタイムのエージェント状態・アクティブアラートの照会）
- [ ] 構造化出力 (JSON/YAML) の Pydantic バリデーション
- [ ] プロンプトインジェクション対策:
      - Wazuh アラート本文はシステムプロンプトから分離し、ユーザーターンとして渡す
      - アラートフィールドの文字列長・文字種を制限してから LLM に投入
- [ ] 提案は「提案キュー」に積むだけ — 自動実行しない
- [ ] git tag `m7`

---

## M8 · Bugyo (奉行) — ポリシー＋承認 UI

**Goal**: YAML ポリシーが承認フローを定義し、人が承認 UI で提案を審査・決裁する。

- [ ] ポリシー形式定義 (`policy/` ディレクトリ, YAML): アクション許可リスト・承認者ロール・タイムアウト
- [ ] ポリシーバリデーター（CI で自動チェック）
- [ ] 承認 UI: 未決の提案一覧・詳細・承認 / 却下ボタン
- [ ] Kubernetes RBAC と Wazuh RBAC の対応付け:
      - Kubernetes `bugyo-approver` ClusterRole を持つユーザーのみ承認 UI を操作可
      - Wazuh の `wazuh-admin` ロールを持つユーザーを `bugyo-approver` にマッピング
      - 読み取り専用の `wazuh-readonly` は Bugyo UI の閲覧のみ許可（承認・却下不可）
- [ ] 提案 → 承認 → Ishigaki (M10) 実行キューへの一方向フロー
- [ ] タイムアウト: 未承認提案は設定時間後に自動却下
- [ ] git tag `m8`

---

## M9 · Goyocho (御用帳) — ハッシュチェーン監査ログ

**Goal**: 全操作（提案・承認・却下・実行）を改ざん検知可能なハッシュチェーンに記録する。

- [ ] ハッシュチェーン設計: `entry_hash = SHA-256(prev_hash ∥ timestamp ∥ actor ∥ action ∥ payload)`
- [ ] PostgreSQL テーブル `audit_log` にチェーン書き込み
- [ ] `sekisho audit verify` コマンド: チェーン全体を検証し壊れたリンクを報告
- [ ] 全コンポーネント（Metsuke / Bugyo / Ishigaki）が Goyocho クライアントを通じて書き込み
- [ ] 書き込みは追記専用 (`INSERT` のみ、`UPDATE` / `DELETE` は GRANT しない)
- [ ] git tag `m9`

---

## M10 · Ishigaki (石垣) — 模擬実行→本実行・最小権限 RBAC

**Goal**: 承認済み提案を「まず模擬実行で確認し、人が承認してから本実行」するフロー。
最小権限 RBAC で爆発半径を最小化する。

### Action Gateway（既刊『AI自律型サイバー防御システム 構築マニュアル』の設計を反映）

Bugyo が承認した提案は **Action Gateway** を唯一の実行経路として通過する。
Gateway が停止・不到達のときは実行がブロックされる（fail-closed）。

- [ ] Action Gateway の実装:
      - 承認済み提案を「実行キュー」から逐次取り出し、`kubectl` / `helm` のみで実行
      - シェルコマンドの直接実行・任意コード評価は禁止
      - 実行前に `--dry-run=server` で差分検証、結果を Bugyo UI に表示
      - Bugyo の最終承認後に本実行
      - 最小権限 ServiceAccount（操作対象の名前空間・リソース種別に限定した ClusterRole）
      - Gateway が到達不能なとき Bugyo は承認キューを受け付けない（fail-closed）
- [ ] `dry-run` 結果を Bugyo UI に表示 → 人が最終承認
- [ ] 本実行フェーズ: 承認後に実際の kubectl / helm を適用
- [ ] 各コンポーネント用の最小権限 ServiceAccount + ClusterRole/Role 定義
- [ ] 名前空間間のアクセスは NetworkPolicy で明示的に制限
- [ ] 実行結果（成功 / 失敗 / ロールバック）を Goyocho に記録
- [ ] git tag `m10`

---

## M11 · 攻撃・プロンプトインジェクション再現テスト

**Goal**: AI 防衛システム全体に対する敵対的テストで穴を発見・修正する。

- [ ] プロンプトインジェクション: Wazuh アラート経由で Metsuke に悪意ある命令を混入させる再現テスト
- [ ] プロンプトインジェクション: Yagura ログ経由の同様テスト
- [ ] ポリシーバイパス: 正規承認フローを迂回して Action Gateway / Ishigaki を直接呼び出せないか検証
- [ ] 監査ログ改ざん: Goyocho のハッシュチェーン整合性チェックの突破テスト
- [ ] RBAC 昇格: 最小権限 ServiceAccount からのエスカレーション試行
- [ ] DoS / レートリミット: Metsuke への大量リクエストによる提案キュー枯渇
- [ ] 自動化: 上記をテストスイートとして CI に組み込み、回帰検知
- [ ] セキュリティレポート (`docs/security-report.md`) に修正内容を記録
- [ ] git tag `m11`
