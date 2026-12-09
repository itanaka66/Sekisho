# ADR-0004: M0 をインストーラ先行からローカル開発環境先行に変更する

**Status**: Accepted
**Date**: 2026-12-10

## Context

旧 M0 (commit `338a6ce`) は「Go CLI インストーラを先に作る」方針だった。
その骨格として以下が存在したが、以下の問題があった。

| 旧 M0 の成果物 | 問題 |
|-------------|------|
| `installer/main.go`（cobra スタブ） | 実クラスタなしでは動作確認できない |
| Helm チャート骨格のみ | `helm lint` を通す templates/ がない |
| `docker-compose.yml` なし | ローカルで何も動かせない |
| pgvector のみ（Qdrant なし） | ユーザー確認の「PostgreSQL と Vector DB 両方」に反する |
| `docs/adr/` なし | 設計判断の根拠がどこにも残っていない |

また、CLI インストーラ（helm SDK + kubectl + 対話プロンプト）は複雑度が高く、M0 の「足場固め」として適切でなかった。

## Decision

**M0 の目標を「ローカルで全スタックが動く足場」に変更する。**

具体的には：

1. `docker-compose.yml` で k3s + PostgreSQL + Qdrant が起動できる状態を M0 の完了基準とする
2. Go CLI インストーラのスタブは残すが、実装は M1 に先送りする
3. `charts/honmaru/` と `samples/honmaru/migrate/` のディレクトリを M0 で作成する
4. ADR-0001〜0003 を M0 で書く

## Rationale（なぜインストーラ先行をやめたか）

- **ローカルで動かせないと Helm チャートをテストできない** — docker-compose.yml がないと Helm lint 以上のテストができない
- **インストーラは動作するクラスタが前提** — M0 でクラスタがなければ installer も事実上テストできない
- **「本当に動く M0」の方が価値が高い** — ローカルで `docker compose up && curl localhost/health` が通ることは、スタブコードより具体的な進捗を示す

## Consequences

- M1 のスコープが増える（Go CLI インストーラの実装）
- M0 の「何が動いているか」が明確になる（docker compose up で postgres/qdrant/k3s が起動）
- 旧 M0 の Go スタブ・Helm スケルトン・フロントエンドの骨格はそのまま引き継ぐ（CLAUDE.md「旧 M0 からの引き継ぎ」参照）
