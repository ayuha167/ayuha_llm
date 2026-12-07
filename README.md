# ayuha_llm — Personal LLM Wiki

Andrej Karpathy の **[LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)** パターンに基づき、日々の思考・議論・公開ブログ記事を継続的に蓄積・構造化・清書するためのパーソナルナレッジベースです。

## コンセプト

従来の RAG（毎回ゼロから資料を検索して回答を生成する仕組み）とは異なり、**LLM 自身が相互リンクされた Markdown の Wiki（`wiki/`）を継続的に保守・成長させる** 構造をとっています。

- **人間（ユーザー）の役割**: 思考の記録、一次ソースの投入、問いかけ、方向性の判断、ブログ公開の最終承認
- **LLM の役割**: 要約、概念抽出、相互リンク張り、矛盾・変遷の記録、インデックスとログの保守、文体・思考を継承した壁打ち・ブログ清書

## ディレクトリ構成

| パス | 役割 | 備考 |
| --- | --- | --- |
| [`AGENTS.md`](AGENTS.md) | ルートハーネス（薄いエントリポイント） | 基本原則と下位ドキュメントへのルーティング |
| [`raw/`](raw/AGENTS.md) | **Layer 1: 一次ソース（不変 / Read-Only）** | ブログ過去記事、長編論考PDF、YouTube自動字幕、思考メモ |
| [`wiki/`](wiki/AGENTS.md) | **Layer 2: LLM 保守の Wiki** | `index.md` / `log.md` / `persona/` / `sources/` / `concepts/` / `entities/` / `syntheses/` |
| [`blog/`](blog/AGENTS.md) | **Output: 公開ブログ執筆・清書** | `drafts/` → `published/`（出典追跡・公開前チェック付き） |
| [`schema/`](schema/architecture.md) | **Layer 3: 運用手順・テンプレート** | `workflows/`（Ingest / Query / Lint / Blog）、`templates/` |

## 知識体系の軸

- **理論の2本柱**
  - **太陽の書**: 『ストリーマーはどこから来て、何であり、どこへ行くのか』（ライブ配信・個人の自己実現・Authenticity・三位一体理論）
  - **月の書**: 『競技シーンの哲学』（勝利と同意・ルールとエトス・スポーツ哲学）
- **実世界への適用・具体例**
  - 2020年以降の過去ブログ記事（53本）および YouTube チャンネル（`@ayuha167`）直近50本の自動字幕アーカイブを、太陽の書・月の書の延長線上にある実践・具体例として格納しています。
- **ペルソナ継承層（[`wiki/persona/`](wiki/persona/)）**
  - [`writing-style.md`](wiki/persona/writing-style.md)（文体・口調・脚注の癖）、[`thinking-style.md`](wiki/persona/thinking-style.md)（思考様式）、[`worldview.md`](wiki/persona/worldview.md)（思想・価値観・趣向）を参照することで、本人らしい視点での思考・執筆を行います。

## 基本的な使い方

1. **取り込み（Ingest）**: `raw/thoughts/` や `raw/clips/` にメモや資料を置き、エージェントに「取り込んで」と指示する。
2. **検索・壁打ち（Query）**: 「〇〇についてこれまでの考えを整理して」と質問する。価値ある考察は `wiki/syntheses/` へ還元される。
3. **ブログ執筆・清書（Blog）**: 「〇〇をテーマにブログの下書きを作って」と指示すると、`wiki/` の知見と `wiki/persona/` の文体を継承して `blog/drafts/` に作成される。
4. **健全性チェック（Lint）**: 定期的に「Wiki を Lint して」と指示し、矛盾・孤立ページ・リンク切れを点検する。

> Obsidian でこのフォルダを Vault として開くと、グラフビューや `[[Wikiリンク]]` での閲覧・探索が快適に行えます。
