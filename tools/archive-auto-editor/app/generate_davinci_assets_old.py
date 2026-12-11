from __future__ import annotations

import csv
import json
import re
import shutil
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
ENDING_CANDIDATES = [
    PROJECT_ROOT / "ending.mov",
    PROJECT_ROOT / "Ending.mov",
    PROJECT_ROOT / "assets" / "ending.mov",
    PROJECT_ROOT / "assets" / "Ending.mov",
]


def find_latest_result_directory() -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    candidates = [
        path for path in RESULTS_DIR.iterdir()
        if path.is_dir() and (path / "information.txt").exists()
    ]
    if not candidates:
        raise FileNotFoundError(
            "results内にinformation.txtを含む結果フォルダがありません。"
        )
    return max(candidates, key=lambda path: path.stat().st_mtime)


def get_section(text: str, heading: str) -> str:
    pattern = re.compile(
        rf"(?ms)^=+\s*\n{re.escape(heading)}\s*\n=+\s*\n(.*?)(?=^=+\s*\n|\Z)"
    )
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def first_content_line(section: str) -> str:
    for line in section.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("【"):
            return stripped
    return ""


def parse_time_to_seconds(value: str) -> float:
    parts = [int(part) for part in value.strip().split(":")]
    if len(parts) == 2:
        minutes, seconds = parts
        return minutes * 60 + seconds
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return hours * 3600 + minutes * 60 + seconds
    raise ValueError(f"未対応の時刻形式です: {value}")


