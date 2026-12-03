# Architecture — LLM Wiki Harness

本リポジトリは [Andrej Karpathy の LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) の設計思想を、**「普段の思考整理」と「公開ブログ執筆・清書」** のワークフローに最適化した構成です。

## 3層＋出力層のアーキテクチャ

1. **Raw Sources (`raw/`) — 不変の一次ソース**
   - ユーザーが投入する生の思考メモ（`raw/thoughts/`）、Web記事や読書メモ（`raw/clips/`）、画像や添付ファイル（`raw/assets/`）。
   - LLM はここを**読み取るのみ**で、決して書き換えない。すべての知識の Source of Truth。
2. **The Wiki (`wiki/`) — LLM が保守する永続的ナレッジベース**
   - 従来の RAG のように毎回ゼロから検索・再構成するのではなく、LLM が知識をコンパイルして相互リンクされた Markdown 群として蓄積する。
   - `wiki/sources/`（ソース要約）、`wiki/concepts/`（概念・テーマ）、`wiki/entities/`（人物・書籍・ツール）、`wiki/syntheses/`（横断的考察・仮説）で構成。
   - ナビゲーション用の2つの特別ファイル `wiki/index.md`（内容カタログ）と `wiki/log.md`（時系列ログ）を維持する。
3. **The Schema (`AGENTS.md` + `schema/`) — 段階的ハーネス**
   - ルートの `AGENTS.md` は最小限のルールとルーティングのみを持つ薄いエントリポイント。
   - 具体的な運用手順（`schema/workflows/`）、テンプレート（`schema/templates/`）、各ディレクトリのローカル規約（`*/AGENTS.md`）を下位階層に配置し、タスクに応じて必要なコンテキストだけを読み込む。
4. **Blog Output (`blog/`) — 公開記事の執筆・清書レイヤー**
   - `wiki/` に蓄積された思考・概念・考察をもとに、読者向けに構成・清書した公開コンテンツを管理する（`blog/drafts/` → `blog/published/`）。
   - 元の思考（`raw/`）や内部メモ（`wiki/`）とのトレーサビリティを保ちつつ、公開品質とプライバシー保護を担保する。

## 役割分担

- **ユーザー**: 思考の記録、ソースの収集、問いかけ、方向性の判断、最終公開の承認。
- **LLM**: 要約、概念抽出、相互リンク張り、矛盾の検出、インデックスとログの保守、ブログの構成案作成・清書。
