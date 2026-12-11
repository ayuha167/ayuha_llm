# アーカイブ自動編集くん — 開発引き継ぎドキュメント（HANDOVER.md）

本ドキュメントは、ライブ配信アーカイブから YouTube 向け解説・切り抜き動画を自動生成するローカルツール **「アーカイブ自動編集くん」** の開発・運用状況を別の AI（Gemini）へ引き継ぐための仕様・経緯まとめです。

> **参照元**:
> - 再現用ソースコード一式: `tools/archive-auto-editor/`（本リポジトリ内に格納済み・約 248 KB、`.venv` と大容量データ除く）
> - 開発・運用対話ログ: `raw/youtube/archive_auto_editor_chat.txt`（全302ターン・24,581行）
> **最終更新**: 2026-12-11（実コード反映・最新版）

---

## 1. アプリの概要・目的・ターゲット環境

### 概要・目的
ライブ配信のアーカイブ動画（主に独白形式の解説・論考、まれに対話形式）から、**自分が喋っている区間だけを自動抽出して無音・フィラーをカット**し、**DaVinci Resolve で即座に編集・YouTube 公開できる素材一式（EDL、文字起こし、タイトル・章立て・要点字幕・概要欄、Resolve 自動配置スクリプト等）** を生成するためのローカル自動化アプリ。

### 動画制作の定番フォーマット（ゴール）
- **冒頭2秒**: 動画タイトル文字を表示
- **本編（V1）**: 自動カット（EDL）でテンポよく整えたトーク映像
- **要点字幕（V2 / Lower 3rd）**: 20分動画で10個前後を目安に配置。基本1行・短い文では読点「、」を控える。「音を聞いていなくても YouTube の自動文字起こしと併用すれば前後関係や要点がわかる」設計
- **エンディング**: 最後にクロマキー透過した `Ending.mov` を流す
- **YouTube 公開情報**: SEO / マーケティングを意識したタイトル案3つ、タイムスタンプ付き章立て、過去動画フォーマット準拠の概要欄・プレイリスト導線

### ターゲット環境・技術スタック
| 項目 | 内容 |
| --- | --- |
| **OS** | Windows 11 |
| **GPU** | NVIDIA GeForce RTX 4070（CUDA 対応） |
| **言語** | Python（仮想環境 `.venv` 利用） |
| **GUI** | `tkinter` + `tkinterdnd2`（動画ファイルのドラッグ＆ドロップ対応） |
| **音声処理** | `FFmpeg` / `ffprobe`、`soundfile`（音声抽出・波形読み込み） |
| **話者分離** | `pyannote.audio`（環境変数 `HF_TOKEN` による Hugging Face 認証、`speaker-diarization-community-1` 系） |
| **文字起こし** | `faster-whisper`（CUDA / GPU 実行、単語単位タイムスタンプ対応） |
| **依存パッケージ** | `requirements.txt`: `tkinterdnd2`, `soundfile`, `faster-whisper`, `pyannote.audio`（＋CUDA 版 `PyTorch`） |
| **深層学習基盤** | `PyTorch`（CUDA ビルド。`cublas64_12.dll` 等の CUDA ランタイム依存解消済み） |
| **動画編集ソフト** | DaVinci Resolve（EDL 読み込み、SRT 字幕、Fusion Title `.setting`、DRB テンプレート、Python スクリプト API 連携） |
| **AI 連携（情報生成）** | OpenAI API 従量課金は使わず、ChatGPT Plus（手動ファイル受け渡し）方式を採用 |

---

## 2. 現在のディレクトリ構成と主要ファイルの役割

Windows 実機では `C:\archive_auto_editor_v1.1` で稼働。本リポジトリの **`tools/archive-auto-editor/`** に再現用のソースコード・設定・テンプレート一式（約 248 KB）を格納済みです。

