---
type: entity
title: "アーカイブ自動編集くん（動画編集ワークフロー）"
category: "tool"
created: 2026-12-09
updated: 2026-12-11
sources_count: 2
tags: [youtube, video-editing, davinci-resolve, automation, workflow]
---

# アーカイブ自動編集くん（動画編集ワークフロー）

## 概要
ユーザーが自身のライブ配信アーカイブから YouTube 向けの解説・切り抜き動画を量産するために、ChatGPT と共同開発した Windows 向けローカル自動化アプリ（Windows 実機パス：`C:\archive_auto_editor_v1.1`、本リポジトリ保存先：[`tools/archive-auto-editor/`](../../tools/archive-auto-editor/)）および、それを中核とした DaVinci Resolve 編集ワークフロー。

## リポジトリ内の再現用ソースコード一式（約 248 KB）
- **配置先**: [`tools/archive-auto-editor/`](../../tools/archive-auto-editor/)（`.venv`・動画・キャッシュ・過去結果を除外した再現用の最小構成）
- **主要ファイル**:
  - 起動・環境構築: `archive_auto_editor.bat`, `setup_environment.bat`, `requirements.txt`（`tkinterdnd2`, `soundfile`, `faster-whisper`, `pyannote.audio`）, `archive_auto_editor.spec`, `README_archive_auto_editor.txt`
  - 設定: `config/settings.json`（対象話者 `SPEAKER_00`、60fps、単語単位アライメント・救済パラメータ、フィラー14語自動除外等）
  - テンプレート: `assets/Ayuha_Lower3rd_Template.drb`
  - アプリ本体（`app/`）: `archive_auto_editor.py`（GUI）, `main.py`, `extract_audio.py`, `diarize.py`, `transcribe.py`, `align_words.py`, `create_edl.py`, `generate_information.py`, `generate_davinci_assets.py`, `speaker_summary.py`, `gpu_check.py` 等

## ユーザーが動画編集でやっていること（制作スタイル・こだわり）

1. **素材と企画のスタイル**
   - ライブ配信のアーカイブ映像（主に自身の独白による解説・論考、まれに対話形式）をダウンロードし、自分が喋っている箇所をテンポよく切り抜いて YouTube 動画に仕上げる。
2. **編集ソフトと環境**
   - **DaVinci Resolve**（Windows 11 / RTX 4070）を使用。
3. **動画の構成フォーマット（定番スタイル）**
   - **冒頭2秒**: 動画タイトル文字を表示。
   - **本編**: 自動カット（EDL）で無音・フィラーを削いだテンポの良いトーク映像（V1）の上に、要点の **Lower 3rd 字幕**（V2）を配置。
   - **エンディング**: 最後に `Ending.mov`（クロマキーで背景透過）を流す。
4. **要点字幕（Lower 3rd）のポリシー**
   - 20分の動画で10個前後を目安に、話者の主張の要約・補足を配置する。
   - 「音を聞いていなくても、YouTube の自動文字起こしと併用すれば前後関係や要点がわかる」設計を重視。
   - 基本的に**1行**に収め、短い文では読点「、」をあまり入れない。
5. **YouTube 公開情報（SEO・導線）**
   - マーケティング・SEO を意識したタイトル案、タイムスタンプ付きの章立て、過去動画の書式に沿った概要欄・プレイリスト導線を整備する。

## 現在のパイプライン（作業手順）

1. **自動カット＆文字起こし（「自動編集を開始」）**
   - `archive_auto_editor.bat` を起動し、アーカイブ動画（`.mp4`）を GUI へドラッグ＆ドロップ。
   - FFmpeg（音声抽出）→ `pyannote`（話者分離）→ `faster-whisper`（文字起こし）→ `align_words.py`（単語単位アライメント）を実行し、`my_clips.edl` / `my_clips.csv` / `my_transcript.csv` を生成。
2. **要件テキスト生成（「情報を作成」）**
   - `my_transcript.csv` と `my_clips.csv` から `video_requirements.txt` を出力。
3. **公開情報・字幕案の作成（AI 連携）**
   - `video_requirements.txt` を AI に渡し、タイトル案・章立て・要点字幕案・概要欄をまとめた `information.txt` を作成し、最新 `results/` フォルダへ保存。
4. **Resolve 素材生成（「Resolve素材を作成」）**
   - `information.txt` から `lower_thirds.srt` / `lower_thirds.csv` / `resolve_manifest.json` / `Ayuha_Apply_LowerThird.py` 等を `resolve_assets/` に生成。
5. **DaVinci Resolve での仕上げ・書き出し**
   - `my_clips.edl` を読み込んで V1 に本編を配置。
   - 字幕（SRT または Resolve スクリプト＋DRB テンプレートで V2 に配置）、冒頭2秒タイトル、ウォーターマーク、`Ending.mov` を整えて書き出し（ブロックノイズ対策としてビットレートも意識）。

## 関連する概念・ページ
- [アーカイブ自動編集くん — 開発・活用チャット履歴](../sources/archive-auto-editor-chat.md)
- [YouTubeチャンネル（@ayuha167）直近50本 文字起こしアーカイブ](../sources/youtube-ayuha167-recent50.md)
