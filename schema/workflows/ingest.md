# Workflow: Ingest（取り込み）

`raw/` に新しい思考メモや外部資料が追加されたときに実行するワークフロー。

## 手順

1. **ソースの精読**
   - 対象の `raw/` ファイルを読み込む。画像参照がある場合は `raw/assets/` の画像も確認する。
   - `raw/` のファイル自体は絶対に編集しない。
2. **要点の抽出と対話（必要に応じて）**
   - 主要な主張・アイデア・気づき・疑問点を抽出する。
   - 単一ソースの対話的取り込みでは、どこを重視して Wiki に反映するかユーザーに確認してもよい。バッチ取り込み時は自律的に進める。
3. **ソース要約ページの作成**
   - [`schema/templates/source-summary.md`](../templates/source-summary.md) に従い、`wiki/sources/` に要約ページを作成する。
   - 元の `raw/` ファイルへのリポジトリルート基準パス（例: `raw/thoughts/...`）を `raw_source` に明記する。
4. **Wiki 全体の更新（Compounding）**
   - `wiki/index.md` を確認し、関連する既存ページ（`wiki/concepts/`, `wiki/entities/`, `wiki/syntheses/`）を特定する。
   - 該当ページに新しい知見を統合し、相互リンク（`[[page-name]]` または相対 Markdown リンク）を張る。
   - 既存の主張と矛盾・更新がある場合は、上書き消去せず「いつ・どのソースで考えが変わったか」を明記する。
   - 新しく独立したページにすべき概念・人物・ツール・テーマがあれば、対応するテンプレート（[`concept.md`](../templates/concept.md) / [`entity.md`](../templates/entity.md)）を使って作成する。
5. **インデックスとログの更新**
   - `wiki/index.md` に新規・更新ページを反映する（1行サマリー付き）。
   - `wiki/log.md` の末尾に以下の形式で追記する：
     ```markdown
     ## [YYYY-MM-DD] ingest | <ソースタイトル>
     - Source: `raw/...`
     - Updated: `wiki/sources/...`, `wiki/concepts/...`
     - Summary: 1〜2行の変更概要
     ```
