============================================================
アーカイブ自動編集くん　使い方・仕様書
============================================================

このファイルは、現在の「アーカイブ自動編集くん」の操作手順と、
各ボタンで生成されるファイルをまとめたものです。

対象フォルダ例：
C:\archive_auto_editor_v1.1


============================================================
【1. このソフトでできること】
============================================================

アーカイブ自動編集くんは、長時間の配信アーカイブから
自分が話している部分を抽出し、DaVinci Resolveで編集しやすい
ファイル一式を作成するためのツールです。

現在は次の作業ができます。

・配信アーカイブから音声を抽出
・話者を分離
・自分の発言を文字起こし
・自分の発言区間だけを抽出
・DaVinci Resolve用EDLを作成
・YouTube動画情報作成用の依頼ファイルを作成
・information.txtからResolve用素材を作成
・lower third用字幕データを作成
・Fusion Title「Ayuha_Lower3rd_v3」配置用データを作成


============================================================
【2. 最初に用意するもの】
============================================================

次のものを用意します。

・編集したい配信アーカイブ動画
  対応例：MP4 / MOV / MKV / M4V / AVI / WEBM

・DaVinci Resolve

・Fusion Titleテンプレート
  Ayuha_Lower3rd_v3.setting

テンプレートは次の場所に配置します。

%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit\Titles

DaVinci Resolveのエフェクトライブラリ内に
「Ayuha_Lower3rd_v3」が表示されれば準備完了です。


============================================================
【3. アーカイブ自動編集くんを起動する】
============================================================

プロジェクトフォルダ内にある

archive_auto_editor.bat

をダブルクリックします。

通常はこのBATファイルからPython環境が呼び出され、
「アーカイブ自動編集くん」の画面が開きます。

起動後、編集したいアーカイブ動画を画面中央へ
ドラッグ＆ドロップします。


============================================================
【4. 「自動編集を開始」ボタン】
============================================================

動画をドラッグ＆ドロップしたあと、

「自動編集を開始」

を押します。

この処理では、おおむね次の順番で解析が行われます。

1. 前回の作業ファイルを整理
2. 動画を作業用フォルダへコピー
3. 音声を抽出
4. 話者を分離
5. 単語時刻つきで文字起こし
6. 自分の話者を判定
7. 自分の発言だけを抽出
8. 発言区間を編集用クリップへまとめる
9. DaVinci Resolve用EDLを作成
10. resultsフォルダへ結果を保存


処理が完了すると、results内に次のようなフォルダができます。

results
└─ 20260726_064855_動画名
   ├─ my_clips.csv
   ├─ my_clips.edl
   ├─ my_transcript.csv
   ├─ transcript.csv
   ├─ words.csv
   ├─ speakers.csv
   ├─ settings.json
   ├─ source.json
   └─ summary.txt


主に使うファイルは次の3つです。

my_clips.edl
  DaVinci Resolveで本編タイムラインを作るためのEDLです。

my_clips.csv
  編集後のクリップ時刻や発言内容を記録したCSVです。

my_transcript.csv
  自分の発言内容を記録した文字起こしCSVです。


============================================================
【5. DaVinci Resolveで本編タイムラインを作る】
============================================================

DaVinci Resolveを起動し、
自動編集で作成された

my_clips.edl

を読み込みます。

EDLを読み込むと、自分が話している部分だけをつないだ
本編タイムラインを作れます。

この時点では、主に次の状態です。

・本編映像
・本編音声
・無音や他話者部分が削除された編集結果

タイトル、lower third、エンディングはまだ追加されていません。


============================================================
【6. 「情報を作成」ボタン】
============================================================

自動編集が完了したあと、

「情報を作成」

を押します。

このボタンは、最新のresultsフォルダにある

・my_clips.csv
・my_transcript.csv
・settings.json
・source.json

などを読み取り、

video_requirements.txt

を作成します。


生成場所：

results
└─ 最新の動画フォルダ
   └─ video_requirements.txt


video_requirements.txtには次の情報が入ります。

・元動画名
・編集後の完成予定尺
・編集後タイムライン上の時刻
・発言内容
・元動画上の発言情報
・タイトル作成条件
・章立て作成条件
・字幕作成条件
・YouTube概要欄作成条件


============================================================
【7. video_requirements.txtをChatGPTへ渡す】
============================================================