```text
tools/archive-auto-editor/（Windows実機: C:\archive_auto_editor_v1.1\）
├─ archive_auto_editor.bat          # アプリ起動用バッチファイル（ダブルクリックで GUI 起動）
├─ setup_environment.bat            # 環境構築用バッチファイル
├─ archive_auto_editor.spec         # PyInstaller ビルド設定
├─ requirements.txt                 # 依存ライブラリ（tkinterdnd2, soundfile, faster-whisper, pyannote.audio）
├─ README_archive_auto_editor.txt   # ユーザー向け操作マニュアル
├─ Version1.1_変更内容.txt          # v1.1 の変更点メモ
├─ test_pyannote.py                 # pyannote 単体疎通テスト（HF_TOKEN 確認）
├─ config/
│   └─ settings.json                # 各種チューニング設定（話者・FPS・パディング・フィラー14語等）
├─ assets/
│   └─ Ayuha_Lower3rd_Template.drb  # DaVinci Resolve 用 Lower 3rd テンプレートビン（DRB）
└─ app/
    ├─ archive_auto_editor.py       # GUI 本体（D&D受付、「自動編集を開始」「情報を作成」「Resolve素材を作成」）
    ├─ main.py                      # パイプライン統括エントリーポイント
    ├─ extract_audio.py             # FFmpeg で動画から解析用 WAV 音声を抽出
    ├─ diarize.py                   # pyannote による話者分離 → speakers.csv 生成（HF_TOKEN 使用）
    ├─ transcribe.py                # faster-whisper による文字起こし（単語タイムスタンプ出力）
    ├─ align_words.py               # 【v2.0中核】話者分離結果と単語単位タイムスタンプを突合し発話区間を精密化
    ├─ create_edl.py                # 抽出区間から DaVinci Resolve 用 EDL / my_clips.csv を生成
    ├─ generate_information.py      # my_transcript.csv と my_clips.csv から video_requirements.txt を生成
    ├─ generate_davinci_assets.py   # information.txt から Resolve 向け素材一式（SRT/CSV/スクリプト等）を生成
    ├─ speaker_summary.py           # 話者ごとの発話集計サマリー
    ├─ gpu_check.py                 # CUDA / GPU 動作チェック
    ├─ align.py / select_speaker.py # 旧セグメント単位アライメント用（レガシー）
    └─ *_old.py                     # 旧バージョン退避ファイル（archive_auto_editor_old.py 等）
```

