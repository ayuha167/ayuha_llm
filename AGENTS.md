# AGENTS.md — Personal LLM Wiki Harness

このリポジトリは、Andrej Karpathy の **LLM Wiki** パターンに基づき、ユーザーの「普段の思考・アイデア」と「公開ブログ記事」を継続的に蓄積・構造化・清書するためのパーソナルナレッジベースです。

## 基本原則（Golden Rules）

1. **`raw/` は不変（Read-Only）**: 一次ソース（思考メモ・クリップ・画像）は絶対に編集・削除しない。
2. **`wiki/` は LLM が保守する**: 要約・概念整理・相互リンク・矛盾の記録はすべて `wiki/` 内で継続的に更新する。
3. **ナビゲーションを常に最新化**: `wiki/` を変更したら必ず `wiki/index.md`（内容カタログ）と `wiki/log.md`（時系列ログ）を更新する。
4. **公開物と私的思考を分離**: ブログの執筆・清書は `blog/` で行い、公開前にプライバシー・機密情報を含まないことを確認する。
5. **段階的コンテキスト読み込み**: 詳細な手順やテンプレートは必要なときだけ下位階層のドキュメントを読む。
6. **専門・人文・哲学用語の周辺コンテキスト補完**: 難しい用語や人文・哲学用語が登場した際は、曖昧なまま進めず、`wiki/` 内および必要に応じた Web 検索で定義・原典・周辺コンテキストを呼び出した上で思考・執筆を行う。

## ディレクトリ構造とルーティング

| パス | 役割 | 詳細コンテキスト |
| --- | --- | --- |
| `raw/` | **Layer 1: 一次ソース**（思考メモ、Webクリップ、画像） | [`raw/AGENTS.md`](raw/AGENTS.md) |
| `wiki/` | **Layer 2: LLM保守のWiki**（要約・概念・統合知） | [`wiki/AGENTS.md`](wiki/AGENTS.md) / [`wiki/index.md`](wiki/index.md) |
| `blog/` | **Output: ブログ執筆・清書**（下書き・公開済み） | [`blog/AGENTS.md`](blog/AGENTS.md) / [`blog/index.md`](blog/index.md) |
| `schema/` | **Layer 3: スキーマ・運用手順・テンプレート** | [`schema/architecture.md`](schema/architecture.md) |

## 操作別ワークフロー（オンデマンド参照）

タスクに応じて、該当するワークフローファイルを読んでから実行すること。

- **取り込み（Ingest）**: `raw/` に新しい思考メモや資料が追加された → [`schema/workflows/ingest.md`](schema/workflows/ingest.md)
- **検索・統合（Query）**: 過去の思考を横断して質問に答える・考察を深める → [`schema/workflows/query.md`](schema/workflows/query.md)
- **健全性チェック（Lint）**: 矛盾・孤立ページ・リンク漏れを点検する → [`schema/workflows/lint.md`](schema/workflows/lint.md)
- **ブログ執筆・清書（Blog）**: Wiki の知見から公開記事を構成・清書する → [`schema/workflows/blog.md`](schema/workflows/blog.md)
- **思考・文体の継承（Persona）**: ユーザーらしい視点で考える・文章を書く → [`wiki/persona/writing-style.md`](wiki/persona/writing-style.md) / [`wiki/persona/thinking-style.md`](wiki/persona/thinking-style.md) / [`wiki/persona/worldview.md`](wiki/persona/worldview.md)
