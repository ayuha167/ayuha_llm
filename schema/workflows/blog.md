# Workflow: Blog（ブログ執筆・清書）

`wiki/` に蓄積された思考や考察をもとに、公開用ブログ記事を構成・執筆・清書するワークフロー。

## ステージ管理

1. **ネタ選定・構成案（Outline）**
   - `wiki/index.md` から関連ページを横断的に読み込み、記事の核となる主張・想定読者・構成案を提示する。
2. **下書き作成（Draft）**
   - [`schema/templates/blog-post.md`](../templates/blog-post.md) を使い、`blog/drafts/YYYY-MM-DD-<slug>.md` を作成する。
   - フロントマターの `sources` に参照した `wiki/` ページ（リポジトリルート基準のパス）を記録し、思考のトレーサビリティを保つ。
   - `blog/index.md` の `Drafts / Polishing` に追加する。
3. **清書・推敲（Polish）**
   - ユーザーとの対話を通じて、論理の流れ、トーン＆マナー、具体例、導入と結論を磨き上げる。
   - ステータスを `polishing` に更新し、`blog/index.md` と同期する。
   - **公開前チェック**: 個人情報、社外秘、未公開プロジェクト名、特定の第三者への配慮漏れがないか必ず確認する。
   - 外部プラットフォームへ入稿する本文からは、内部管理用のフロントマター（`sources` 等）や編集用 HTML コメント（`<!-- ... -->`）を除外する。
4. **公開完了（Publish）**
   - 公開が確定したら `blog/drafts/` から `blog/published/` へ移動し、ステータスを `published`、`published_url` を更新する。
   - `blog/index.md` を更新（`Drafts / Polishing` から `Published` へ移動）し、`wiki/log.md` に `## [YYYY-MM-DD] blog | <記事タイトル>` を追記する。
   - 執筆中に生まれた新しい洞察があれば、`wiki/` にも逆流（還元）する。
