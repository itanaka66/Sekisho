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
- [ ] 対話プロンプト: Ingress コントローラー選択 (ingress-nginx / Traefik)
- [ ] 対話プロンプト: TLS モード (Let's Encrypt メール入力 / カスタム PEM パス)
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

- [ ] トップページ (`/`) — 投稿一覧・ページネーション
- [ ] 投稿ページ (`/[slug]`) — ISR (60 秒 revalidation)
- [ ] 検索ページ (`/search`) — `/api/search` を呼び出し
- [ ] カテゴリ・タグアーカイブページ
- [ ] メディア処理（画像配信）
- [ ] Tailwind CSS レスポンシブレイアウト
- [ ] Vitest コンポーネントテスト
- [ ] git tag `m4`

---

## M5 · Otemon (大手門) — HA エントリーポイント

**Goal**: 2 台の LB ノードと仮想 IP による高可用 Ingress。単一障害点を排除する。

- [ ] MetalLB または keepalived で仮想 IP (VIP) を設定
- [ ] Ingress ノード 2 台構成 + VIP フェイルオーバー確認
- [ ] `sekisho install` で LB 台数・VIP アドレスをプロンプト
- [ ] ヘルスチェック: LB ノード 1 台停止時に VIP が切り替わることを自動テスト
- [ ] git tag `m5`

---

## M6 · Yagura (矢倉) — ログ・メトリクス収集

**Goal**: 決定論的かつ改ざん困難なオブザーバビリティ基盤。Metsuke (M7) の入力を提供する。

- [ ] Prometheus + Loki を `monitoring` 名前空間に Helm でデプロイ
- [ ] 全 Sekisho / Honmaru コンポーネントから Prometheus メトリクスを収集
- [ ] Loki によるログ集約（標準出力 → 構造化 JSON）
- [ ] 決定論的集計: メトリクス値は冪等なカウンタ/ゲージのみ（float 合計を避ける設計）
- [ ] アラートルール: 異常レスポンス率・Pod クラッシュ・ディスク使用率
- [ ] `sekisho status` にメトリクス概要を追加
- [ ] git tag `m6`

---

## M7 · Metsuke (目付) — ローカル LLM 構造化提案

**Goal**: Ollama 上のローカル LLM が Yagura のデータを読んで構造化提案 (YAML) を生成する。
外部 API には問い合わせない。

- [ ] Ollama デプロイモード: `bundled`（Sekisho が同梱）/ `external`（URL 指定）/ `none`（無効）
- [ ] インストール時プロンプトでモードを選択
- [ ] 提案スキーマ定義 (`docs/proposal-schema.yaml`): アクション種別・対象・根拠・信頼度
- [ ] Yagura からメトリクス・ログサマリーを取得し LLM に投入
- [ ] 構造化出力 (JSON/YAML) の Pydantic バリデーション
- [ ] プロンプトインジェクション対策: 入力をシステムプロンプトから分離、文字列長・文字種制限
- [ ] 提案は「提案キュー」に積むだけ — 自動実行しない
- [ ] git tag `m7`

---

## M8 · Bugyo (奉行) — ポリシー＋承認 UI

**Goal**: YAML ポリシーが承認フローを定義し、人が承認 UI で提案を審査・決裁する。

- [ ] ポリシー形式定義 (`policy/` ディレクトリ, YAML): アクション許可リスト・承認者ロール・タイムアウト
- [ ] ポリシーバリデーター（CI で自動チェック）
- [ ] 承認 UI: 未決の提案一覧・詳細・承認 / 却下ボタン
- [ ] 承認 UI は Kubernetes RBAC の `bugyo-approver` ClusterRole を持つユーザーのみ操作可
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

**Goal**: 承認済み提案を「まず模擬実行で確認し、人が承認してから本実行」するフロー。最小権限 RBAC で爆発半径を最小化する。

- [ ] `dry-run` フェーズ: `kubectl apply --dry-run=server` でマニフェスト検証、差分を表示
- [ ] `dry-run` 結果を Bugyo UI に表示 → 人が最終承認
- [ ] 本実行フェーズ: 承認後に実際の kubectl / helm を適用
- [ ] 各コンポーネント用の最小権限 ServiceAccount + ClusterRole/Role 定義
- [ ] 名前空間間のアクセスは NetworkPolicy で明示的に制限
- [ ] 実行結果（成功 / 失敗 / ロールバック）を Goyocho に記録
- [ ] git tag `m10`

---

## M11 · 攻撃・プロンプトインジェクション再現テスト

**Goal**: AI 防衛システム全体に対する敵対的テストで穴を発見・修正する。

- [ ] プロンプトインジェクション: Yagura ログ経由で Metsuke に悪意ある命令を混入させる再現テスト
- [ ] ポリシーバイパス: 正規承認フローを迂回して Ishigaki を直接呼び出せないか検証
- [ ] 監査ログ改ざん: Goyocho のハッシュチェーン整合性チェックの突破テスト
- [ ] RBAC 昇格: 最小権限 ServiceAccount からのエスカレーション試行
- [ ] DoS / レートリミット: Metsuke への大量リクエストによる提案キュー枯渇
- [ ] 自動化: 上記をテストスイートとして CI に組み込み、回帰検知
- [ ] セキュリティレポート (`docs/security-report.md`) に修正内容を記録
- [ ] git tag `m11`
