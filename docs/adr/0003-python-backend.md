# ADR-0003: Honmaru バックエンドに Python / FastAPI を採用する

**Status**: Accepted
**Date**: 2026-12-10

## Context

Honmaru バックエンドには以下の要件がある：

- WordPress XML 解析と PostgreSQL/Qdrant へのデータ投入（移行スクリプト）
- FastAPI による REST エンドポイント（投稿一覧・単体・検索・レコメンデーション）
- OpenAI Embeddings API（または互換 API）の呼び出し
- Qdrant クライアントによるベクタ操作

候補言語：

| 言語 | 強み | 弱み |
|------|------|------|
| **Python** | AI/ML ライブラリが最も成熟（OpenAI SDK、qdrant-client、LangChain など）。FastAPI は async-first で高速。型ヒント + mypy で型安全 | Go より実行速度が劣る |
| Go | 実行速度が速い。installer と同一言語 | AI/ML エコシステムが未熟。go-openai は機能が限定的。Qdrant の Go クライアントはコミュニティ製 |
| Node.js / TypeScript | フロントエンドと言語統一できる | 移行スクリプトや ML ワークフローへの適性が Python より低い |

## Decision

**Python 3.12 / FastAPI を採用する。**

AI 機能（埋め込み生成・ベクタ検索・レコメンデーション）は Python のエコシステムで最も容易に実装できる。FastAPI は OpenAPI 自動生成・Pydantic バリデーション・async/await が標準で、現時点で最速の Python Web フレームワークの一つ。

Vector DB は **Qdrant をプライマリ**とし、PostgreSQL + pgvector は補助的なベクタ演算（SQL クエリとの JOIN が必要な場合）にのみ使用する。これはユーザーが確認した「RDB(PostgreSQL)と Vector DB も使うアーキテクチャ」に対応する。

## Consequences

- 開発依存: `uv`（高速パッケージマネージャ）、`ruff`（linter/formatter）、`mypy --strict`
- installer（Go）と Honmaru backend（Python）で言語が分かれる — CI は別ジョブで管理
- 移行スクリプト（`samples/honmaru/migrate/`）も Python で書くため、バックエンドと依存を共有できる
- pgvector は依存に残すが、主要なベクタ検索クエリは Qdrant に委譲する