生成された

video_requirements.txt

をChatGPTへ添付します。

依頼文の例：

このファイルを基にinformation.txtを作ってください。


ChatGPTでは、次の内容をまとめたinformation.txtを作成します。

・YouTubeタイトル候補
・推奨タイトル
・章立て
・lower third用字幕案
・YouTube概要欄
・ハッシュタグ
・編集上の補足


現在の作成方針：

・章立ては細かく分けすぎない
・10分前後なら1～2章程度
・字幕は要約しすぎず実際の発言に近づける
・短い字幕では読点「、」をあまり使わない
・過去動画と同じ概要欄構成を維持する
・プレイリスト、Discord、プロフィールを残す
・編集上の補足を残す


============================================================
【8. information.txtをresultsへ保存する】
============================================================

ChatGPTから受け取ったinformation.txtを、
元の動画と同じresultsフォルダへ保存します。

例：

results
└─ 20260726_064855_移籍市場
   ├─ my_clips.edl
   ├─ my_clips.csv
   ├─ my_transcript.csv
   └─ information.txt


重要：
information.txtは必ず、対象動画のresultsフォルダへ置きます。


============================================================
【9. 「Resolve素材を作成」ボタン】
============================================================

information.txtを保存したあと、

「Resolve素材を作成」

を押します。

このボタンは、最新のresultsフォルダから
information.txtを探し、DaVinci Resolve用素材を作成します。


生成場所：

results
└─ 最新の動画フォルダ
   └─ resolve_assets
      ├─ my_clips.edl
      ├─ lower_thirds.srt
      ├─ lower_thirds.csv
      ├─ title.txt
      ├─ chapters.txt
      ├─ youtube_description.txt
      ├─ edit_notes.txt
      ├─ resolve_manifest.json
      ├─ Ayuha_Apply_LowerThird.py
      ├─ install_resolve_script.bat
      └─ README_DaVinci.txt


各ファイルの役割：

lower_thirds.srt
  字幕の時刻と文章を確認するためのSRTです。
  DaVinci Resolveへ通常字幕として読み込むこともできます。

lower_thirds.csv
  lower thirdの開始時刻、終了時刻、表示時間、
  1行目、2行目を記録した一覧です。

title.txt
  動画冒頭2秒に表示する推奨タイトルです。

chapters.txt
  YouTube用の章立てです。

youtube_description.txt
  YouTube概要欄です。

edit_notes.txt
  本題から外れる箇所や終了候補などの編集上の補足です。

resolve_manifest.json
  Resolve自動配置用の設定データです。

Ayuha_Apply_LowerThird.py
  DaVinci Resolve内でlower thirdを配置するためのスクリプトです。

install_resolve_script.bat
  上記スクリプトをResolveのスクリプトフォルダへコピーします。


============================================================
【10. lower third配置スクリプトを準備する】
============================================================

resolve_assets内の

install_resolve_script.bat

をダブルクリックします。

スクリプトは通常、次の場所へコピーされます。

%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility


コピー後、DaVinci Resolveを再起動します。

再起動後、メニュー内に次が表示される想定です。

ワークスペース
→ スクリプト
→ Ayuha_Apply_LowerThird


============================================================
【11. Resolveでlower thirdを配置する】
============================================================

DaVinci Resolveで、EDLから作った本編タイムラインを開きます。

次に、

ワークスペース
→ スクリプト
→ Ayuha_Apply_LowerThird

を実行します。

このスクリプトは、resolve_manifest.jsonの情報を使い、

・指定された字幕時刻へ移動
・Fusion Title「Ayuha_Lower3rd_v3」を配置
・字幕文章を差し替え
・推奨表示時間への調整を試行

します。


注意：

・Ayuha_Lower3rd_v3.settingがResolveへ登録されている必要があります。
・同じスクリプトを2回実行するとlower thirdが重複する可能性があります。
・最初はタイムラインを複製して試すと安全です。
・配置先トラックはResolve側の選択状態に依存する場合があります。
・表示時間が自動変更されない場合はlower_thirds.csvを見て手動調整します。


============================================================
【12. 冒頭タイトルを入れる】
============================================================

動画冒頭の最初の2秒にタイトルを表示します。

title.txtにある文章を使い、
現在使用しているFusion Title

ノーマルピンク16

へ入力します。

想定配置：

