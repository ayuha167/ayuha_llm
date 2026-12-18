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

## [2026-12-07] ingest | YouTubeチャンネル（@ayuha167）直近50本の自動字幕取り込み
- Source: `raw/youtube/`（全50本・日本語自動字幕・合計約38.7万字）
- Updated: `raw/AGENTS.md`, `wiki/sources/youtube-ayuha167-recent50.md`, `wiki/index.md`
- Summary: `@ayuha167` の直近50本の動画から YouTube 自動字幕を取得・保存し、テーマ別カタログおよび要約ページを Wiki に統合。

## [2026-12-07] update | 太陽の書・月の書とYouTube具体例の位置づけを明確化
- Updated: `wiki/sources/streamer-where-from.md`, `wiki/sources/youtube-ayuha167-recent50.md`, `wiki/persona/worldview.md`
- Summary: 『ストリーマーはどこから来て』を「太陽の書」、『競技シーンの哲学』を「月の書」と位置づけ、YouTube動画群をその理論および延長線上で実世界の問題を議論した具体例として構造化。

## [2026-12-09] ingest | アーカイブ自動編集くん 開発・活用チャット履歴
- Source: `raw/youtube/archive_auto_editor_chat.txt`
- Created: `wiki/sources/archive-auto-editor-chat.md`, `wiki/entities/archive-auto-editor.md`
- Updated: `wiki/index.md`
- Summary: ライブ配信アーカイブから YouTube 動画を制作するための自作ツール「アーカイブ自動編集くん」の全302ターン開発・運用ログを保存し、開発史とユーザーの動画編集ワークフローを Wiki に統合。

## [2026-12-10] ingest | 既読書籍リスト（17冊）および太陽の書・月の書・ブログ引用文献の網羅的整理
- Source: `raw/thoughts/reading-list-2026-12-10.md`, `raw/blog-archive/`, `raw/documents/`
- Updated: `wiki/entities/reading-list-and-references.md`, `wiki/persona/worldview.md`, `wiki/index.md`
- Summary: 太陽の書・月の書・過去ブログ53本から引用書籍・論文を全抽出し、ユーザー共有の17冊と統合して分野別の参考文献カタログ（各書籍の核心概念付き）を構築。

## [2026-12-10] ingest | 参照作品・ウェブ資料（鋼の錬金術師・ファイトクラブ・頭文字D・Philosophy of Sport・輪るピングドラム）
- Source: `raw/thoughts/references-and-works-2026-12-10.md`
- Updated: `wiki/entities/reading-list-and-references.md`, `wiki/concepts/narrative-and-media-analysis.md`
- Summary: マンガ・映画・アニメの参照作品4点と SEP「Philosophy of Sport」をカタログおよび作品考察コンセプトへ統合。

## [2026-12-10] ingest | 参照作品追加：ゲーム『ポケットモンスター ブラック・ホワイト』
- Source: `raw/thoughts/references-pokemon-bw-2026-12-10.md`
- Updated: `wiki/entities/reading-list-and-references.md`, `wiki/concepts/narrative-and-media-analysis.md`
- Summary: 経験に関する作品として『ポケモンブラック・ホワイト』（『鋼の錬金術師』と通底）を参照作品カタログおよび作品考察コンセプトへ追加。

## [2026-12-11] ingest | 5作品と哲学的視点の対応（ユーザー見解の統合）
- Source: `raw/thoughts/works-and-philosophy-2026-12-11.md`
- Updated: `wiki/syntheses/works-and-philosophical-lenses.md`, `wiki/index.md`
- Summary: ハガレン（プラグマティズム・現象学・一は全）、ポケモンBW（イギリス経験論・タブララサ・10番どうろ）、ピングドラム（無敵の人・社会否定と徳倫理学の矛盾）、ファイトクラブ、頭文字Dの対応マップを確定・保存。

