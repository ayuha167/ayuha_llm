# raw/ — 不変の一次ソース（LLM Read-Only）

このディレクトリはユーザーの生の思考メモ・外部クリップ・画像などの **一次ソース（Source of Truth）** です。

## ルール
- **編集・削除禁止**: LLM はこのディレクトリ内のファイルを読み取るのみとし、内容を変更・移動・削除しないこと。
- **サブディレクトリ構成**:
  - `raw/thoughts/`: 日々の思考メモ、アイデア断片、音声文字起こし、ジャーナル
  - `raw/philosophy-log/`: 哲学・思想に関する探究ログ・対話メモ（ガダマー、ハイデガー、テイラー、マッキンタイア、現象学、陰陽五行等）
  - `raw/blog-archive/`: 過去の公開ブログ記事（2020年以降のアーカイブ等）
  - `raw/documents/`: 書籍原稿・PDF資料・長文ドキュメント（および検索用の抽出テキスト・大会運営入門原稿）
  - `raw/youtube/`: YouTube チャンネル（`@ayuha167`）の自動字幕文字起こしアーカイブ
  - `raw/clips/`: Web記事のクリップ（Obsidian Web Clipper 等）、書籍・ポッドキャストのメモ
  - `raw/assets/`: ローカル保存した画像・添付ファイル
- 新しいファイルが追加されたら [`../schema/workflows/ingest.md`](../schema/workflows/ingest.md) に従って `wiki/` へ取り込むこと。