・開始位置：動画先頭
・表示時間：約2秒
・トラック：上位ビデオトラック
・本編映像の上へ重ねる

タイトルは別映像として前へ追加するのではなく、
本編冒頭へ重ねるため、字幕時刻を2秒ずらす必要はありません。


============================================================
【13. ending.movを追加する】
============================================================

本編の最後に

Ending.mov

を配置します。

Ending.movは緑背景を使用しているため、
現在のプロジェクトと同じクロマキー処理を適用します。

現在の方式：

・Colorページで緑をQualifier選択
・アルファ出力へ接続
・背景を透明化
・本編末尾へ配置

Ending.movは、プロジェクト直下またはassetsフォルダへ
置いておくと管理しやすいです。

例：

C:\archive_auto_editor_v1.1\Ending.mov

または

C:\archive_auto_editor_v1.1\assets\Ending.mov


============================================================
【14. YouTubeへ公開する】
============================================================

DaVinci Resolveで最終調整後、動画を書き出します。

YouTube公開時には、resolve_assets内の

・youtube_description.txt
・chapters.txt
・title.txt

を使います。

概要欄には現在、次の順番で情報を入れます。

1. 動画固有の説明
2. 関連動画や参考リンク
3. プレイリスト
4. Discord
5. 章立て
6. アユハのプロフィール
7. 配信チャンネル
8. Twitter
9. ハッシュタグ


============================================================
【15. 全体の作業手順】
============================================================

1. archive_auto_editor.batを起動
2. アーカイブ動画をドラッグ＆ドロップ
3. 「自動編集を開始」を押す
4. results内のmy_clips.edlをResolveへ読み込む
5. 「情報を作成」を押す
6. video_requirements.txtをChatGPTへ渡す
7. 受け取ったinformation.txtをresultsへ保存
8. 「Resolve素材を作成」を押す
9. install_resolve_script.batを実行
10. DaVinci Resolveを再起動
11. Ayuha_Apply_LowerThirdを実行
12. 冒頭2秒へタイトルを追加
13. 本編末尾へEnding.movを追加
14. 動画を書き出す
15. title.txt、chapters.txt、youtube_description.txtを使ってYouTubeへ公開


============================================================
【16. 困ったときの確認】
============================================================

■GUIが起動しない

・archive_auto_editor.batを実行しているか
・.venvが作成されているか
・setup_environment.batを実行済みか


■自動編集を開始できない

・動画をドラッグ＆ドロップしたか
・対応形式の動画か
・動画ファイルが他ソフトでロックされていないか


■情報を作成できない

・先に自動編集を完了しているか
・results内にmy_clips.csvとmy_transcript.csvがあるか


■Resolve素材を作成できない

・最新のresultsフォルダにinformation.txtがあるか
・information.txtの見出しが変更されていないか


■Ayuha_Apply_LowerThirdが表示されない

・install_resolve_script.batを実行したか
・DaVinci Resolveを再起動したか
・Fusion\Scripts\Utilityにスクリプトがあるか


■lower thirdの見た目が違う

・Ayuha_Lower3rd_v3.settingが正しい場所にあるか
・フォント「源暎ゴシックN」がWindowsに入っているか


■lower thirdが重複した

・配置スクリプトを複数回実行していないか
・必要なら直前の操作を取り消すか、複製前のタイムラインへ戻す


============================================================
【17. 主なフォルダ構成】
============================================================

C:\archive_auto_editor_v1.1
├─ archive_auto_editor.bat
├─ Ending.mov
├─ app
│  ├─ archive_auto_editor.py
│  ├─ extract_audio.py
│  ├─ diarize.py
│  ├─ transcribe.py
│  ├─ align_words.py
│  ├─ create_edl.py
│  ├─ generate_information.py
│  └─ generate_davinci_assets.py
├─ config
│  └─ settings.json
├─ input
├─ output
├─ cache
├─ assets
└─ results


============================================================
【18. バックアップについて】
============================================================

Pythonファイルを更新するときは、上書き前に
古いファイルをバックアップしてください。

例：

archive_auto_editor.py
→ archive_auto_editor_backup.py

generate_davinci_assets.py
→ generate_davinci_assets_backup.py


また、正常に完成したresultsフォルダと
DaVinci Resolveプロジェクトも削除せずに残しておくと安全です。


============================================================
以上
============================================================