※ Windows 実機には上記に加えて `.venv\`、`input\`、`cache\`、`output\`、`results\<YYYYMMDD_HHMMSS_動画名>\` が存在します。
※ DaVinci Resolve 側には、カスタム Fusion Title テンプレート `Ayuha_Lower3rd_v3.setting` が `%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit\Titles` に配置済み。

---

## 3. 実装済みの機能と処理フロー

### 全体の作業フロー（実運用中）
1. **アプリ起動・動画投入**
   - `archive_auto_editor.bat` を起動し、アーカイブ動画（`.mp4`）を GUI にドラッグ＆ドロップ。
2. **「自動編集を開始」ボタン**
   - `extract_audio.py` → `pyannote`（話者分離） → `faster-whisper`（文字起こし） → `align_words.py`（単語単位アライメント・フィラー除外・空白除去） → `create_edl.py`。
   - `results/<実行フォルダ>/` に `my_clips.edl`、`my_clips.csv`、`my_transcript.csv` を出力。
3. **「情報を作成」ボタン**
   - `generate_information.py` が最新の `my_transcript.csv` と `my_clips.csv` を読み込み、`video_requirements.txt` を生成。
4. **AI による公開情報生成（手動連携）**
   - ユーザーが `video_requirements.txt` を AI に渡し、タイトル案3つ・章立て・要点字幕案・YouTube 概要欄を含む `information.txt` を作成。
   - 作成した `information.txt` を対象動画の `results/` フォルダへ保存。
   - ※2026年秋〜12月にかけて、すでに約20本近い動画制作でこのサイクルが安定稼働している。
5. **「Resolve素材を作成」ボタン**
   - `generate_davinci_assets.py` が `information.txt` を解析し、`resolve_assets/` に SRT、CSV、`resolve_manifest.json`、`Ayuha_Apply_LowerThird.py`、`install_resolve_script.bat` を生成。
6. **DaVinci Resolve 側での仕上げ**
   - `my_clips.edl` を読み込み（V1 に本編映像を配置）。
   - `install_resolve_script.bat` を実行 → Resolve 再起動 → `ワークスペース > スクリプト > Ayuha_Apply_LowerThird` を実行し、V2 に Lower 3rd 字幕を自動配置（または `lower_thirds.srt` を利用）。
   - 冒頭2秒タイトル・ウォーターマーク・`Ending.mov` を整え、ブロックノイズ対策のビットレート設定で書き出し。

---

## 4. これまでの対話で決定した重要な設計方針・技術選定の理由

1. **セグメント単位から「単語単位アライメント（`align_words.py` / v2.0）」への移行**
   - **理由**: 初期版（セグメント単位の `align.py` + `select_speaker.py`）では、BGM がある区間での無音残存、発話の語頭切れ（「よし喋るか」→「喋る」）、タイムライン後半での発話重複が発生したため。単語単位のタイムスタンプに加え、`config/settings.json` の実運用パラメータ（`pre_padding_seconds: 0.45`, `post_padding_seconds: 0.85`, `merge_gap_seconds: 0.75`, `minimum_clip_seconds: 0.8`, `word_group_gap_seconds: 0.55`, `word_onset_extra_guard_seconds: 0.35`, `remove_filler_only_segments: true` 等）で語頭保護・前後救済を行うことで実用レベルのカット精度を達成した。
2. **GPU（RTX 4070 / CUDA）必須化**
   - **理由**: CPU 実行では16分の動画でも処理に長時間を要したため。CUDA 対応 PyTorch と `faster-whisper` の GPU 実行を確立し、高速処理を実現。
3. **API 課金なし・`video_requirements.txt` 経由の AI 連携**
   - **理由**: ユーザーは ChatGPT Plus 契約済みであり、OpenAI API の別途従量課金を避けたい方針。GUI から `video_requirements.txt` を吐き出し、チャット経由で `information.txt` を作る半自動フローを採用した（将来的にローカル LLM や API へ差し替えやすい疎結合設計）。
4. **DaVinci Resolve 字幕自動配置における DRB テンプレート方式の採用**
   - **理由**: 通常の SRT 字幕では DaVinci Resolve 固有の Fusion 装飾や独自 Lower 3rd スタイル（フォント・色・縁取り・Y座標）を完全に再現できないため、Fusion Title テンプレート（`Ayuha_Lower3rd_v3.setting`）をベースにした DRB（`.drb`）＋ Resolve Python スクリプト（`AppendToTimeline()` で V2 へ配置）方式を採用した。
5. **環境・出力の完全分離**
   - **理由**: 旧環境（`C:\clip-extractor`）への依存や、前回動画の残骸ファイルが DaVinci Resolve のメディアプールで誤参照される事故（例：`移籍市場.mp4` を処理したのに `抑止力.mp4` が読み込まれる）を防ぐため、単一フォルダ完結＋実行日時フォルダごとの出力構成とした。

---

## 5. 未解決のバグ、現在の課題、次に実装しようとしていたタスク

### 最優先の未解決バグ・課題
1. **DRB 経由で V2 に自動挿入された字幕が「編集不可（画像形式 / Compound Clip 扱い）」になる問題**
   - **現象**: `Ayuha_Apply_LowerThird.py` により V2 トラックへ正しい時刻・フォントで字幕を自動配置すること自体は成功しているが、挿入されたクリップがインスペクタからテキスト編集できない状態になっている。
   - **原因**: `Ayuha_Lower3rd_Template.drb` の中身が、直接編集可能な Fusion Title ではなく **Fusion Title を内包した Compound Clip（複合クリップ）** として書き出されていたため。
   - **解決方針（未検証・次のアクション）**:
     1. DaVinci Resolve の空タイムラインに `Ayuha_Lower3rd_v3` を直接配置（複合クリップ化しない）し、仮テキスト `LOWER THIRD TEMPLATE` を設定。
     2. タイムライン上の Fusion Title をそのままメディアプールの `Ayuha_Lower3rd_Template` ビンへドラッグし、`Ayuha_Lower3rd_Clip` にリネーム。
     3. 古い Compound Clip を削除してビンを `Ayuha_Lower3rd_Template.drb` として再書き出しし、`C:\archive_auto_editor_v1.1\assets\` を上書き。
     4. 再配置後、`GetFusionCompByIndex(1)` で内部の Text+ テキストが API から書き換え・手動編集できるか検証する。

### 運用上の課題・今後の拡張候補
2. **対話形式動画への最適化**
   - 基本は独白解説を想定しているが、2026年11月以降に対話形式の動画も登場している。話者分離や `information.txt` 生成時の対話形式向けプロンプト・字幕フォーマットの洗練。
3. **冒頭2秒タイトル・ウォーターマーク・`Ending.mov` の自動配置拡張**
   - 現状は Lower 3rd 字幕の自動配置が中心。冒頭タイトルや `Ending.mov` の自動配置まで Resolve スクリプトに組み込む余地がある。
4. **`information.txt` 生成のさらなる省力化**
   - 現在は毎回 `video_requirements.txt` を手動で AI に渡している。プロンプト・出力ルール（読点控えめ・1行字幕・過去動画準拠の概要欄・プレイリスト導線）を固定化したテンプレート運用、または将来的な API / ローカル LLM 連携の検討。
5. **リポジトリ上のソースコードについて**
   - 再現に必要なソースコード・設定・テンプレート一式はすべて本リポジトリの `tools/archive-auto-editor/` に格納済み。コード改修やレビューはこのディレクトリを直接参照して進めることができる（`.venv` のみ環境依存のため除外）。