def seconds_to_srt(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def seconds_to_tc(seconds: float, fps: int) -> str:
    frames_total = max(0, round(seconds * fps))
    hours, remainder = divmod(frames_total, fps * 3600)
    minutes, remainder = divmod(remainder, fps * 60)
    secs, frames = divmod(remainder, fps)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"


def load_settings(result_dir: Path) -> dict[str, Any]:
    path = result_dir / "settings.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def parse_chapters(section: str) -> list[dict[str, Any]]:
    chapters = []
    for line in section.splitlines():
        match = re.match(
            r"^\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*(?:\||　|-)\s*(.+?)\s*$",
            line,
        )
        if match:
            time_text, title = match.groups()
            chapters.append({
                "time": time_text,
                "seconds": parse_time_to_seconds(time_text),
                "title": title.strip(),
            })
    return chapters


def parse_subtitles(section: str) -> list[dict[str, Any]]:
    header = re.compile(
        r"^【(?P<time>\d{1,2}:\d{2}(?::\d{2})?)"
        r"(?:／推奨表示時間\s*(?P<duration>[0-9.]+)秒)?】\s*$"
    )
    subtitles = []
    current = None
    lines = []

    def flush() -> None:
        nonlocal current, lines
        if current is None:
            return
        cleaned = [
            line.strip() for line in lines
            if line.strip()
            and not line.strip().startswith("目的:")
            and not line.strip().startswith("表示文:")
        ]
        if cleaned:
            current["text"] = "\n".join(cleaned)
            subtitles.append(current)
        current = None
        lines = []

    for raw in section.splitlines():
        match = header.match(raw.strip())
        if match:
            flush()
            start = parse_time_to_seconds(match.group("time"))
            duration = float(match.group("duration") or 5.0)
            current = {
                "time": match.group("time"),
                "start": start,
                "end": start + duration,
                "duration": duration,
            }
        elif current is not None:
            lines.append(raw)

    flush()
    return subtitles


def write_srt(path: Path, subtitles: list[dict[str, Any]]) -> None:
    blocks = []
    for index, item in enumerate(subtitles, start=1):
        blocks.append(
            f"{index}\n"
            f"{seconds_to_srt(item['start'])} --> "
            f"{seconds_to_srt(item['end'])}\n"
            f"{item['text']}"
        )
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def find_ending() -> Path | None:
    for path in ENDING_CANDIDATES:
        if path.exists():
            return path
    return None


def main() -> None:
    result_dir = find_latest_result_directory()
    information = (result_dir / "information.txt").read_text(
        encoding="utf-8-sig"
    )
    settings = load_settings(result_dir)
    fps = int(settings.get("video_fps", 30))

    title = first_content_line(get_section(information, "推奨タイトル"))
    chapters = parse_chapters(get_section(information, "章立て"))
    subtitle_section = (
        get_section(information, "字幕案")
        or get_section(information, "要点字幕・テロップ案")
    )
    subtitles = parse_subtitles(subtitle_section)
    description = get_section(information, "YouTube概要欄")
    edit_notes = get_section(information, "編集上の補足")

    if not title:
        raise RuntimeError(
            "information.txtから推奨タイトルを読み取れませんでした。"
        )
    if not subtitles:
        raise RuntimeError(
            "information.txtから字幕案を読み取れませんでした。"
        )

    package_dir = result_dir / "resolve_assets"
    package_dir.mkdir(parents=True, exist_ok=True)

    (package_dir / "title.txt").write_text(title + "\n", encoding="utf-8")
    (package_dir / "chapters.txt").write_text(
        "\n".join(f"{c['time']} | {c['title']}" for c in chapters) + "\n",
        encoding="utf-8",
    )
    (package_dir / "youtube_description.txt").write_text(
        description + "\n",
        encoding="utf-8",
    )
    (package_dir / "edit_notes.txt").write_text(
        edit_notes + "\n",
        encoding="utf-8",
    )

    write_srt(package_dir / "lower_thirds.srt", subtitles)

    with (package_dir / "lower_thirds.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "start", "end", "start_tc", "end_tc",
                "duration_seconds", "line1", "line2", "text",
            ],
        )
        writer.writeheader()
        for item in subtitles:
            text_lines = item["text"].splitlines()
            writer.writerow({
                "start": seconds_to_srt(item["start"]).replace(",", "."),
                "end": seconds_to_srt(item["end"]).replace(",", "."),
                "start_tc": seconds_to_tc(item["start"], fps),
                "end_tc": seconds_to_tc(item["end"], fps),
                "duration_seconds": item["duration"],
                "line1": text_lines[0] if text_lines else "",
                "line2": text_lines[1] if len(text_lines) > 1 else "",
                "text": item["text"].replace("\n", " / "),
            })

    ending = find_ending()
    manifest = {
        "format_version": 1,
        "fps": fps,
        "timeline_start_timecode": settings.get(
            "timeline_start_timecode", "01:00:00:00"
        ),
        "title": {
            "text": title,
            "start_seconds": 0,
            "duration_seconds": 2,
            "template": "ノーマルピンク16",
            "track_hint": "V5",
        },
        "lower_thirds": {
            "track_hint": "V2",
            "font": "源暎ゴシックN",
            "font_style": "Bold",
            "font_size": 0.05,
            "text_color_rgb": [1.0, 0.305882, 0.525490],
            "inner_outline": {
                "color_rgb": [0.105882, 0.031372, 0.0],
                "thickness": 0.13,
            },
            "outer_outline": {
                "color_rgb": [1.0, 1.0, 1.0],
                "thickness": 0.22,
            },
            "transform_y": -361.0,
            "items": subtitles,
        },
        "chapters": chapters,
        "ending": {
            "path": str(ending) if ending else None,
            "chromakey_required": True,
            "placement": "本編末尾",
        },
    }
    (package_dir / "resolve_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    edl = result_dir / "my_clips.edl"
    if edl.exists():
        shutil.copy2(edl, package_dir / "my_clips.edl")

    readme = f"""DaVinci Resolve用素材

・my_clips.edl：本編タイムライン作成用
・lower_thirds.srt：Resolveへ直接読み込める字幕
・lower_thirds.csv：既存Text+へ文章と時刻を移すための一覧
・title.txt：冒頭2秒のタイトル
・chapters.txt：章表示とYouTube章立て
・youtube_description.txt：YouTube概要欄
・resolve_manifest.json：後日のResolve自動配置用データ

現在の完成動画と同じ見た目にする場合:
1. lower_thirds.csvを参照しV2へ既存Text+を複製します。
2. Fusion Title「ノーマルピンク16」をV5の冒頭2秒へ置きます。
3. 本編末尾へending.movを置き既存のクロマキー設定を適用します。

フレームレート: {fps} fps
字幕数: {len(subtitles)}
章数: {len(chapters)}
Ending: {str(ending) if ending else "見つかりません"}
"""
    (package_dir / "README_DaVinci.txt").write_text(
        readme, encoding="utf-8"
    )

    print("DaVinci Resolve用素材を生成しました。")
    print(f"保存先: {package_dir}")
    print(f"字幕数: {len(subtitles)}")
    print(f"章数: {len(chapters)}")


if __name__ == "__main__":
    main()
