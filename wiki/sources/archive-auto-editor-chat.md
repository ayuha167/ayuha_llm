---
type: source-summary
title: "アーカイブ自動編集くん — 開発・活用チャット履歴"
date: 2026-12-09
raw_source: "raw/youtube/archive_auto_editor_chat.txt"
tags: [youtube, video-editing, davinci-resolve, automation, whisper, pyannote, tool]
---

# アーカイブ自動編集くん — 開発・活用チャット履歴

## 概要
ライブ配信のアーカイブ映像から自分が話している区間だけを自動抽出し、DaVinci Resolve 用の編集素材（EDL・字幕・タイトル・概要欄等）まで一気通貫で生成する自作ツール**「アーカイブ自動編集くん」**の開発から実運用に至る全記録（全302ターン・24,581行の ChatGPT 対話ログ）。

Windows 11 + RTX 4070 環境での Python / FFmpeg / pyannote / Whisper 環境構築から始まり、GUI アプリ化、無音・フィラー除去や単語単位アライメント（v2.0）によるカット精度の極限までの改善、さらには YouTube 公開用のタイトル・章立て・要約字幕（Lower 3rd）・概要欄を生成する「情報を作成」「Resolve素材を作成」機能の追加を経て、2026年12月時点で約20本近い動画制作に継続活用されている。

## 開発・活用の歴史（フェーズ別）

### Phase 1: 環境構築とプロトタイプ（Turn 001〜060）
- **課題**: ライブ配信アーカイブから自分が喋っている箇所を手動で切り抜き、DaVinci Resolve で要点字幕をつけて YouTube へアップする作業の自動化。
- **技術選定**: Windows 11 + RTX 4070（CUDA）上で、FFmpeg（音声抽出）＋ `pyannote`（話者分離）＋ `faster-whisper`（文字起こし）を組み合わせ、DaVinci Resolve 向けの EDL / CSV を出力する構成（v0.1〜v0.5）。
- **乗り越えた壁**: PowerShell 実行ポリシー、FFmpeg のビルド選定、PyTorch の CPU/CUDA 切り替え、`pyannote` の gated repo 認証、`torchcodec` や `cublas64_12.dll` 不足エラーを順次解消。

### Phase 2: GUI アプリ化と v1.1 への刷新（Turn 061〜105）
- **GUI化**: 毎回コマンドを打つ手間を省くため、動画をドラッグ＆ドロップして実行できる GUI アプリ（`archive_auto_editor.bat` / `archive_auto_editor.py`）を構築。
- **フォルダ刷新**: `C:\clip-extractor` から独立した `C:\archive_auto_editor_v1.1` へ移行し、前回の成果物削除や「えー」「あのー」等のフィラー除外機能を追加。
- **実運用トラブル対応**: 54分の動画（`抑止力.mp4`）が16分半で途切れる問題（音声ストリーム処理）、CPU 実行に戻ってしまう問題（GPU 再有効化）、DaVinci Resolve のメディアプール参照ミス（前動画が読み込まれる問題）などを実データでデバッグ。

### Phase 3: カット精度の徹底改善と v2.0（Turn 106〜174）
- **課題**: BGM がある区間や発話前の空白が残る、語頭が切れる（「よし喋るか」→「喋る」）、後半で発話が二重に流れる、といった微細な編集ズレ。
- **解決**: `pre_padding_seconds` / `post_padding_seconds` / `merge_gap_seconds` の調整に加え、セグメント単位から**単語単位アライメント（`align_words.py`）へ移行する v2.0** を実装。VFR/CFR・タイムベースの確認を経て、自動カット編集機能として完成宣言。

### Phase 4: YouTube 公開情報・DaVinci Resolve 素材生成の統合（Turn 175〜255）
- **「情報を作成」ボタン**: `my_transcript.csv` と `my_clips.csv` から `video_requirements.txt` を出力。ChatGPT Plus（API 課金なし）に渡すことで、SEO/マーケティングを意識したタイトル案3つ、章立て（タイムスタンプ）、要点字幕案（20分動画で10個前後・基本1行・読点控えめ）、過去動画フォーマット準拠の概要欄・プレイリスト導線を含む `information.txt` を生成するフローを確立。
- **「Resolve素材を作成」ボタン**: 冒頭2秒のタイトル表示、Lower 3rd 字幕（独自フォント・スタイル）、クロマキー処理した `Ending.mov` という固有の編集スタイルを再現するため、SRT 出力や Fusion テンプレート（`Ayuha_Lower3rd_v3.setting` / DRB テンプレート）、DaVinci Resolve スクリプト（`Ayuha_Apply_LowerThird.py`）による V2 トラック自動配置まで構築。

### Phase 5: 継続的な実運用（Turn 256〜302）
- 完成したパイプラインを使い、2026年秋〜12月にかけて約20本近い動画の `video_requirements.txt` → `information.txt` 生成を反復運用。
- 書き出し時のブロックノイズ対策（DaVinci Resolve のビットレート調整）や、初の対話形式動画への対応など、運用しながら細部をアップデートしている。

## 関連する概念・ページ
- [アーカイブ自動編集くん（ツール・動画編集ワークフロー）](../entities/archive-auto-editor.md)
- [YouTubeチャンネル（@ayuha167）直近50本 文字起こしアーカイブ](youtube-ayuha167-recent50.md)

## 未解決の問い・次のアクション
- 今後、このリポジトリ（LLM Wiki）側で `video_requirements.txt` から `information.txt` を生成する際にも、本チャットで確立された字幕・章立て・概要欄のルールをそのまま引き継げる。
