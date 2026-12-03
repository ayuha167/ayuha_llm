# Wiki Log

時系列の追記専用ログです。各エントリは `## [YYYY-MM-DD] <ingest|query|lint|blog|init> | <タイトル>` で始めます（`grep "^## \[" wiki/log.md | tail -5` で直近履歴を取得可能）。

## [2026-12-02] init | LLM Wiki ハーネス初期構築
- Created: `AGENTS.md`, `schema/`, `raw/`, `wiki/`, `blog/`
- Summary: Andrej Karpathy の LLM Wiki パターンに基づき、思考整理・ブログ執筆用の日本語ハーネスを構築。

## [2026-12-02] ingest | 2020年以降の過去ブログ記事53本（ayuha167）とペルソナ層構築
- Source: `raw/blog-archive/`（2020-01-06 〜 2026-06-07 の計53記事）
- Updated: `AGENTS.md`, `raw/AGENTS.md`, `wiki/AGENTS.md`, `blog/AGENTS.md`, `wiki/index.md`, `wiki/persona/*`, `wiki/concepts/*`
- Summary: 過去ブログ53本を不変の一次ソースとして抽出し、文体・思考様式・思想の方向性を継承する `wiki/persona/` 層および主要コンセプト4ページを構築。

## [2026-12-02] ingest | 配信技研の長編論考2冊（競技シーンの哲学／ストリーマーはどこから来て）と専門用語検索ルール追加
- Source: `raw/documents/競技シーンの哲学.pdf`, `raw/documents/ストリーマーはどこから来て.pdf`（＋テキスト抽出 `.txt`）
- Updated: `AGENTS.md`, `raw/AGENTS.md`, `wiki/sources/philosophy-of-competitive-scene.md`, `wiki/sources/streamer-where-from.md`, `wiki/persona/worldview.md`, `wiki/index.md`
- Summary: 2冊のPDFを一次ソースとして保存・テキスト抽出し、要約ページ作成と worldview 更新を実施。あわせて `AGENTS.md` に専門・人文・哲学用語の周辺コンテキスト検索ルールを追記。