## [2026-12-11] update | アーカイブ自動編集くんの実ソースコード一式保存と引き継ぎ資料（HANDOVER.md）更新
- Added: `tools/archive-auto-editor/`（再現用ソース・設定・テンプレート一式 約248KB）, `HANDOVER.md`
- Updated: `wiki/entities/archive-auto-editor.md`
- Summary: Windows 実機から持ち込んだ再現用ソースコード一式をリポジトリへ格納し、実コード（`config/settings.json`、`requirements.txt`、`app/` 構成）準拠で Wiki の認識および引き継ぎ資料 `HANDOVER.md` を最新化。

## [2026-12-11] ingest | YouTubeチャンネル（@ayuha167）51〜100本目の自動字幕取り込み
- Source: `raw/youtube/`（新規48本・約36.0万字、重複1本スキップ、字幕不可1本: `yLZi9k6tG3Q`）
- Updated: `wiki/sources/youtube-ayuha167-51-100.md`, `wiki/index.md`
- Summary: 51〜100本目の自動字幕を一次ソースとして保存し、テーマ別カタログおよび要約ページを Wiki に統合（YouTube累計98本・約74.7万字）。

## [2026-12-14] ingest | YouTubeチャンネル（@ayuha167）101〜134本目の自動字幕取り込み
- Source: `raw/youtube/`（新規34本・約19.7万字。135〜170本目は YouTube レート制限により次回取得）
- Updated: `wiki/sources/youtube-ayuha167-101-134.md`, `wiki/index.md`
- Summary: 101〜134本目の自動字幕を一次ソースとして保存し、テーマ別カタログを Wiki に統合（YouTube累計132本・約94.4万字）。

## [2026-12-16] ingest | Desktop/Giken/ライブラリ（哲学ログ・大会運営入門・社会構成主義ノート・所蔵論文カタログ）
- Source: `raw/philosophy-log/`（8本）, `raw/documents/ゲーム大会運営入門/`（10本）, `raw/clips/あなたへの社会構成主義_読書・分析ノート.md`, および `Desktop/Giken/ライブラリ` の論文PDF群（書誌のみ）
- Updated: `raw/AGENTS.md`, `wiki/sources/philosophy-log-summary.md`, `wiki/sources/tournament-management-guide.md`, `wiki/entities/library-papers-catalog.md`, `wiki/index.md`
- Summary: 自作の哲学ログ・大会運営入門原稿・読書ノートを一次ソースとして取り込み、他者著作の論文PDF群は公開リポジトリ上の著作権に配慮して書誌・テーマ別カタログとして Wiki へ統合。

## [2026-12-18] ingest | アユハDiscord の年末年始 ARK: Survival Ascended 恒例企画
- Source: `raw/thoughts/ayuha-discord-ark-2026-12-18.md`
- Created: `wiki/entities/ayuha-discord.md`
- Updated: `wiki/index.md`
- Summary: アユハDiscord で毎年年末年始に新マップのサーバーを立て、ボス撃破まで『ARK: Survival Ascended』をプレイしていることを一次ソースおよびエンティティページとして記録。

## [2026-12-19] fix | 『ビデオゲームの美学』著者訂正およびローカル最新分の同期
- Updated: `wiki/entities/reading-list-and-references.md`, `wiki/persona/worldview.md`
- Summary: 『ビデオゲームの美学』の著者を松永伸司に訂正。あわせてローカルの最新追加分（`ayuha-discord` 等）を GitHub へ反映。

## [2026-12-19] ingest | YouTubeチャンネル（@ayuha167）136〜174本目の自動字幕取り込み（累計171本完了）
- Source: `raw/youtube/`（新規39本追加、累計171本。175本目 `NmOR9djEVuA` のみ字幕取得不可）
- Updated: `wiki/sources/youtube-ayuha167-135-174.md`, `wiki/index.md`
- Summary: GAMER学 RADIO シリーズを含む残り39本を取り込み、テーマ別カタログを Wiki へ統合。
