from __future__ import annotations

import csv
import json
import re
import shutil
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"
LOWER_THIRD_TEMPLATE = "Ayuha_Lower3rd_v3"
LOWER_THIRD_DRB_NAME = "Ayuha_Lower3rd_Template.drb"
LOWER_THIRD_BIN_NAME = "Ayuha_Lower3rd_Template"
LOWER_THIRD_CLIP_NAME = "Ayuha_Lower3rd_Clip"

ENDING_CANDIDATES = [
    PROJECT_ROOT / "ending.mov",
    PROJECT_ROOT / "Ending.mov",
    PROJECT_ROOT / "assets" / "ending.mov",
    PROJECT_ROOT / "assets" / "Ending.mov",
]


def find_latest_result_directory() -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    candidates = [
        path
        for path in RESULTS_DIR.iterdir()
        if path.is_dir() and (path / "information.txt").exists()
    ]

    if not candidates:
        raise FileNotFoundError(
            "results内にinformation.txtを含む結果フォルダがありません。"
        )

    return max(candidates, key=lambda path: path.stat().st_mtime)


def get_section(text: str, heading: str) -> str:
    pattern = re.compile(
        rf"(?ms)^=+\s*\n{re.escape(heading)}\s*\n=+\s*\n"
        rf"(.*?)(?=^=+\s*\n|\Z)"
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
    chapters: list[dict[str, Any]] = []
    for line in section.splitlines():
        match = re.match(
            r"^\s*(\d{1,2}:\d{2}(?::\d{2})?)"
            r"\s*(?:\||　|-)\s*(.+?)\s*$",
            line,
        )
        if not match:
            continue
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
    subtitles: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    lines: list[str] = []

    def flush() -> None:
        nonlocal current, lines
        if current is None:
            return
        cleaned = [
            line.strip()
            for line in lines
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
    blocks: list[str] = []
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


def build_resolve_script(manifest_path: Path) -> str:
    script = '# -*- coding: utf-8 -*-\nfrom __future__ import annotations\n\nimport json\nimport traceback\nfrom pathlib import Path\n\n\nSCRIPT_DIR = Path(__file__).resolve().parent\nMANIFEST_PATH = SCRIPT_DIR / "resolve_manifest.json"\nDRB_PATH = SCRIPT_DIR / "__DRB_NAME__"\nBIN_NAME = "__BIN_NAME__"\nCLIP_NAME = "__CLIP_NAME__"\nTARGET_TRACK_INDEX = 2\nTARGET_TRACK_NAME = "Ayuha Lower Third"\n\n\ndef get_resolve():\n    try:\n        return resolve\n    except NameError:\n        pass\n\n    import DaVinciResolveScript as dvr_script\n    return dvr_script.scriptapp("Resolve")\n\n\ndef find_folder_recursive(folder, name: str):\n    if folder.GetName() == name:\n        return folder\n    for subfolder in folder.GetSubFolderList() or []:\n        found = find_folder_recursive(subfolder, name)\n        if found is not None:\n            return found\n    return None\n\n\ndef find_clip(folder, name: str):\n    for clip in folder.GetClipList() or []:\n        if clip.GetName() == name:\n            return clip\n    return None\n\n\ndef import_template_clip(media_pool):\n    root = media_pool.GetRootFolder()\n    folder = find_folder_recursive(root, BIN_NAME)\n\n    if folder is not None:\n        clip = find_clip(folder, CLIP_NAME)\n        if clip is not None:\n            return clip\n\n    if not DRB_PATH.exists():\n        raise FileNotFoundError(\n            f"テンプレートDRBが見つかりません:\\n{DRB_PATH}"\n        )\n\n    current_folder = media_pool.GetCurrentFolder()\n    try:\n        media_pool.SetCurrentFolder(root)\n        imported = media_pool.ImportFolderFromFile(\n            str(DRB_PATH),\n            "",\n        )\n    finally:\n        if current_folder is not None:\n            media_pool.SetCurrentFolder(current_folder)\n\n    if not imported:\n        raise RuntimeError(\n            "テンプレートDRBをメディアプールへ読み込めませんでした。"\n        )\n\n    folder = find_folder_recursive(root, BIN_NAME)\n    if folder is None:\n        raise RuntimeError(\n            f"読み込んだビン「{BIN_NAME}」が見つかりません。"\n        )\n\n    clip = find_clip(folder, CLIP_NAME)\n    if clip is None:\n        raise RuntimeError(\n            f"ビン内に「{CLIP_NAME}」が見つかりません。"\n        )\n\n    return clip\n\n\ndef set_title_text(timeline_item, text: str) -> bool:\n    try:\n        comp = timeline_item.GetFusionCompByIndex(1)\n    except Exception:\n        comp = None\n\n    if comp is None:\n        return False\n\n    tools = comp.GetToolList(False) or {}\n    text_tool = None\n\n    for tool in tools.values():\n        attrs = tool.GetAttrs() or {}\n        if attrs.get("TOOLS_RegID", "") in {"TextPlus", "Text3D"}:\n            text_tool = tool\n            break\n\n    if text_tool is None:\n        try:\n            text_tool = comp.FindToolByID("TextPlus")\n        except Exception:\n            text_tool = None\n\n    if text_tool is None:\n        return False\n\n    try:\n        text_tool.SetInput("StyledText", text)\n    except Exception:\n        try:\n            text_tool.StyledText = text\n        except Exception:\n            return False\n\n    return True\n\n\ndef main() -> None:\n    if not MANIFEST_PATH.exists():\n        raise FileNotFoundError(\n            f"resolve_manifest.jsonが見つかりません:\\n{MANIFEST_PATH}"\n        )\n\n    manifest = json.loads(\n        MANIFEST_PATH.read_text(encoding="utf-8")\n    )\n\n    resolve_app = get_resolve()\n    project = (\n        resolve_app.GetProjectManager()\n        .GetCurrentProject()\n    )\n    if project is None:\n        raise RuntimeError(\n            "DaVinci Resolveでプロジェクトを開いてください。"\n        )\n\n    timeline = project.GetCurrentTimeline()\n    if timeline is None:\n        raise RuntimeError(\n            "配置先のタイムラインを開いてください。"\n        )\n\n    media_pool = project.GetMediaPool()\n    fps = int(round(float(\n        timeline.GetSetting("timelineFrameRate")\n        or manifest.get("fps", 30)\n    )))\n    timeline_start_frame = int(\n        timeline.GetStartFrame() or 0\n    )\n    lower_thirds = (\n        manifest.get("lower_thirds", {})\n        .get("items", [])\n    )\n\n    if not lower_thirds:\n        raise RuntimeError(\n            "配置するlower thirdがありません。"\n        )\n\n    while (\n        timeline.GetTrackCount("video")\n        < TARGET_TRACK_INDEX\n    ):\n        if not timeline.AddTrack("video"):\n            raise RuntimeError(\n                "lower third用のV2を作成できませんでした。"\n            )\n\n    timeline.SetTrackName(\n        "video",\n        TARGET_TRACK_INDEX,\n        TARGET_TRACK_NAME,\n    )\n\n    template_clip = import_template_clip(media_pool)\n    clip_properties = template_clip.GetClipProperty() or {}\n\n    try:\n        source_start = int(\n            float(clip_properties.get("Start", 0) or 0)\n        )\n    except (TypeError, ValueError):\n        source_start = 0\n\n    inserted = 0\n    text_changed = 0\n    failed = []\n\n    print("=" * 60)\n    print("Ayuha lower third 自動配置")\n    print(f"配置先: V{TARGET_TRACK_INDEX}")\n    print(f"字幕数: {len(lower_thirds)}")\n    print("=" * 60)\n\n    for index, item in enumerate(lower_thirds, start=1):\n        start_offset_frames = round(\n            float(item["start"]) * fps\n        )\n        duration_frames = max(\n            1,\n            round(\n                float(item.get("duration", 5.0))\n                * fps\n            ),\n        )\n        record_frame = (\n            timeline_start_frame\n            + start_offset_frames\n        )\n\n        clip_info = {\n            "mediaPoolItem": template_clip,\n            "startFrame": source_start,\n            "endFrame": (\n                source_start\n                + duration_frames\n                - 1\n            ),\n            "mediaType": 1,\n            "trackIndex": TARGET_TRACK_INDEX,\n            "recordFrame": record_frame,\n        }\n\n        try:\n            result = media_pool.AppendToTimeline(\n                [clip_info]\n            )\n        except Exception as error:\n            failed.append(\n                f"{index}: AppendToTimelineエラー: {error}"\n            )\n            continue\n\n        if not result:\n            failed.append(\n                f"{index}: V2へ配置できませんでした"\n            )\n            continue\n\n        timeline_item = result[0]\n        inserted += 1\n\n        if set_title_text(\n            timeline_item,\n            str(item["text"]),\n        ):\n            text_changed += 1\n        else:\n            failed.append(\n                f"{index}: 配置済みですが文章を書き換えられませんでした"\n            )\n\n    print("")\n    print(\n        f"V2へ配置完了: {inserted} / {len(lower_thirds)}"\n    )\n    print(\n        f"文章変更完了: {text_changed} / {inserted}"\n    )\n\n    if failed:\n        print("")\n        print("確認が必要な項目:")\n        for message in failed:\n            print("  " + message)\n\n    if inserted and text_changed == 0:\n        print("")\n        print(\n            "DRB素材がCompound Clipのため、"\n            "内部Text+へ到達できていない可能性があります。"\n        )\n        print(\n            "位置と表示尺はV2へ入ります。"\n            "文章がテンプレートのままならDRBを作り直します。"\n        )\n\n\ntry:\n    main()\nexcept Exception:\n    print(traceback.format_exc())\n    raise\n'
    return (
        script
        .replace("__DRB_NAME__", LOWER_THIRD_DRB_NAME)
        .replace("__BIN_NAME__", LOWER_THIRD_BIN_NAME)
        .replace("__CLIP_NAME__", LOWER_THIRD_CLIP_NAME)
    )

def build_installer_batch(
    generated_script_path: Path,
) -> str:
    return rf"""@echo off
setlocal

set "SOURCE_DIR=%~dp0"
set "DEST=%APPDATA%\Blackmagic Design\DaVinci Resolve\Support\Fusion\Scripts\Utility"

if not exist "%SOURCE_DIR%Ayuha_Apply_LowerThird.py" (
    echo [ERROR] Ayuha_Apply_LowerThird.py was not found.
    pause
    exit /b 1
)

if not exist "%SOURCE_DIR%resolve_manifest.json" (
    echo [ERROR] resolve_manifest.json was not found.
    pause
    exit /b 1
)

if not exist "%SOURCE_DIR%{LOWER_THIRD_DRB_NAME}" (
    echo [ERROR] {LOWER_THIRD_DRB_NAME} was not found.
    pause
    exit /b 1
)

if not exist "%DEST%" (
    mkdir "%DEST%"
)

copy /Y "%SOURCE_DIR%Ayuha_Apply_LowerThird.py" "%DEST%\Ayuha_Apply_LowerThird.py" >nul
copy /Y "%SOURCE_DIR%resolve_manifest.json" "%DEST%\resolve_manifest.json" >nul
copy /Y "%SOURCE_DIR%{LOWER_THIRD_DRB_NAME}" "%DEST%\{LOWER_THIRD_DRB_NAME}" >nul

if errorlevel 1 (
    echo [ERROR] Failed to install Resolve files.
    pause
    exit /b 1
)

echo.
echo Resolve files installed:
echo %DEST%
echo.
echo Restart DaVinci Resolve, then open:
echo Workspace ^> Scripts ^> Ayuha_Apply_LowerThird
echo.
pause
"""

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
        "\n".join(f"{chapter['time']} | {chapter['title']}" for chapter in chapters)
        + "\n",
        encoding="utf-8",
    )
    (package_dir / "youtube_description.txt").write_text(
        description + "\n", encoding="utf-8"
    )
    (package_dir / "edit_notes.txt").write_text(
        edit_notes + "\n", encoding="utf-8"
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

    drb_candidates = [
        PROJECT_ROOT / "assets" / LOWER_THIRD_DRB_NAME,
        PROJECT_ROOT / "assets" / "Ayuha_Lower3rd_Template(1).drb",
        PROJECT_ROOT / LOWER_THIRD_DRB_NAME,
    ]
    drb_source = next(
        (path for path in drb_candidates if path.exists()),
        None,
    )

    if drb_source is None:
        raise FileNotFoundError(
            "assets内にAyuha_Lower3rd_Template.drbが"
            "見つかりません。"
        )

    shutil.copy2(
        drb_source,
        package_dir / LOWER_THIRD_DRB_NAME,
    )

    ending = find_ending()
    manifest = {
        "format_version": 2,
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
            "template": LOWER_THIRD_TEMPLATE,
            "drb": LOWER_THIRD_DRB_NAME,
            "bin_name": LOWER_THIRD_BIN_NAME,
            "clip_name": LOWER_THIRD_CLIP_NAME,
            "track_index": 2,
            "track_hint": "V2",
            "items": subtitles,
        },
        "chapters": chapters,
        "ending": {
            "path": str(ending) if ending else None,
            "chromakey_required": True,
            "placement": "本編末尾",
        },
    }

    manifest_path = package_dir / "resolve_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    resolve_script_path = package_dir / "Ayuha_Apply_LowerThird.py"
    resolve_script_path.write_text(
        build_resolve_script(manifest_path), encoding="utf-8"
    )

    installer_path = package_dir / "install_resolve_script.bat"
    installer_path.write_text(
        build_installer_batch(resolve_script_path), encoding="utf-8"
    )

    edl = result_dir / "my_clips.edl"
    if edl.exists():
        shutil.copy2(edl, package_dir / "my_clips.edl")

    readme = f'''DaVinci Resolve用素材

■初回または動画ごとの準備
1. install_resolve_script.batを実行します。
2. DaVinci Resolveを再起動します。
3. EDLを読み込んだタイムラインを開きます。
4. lower thirdを置きたいビデオトラックを選択します。
5. ワークスペース → スクリプト →
   Ayuha_Apply_LowerThird を実行します。

■自動配置されるもの
・テンプレート: {LOWER_THIRD_TEMPLATE}
・字幕数: {len(subtitles)}
・位置: information.txtに記載された時刻
・文章: information.txtの字幕案
・表示時間: 推奨表示時間を自動設定します。
  Resolve側のAPIで長さ変更できない場合は
  テンプレートの既定尺のままになります。

■注意
・{LOWER_THIRD_TEMPLATE}.settingが
  Fusion Titlesフォルダに必要です。
・同じスクリプトを二度実行すると重複配置されます。
・SRT自体がFusion Titleになるわけではありません。
  SRTと同じ時刻・文章を使って
  {LOWER_THIRD_TEMPLATE}を配置します。

フレームレート: {fps} fps
Ending: {str(ending) if ending else "見つかりません"}
'''
    (package_dir / "README_DaVinci.txt").write_text(
        readme, encoding="utf-8"
    )

    print("DaVinci Resolve用素材を生成しました。")
    print(f"保存先: {package_dir}")
    print(f"Fusion Title: {LOWER_THIRD_TEMPLATE}")
    print(f"字幕数: {len(subtitles)}")
    print(f"章数: {len(chapters)}")
    print(
        "install_resolve_script.batを実行してから"
        "DaVinci Resolveを再起動してください。"
    )


if __name__ == "__main__":
    main()
