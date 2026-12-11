from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"


def find_latest_result_directory() -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    candidates = [
        path for path in RESULTS_DIR.iterdir()
        if path.is_dir()
        and (path / "my_clips.csv").exists()
        and (path / "my_transcript.csv").exists()
    ]
    if not candidates:
        raise FileNotFoundError(
            "results内にmy_clips.csvとmy_transcript.csvを含む結果フォルダがありません。"
        )
    return max(candidates, key=lambda path: path.stat().st_mtime)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def timecode_to_seconds(timecode: str, fps: int) -> float:
    hours, minutes, seconds, frames = map(int, timecode.replace(";", ":").split(":"))
    return hours * 3600 + minutes * 60 + seconds + frames / fps


def seconds_to_hms(seconds: float) -> str:
    total = max(0, round(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"


def compact_text(text: str) -> str:
    return " ".join(text.replace("\r", " ").replace("\n", " ").split())


def build_timeline(clips: list[dict[str, str]], fps: int) -> tuple[list[str], float]:
    lines: list[str] = []
    total_duration = 0.0
    first_record = clips[0].get("record_in_tc", "00:00:00:00")
    base_seconds = timecode_to_seconds(first_record, fps)

    for row in clips:
        text = compact_text(row.get("text", ""))
        if not text:
            continue
        record_in = row.get("record_in_tc", "")
        record_out = row.get("record_out_tc", "")
        if record_in and record_out:
            start = timecode_to_seconds(record_in, fps)
            end = timecode_to_seconds(record_out, fps)
        else:
            start = base_seconds + total_duration
            end = start + float(row.get("duration", 0) or 0)
        relative_start = max(0.0, start - base_seconds)
        relative_end = relative_start + max(0.0, end - start)
        lines.append(
            f"【{seconds_to_hms(relative_start)} ～ {seconds_to_hms(relative_end)}】\n{text}"
        )
        total_duration = max(total_duration, relative_end)
    return lines, total_duration


def build_transcript_lines(transcript: list[dict[str, str]]) -> list[str]:
    lines: list[str] = []
    for row in transcript:
        text = compact_text(row.get("text", ""))
        if not text:
            continue
        start = float(row.get("start", 0) or 0)
        end = float(row.get("end", 0) or 0)
        confidence = row.get("overlap_ratio", "")
        review = row.get("review", "")
        extras = []
        if confidence:
            extras.append(f"信頼度: {confidence}")
        if review:
            extras.append(f"要確認: {review}")
        suffix = " / " + " / ".join(extras) if extras else ""
        lines.append(
            f"【元動画 {seconds_to_hms(start)} ～ {seconds_to_hms(end)}{suffix}】\n{text}"
        )
    return lines


def get_source_name(result_dir: Path, settings: dict[str, Any]) -> str:
    source_info = load_json(result_dir / "source.json")
    original_video = source_info.get("original_video")
    if original_video:
        return Path(str(original_video)).name
    if settings.get("source_clip_name"):
        return str(settings["source_clip_name"])
    return result_dir.name


def main() -> None:
    result_dir = find_latest_result_directory()
    clips = read_csv(result_dir / "my_clips.csv")
    transcript = read_csv(result_dir / "my_transcript.csv")
    settings = load_json(result_dir / "settings.json")
    if not clips:
        raise RuntimeError("my_clips.csvに有効なクリップがありません。")

    fps = int(settings.get("video_fps", 60))
    source_name = get_source_name(result_dir, settings)
    timeline_lines, total_duration = build_timeline(clips, fps)
    transcript_lines = build_transcript_lines(transcript)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    content = f"""==================================================
YouTube動画情報 作成依頼
==================================================

【元動画】
{source_name}

【生成日時】
{generated_at}

【編集後の完成予定尺】
{seconds_to_hms(total_duration)}

【依頼】
このファイルを基に、YouTube公開用のinformation.txtを作成してください。

次の内容を含めてください。

1. 動画タイトル候補を3案
2. 推奨タイトルと、その選定理由
3. YouTube用の章立て
4. 動画内に配置する要点字幕を約10件
5. YouTube概要欄
6. ハッシュタグ候補

【タイトルの条件】
・動画内容と一致させる
・主要な検索語を自然に含める
・YouTubeでクリックされやすい問題提起や関心を含める
・過剰な煽り、事実と異なる断定、内容の誇張は避ける
・検索性だけでなく視聴維持率と信頼性も考慮する
・3案は「検索意図型」「問題提起型」「主張型」のように役割を分ける

【章立ての条件】
・最初の章は必ず00:00から始める
・20分前後なら5～8章を目安にする
・話題、論点、具体例、結論の切り替わりを基準にする
・章名だけでも動画全体の流れが理解できるようにする
・時刻は下記の編集後タイムラインを基準にする

【要点字幕の条件】
・全文字幕ではなく、編集で入れる要約・補足テロップ
・20分前後なら約10件を目安にする
・機械的な等間隔ではなく重要な場面へ配置する
・音声を聞いていない視聴者でも流れを追いやすい内容にする
・問題提起、主要な主張、因果関係、具体例、補足、結論を優先する
・各字幕について、表示時刻、表示文章、目的、推奨表示時間を示す
・原則1～2行で読みやすくする
・YouTubeの自動文字起こしと併用して分かりやすい情報にする

【YouTube概要欄の条件】
・冒頭2～3行で動画のテーマと視聴価値を明示する
・動画内容を自然な文章で要約する
・章立てを目次として含める
・内容にない事実や主張は追加しない
・検索語を不自然にならない範囲で含める
・必要に応じてハッシュタグを最後に付ける

【出力形式】
・そのままinformation.txtとして保存できるプレーンテキスト
・タイトル、章立て、字幕案、概要欄を明確な見出しで分ける
・Markdownの表は使わない

==================================================
編集後タイムライン
==================================================

{chr(10).join(timeline_lines)}

==================================================
元動画上の本人発言
==================================================

{chr(10).join(transcript_lines)}

==================================================
補足
==================================================

・章および字幕の時刻は、必ず「編集後タイムライン」の時刻を使ってください。
・「元動画上の本人発言」の時刻は内容確認用であり、YouTubeの章や字幕時刻には使用しないでください。
"""

    output_path = result_dir / "video_requirements.txt"
    output_path.write_text(content, encoding="utf-8")
    print("動画情報作成用ファイルを生成しました。")
    print(f"対象結果: {result_dir}")
    print(f"完成予定尺: {seconds_to_hms(total_duration)}")
    print(f"保存先: {output_path}")


if __name__ == "__main__":
    main()
