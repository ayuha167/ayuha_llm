import csv
import json
import math
from pathlib import Path
from typing import Any


INPUT_PATH = Path("output/my_transcript.csv")
CONFIG_PATH = Path("config/settings.json")

CLIPS_CSV_PATH = Path("output/my_clips.csv")
EDL_PATH = Path("output/my_clips.edl")


def load_settings(path: Path) -> dict[str, Any]:
    """settings.jsonを読み込む。"""

    if not path.exists():
        raise FileNotFoundError(
            f"設定ファイルが見つかりません: {path.resolve()}"
        )

    with path.open("r", encoding="utf-8") as file:
        settings = json.load(file)

    defaults = {
        "pre_padding_seconds": 0.5,
        "post_padding_seconds": 0.8,
        "merge_gap_seconds": 1.5,
        "minimum_clip_seconds": 1.0,
        "continuation_merge_gap_seconds": 0.8,
        "speech_onset_guard_seconds": 0.20,
        "word_onset_extra_guard_seconds": 0.35,
        "isolated_onset_extra_seconds": 0.35,
        "close_clip_pre_roll_seconds": 0.25,
        "close_gap_boundary_seconds": 1.60,
        "short_segment_neighbor_gap_seconds": 0.80,
        "video_fps": 30,
        "drop_frame": False,
        "timeline_start_timecode": "01:00:00:00",
        "source_reel": "ARCHIVE",
        "source_clip_name": "archive.mp4",
    }

    for key, value in defaults.items():
        settings.setdefault(key, value)

    fps = int(settings["video_fps"])

    if fps <= 0:
        raise ValueError(
            "video_fpsには1以上の整数を指定してください。"
        )

    if settings["drop_frame"]:
        raise ValueError(
            "Version 0.5ではdrop_frame=trueには"
            "まだ対応していません。"
        )

    return settings


def read_my_transcript(path: Path) -> list[dict[str, Any]]:
    """my_transcript.csvを読み込む。"""

    if not path.exists():
        raise FileNotFoundError(
            f"入力ファイルが見つかりません: {path.resolve()}"
        )

    segments: list[dict[str, Any]] = []

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        reader = csv.DictReader(csv_file)

        required_columns = {
            "start",
            "end",
            "text",
        }

        if not required_columns.issubset(
            reader.fieldnames or []
        ):
            raise ValueError(
                "my_transcript.csvに必要な列がありません。"
                "start、end、text列を確認してください。"
            )

        for row in reader:
            start = float(row["start"])
            end = float(row["end"])
            text = row["text"].strip()

            if end <= start:
                continue

            segments.append({
                "start": start,
                "end": end,
                "text": text,
            })

    segments.sort(key=lambda item: item["start"])

    return segments


def normalize_text_for_join(text: str) -> str:
    """文章接続判定用に空白や改行を除去する。"""

    return "".join(text.replace("\r", " ").replace("\n", " ").split())


def looks_like_continuation(text: str) -> bool:
    """
    前の区間が文の途中で終わっている可能性を保守的に判定する。

    Whisperでは句読点が付かないことがあるため、
    接続表現・助詞・言いさしで終わる場合だけ長めの結合を許可する。
    """

    normalized = normalize_text_for_join(text)

    if not normalized:
        return False

    continuation_endings = (
        "っていう", "という", "って", "けど", "けれど",
        "ので", "から", "なら", "ないと", "だが", "ですが",
        "て", "で", "が", "を", "に", "の", "は", "も", "と",
    )

    return normalized.endswith(continuation_endings)


def merge_nearby_segments(
    segments: list[dict[str, Any]],
    merge_gap: float,
    continuation_merge_gap: float,
) -> list[dict[str, Any]]:
    """
    元の発話区間同士を、前後余白を付ける前に結合する。

    通常はmerge_gap以下で結合し、前の文章が言いさしの場合だけ
    continuation_merge_gapまで許容する。
    """

    if not segments:
        return []

    merged: list[dict[str, Any]] = [{
        "start": segments[0]["start"],
        "end": segments[0]["end"],
        "texts": [segments[0]["text"]],
        "original_segment_count": 1,
    }]

    for segment in segments[1:]:
        current = merged[-1]
        gap = segment["start"] - current["end"]
        previous_text = current["texts"][-1] if current["texts"] else ""

        allowed_gap = merge_gap
        if looks_like_continuation(previous_text):
            allowed_gap = max(merge_gap, continuation_merge_gap)

        if gap <= allowed_gap:
            current["end"] = max(current["end"], segment["end"])
            if segment["text"]:
                current["texts"].append(segment["text"])
            current["original_segment_count"] += 1
        else:
            merged.append({
                "start": segment["start"],
                "end": segment["end"],
                "texts": [segment["text"]],
                "original_segment_count": 1,
            })

    return merged


def add_padding(
    segments: list[dict[str, Any]],
    pre_padding: float,
    post_padding: float,
    speech_onset_guard: float,
    word_onset_extra_guard: float,
    isolated_onset_extra: float,
    close_gap_boundary: float,
) -> list[dict[str, Any]]:
    """
    結合済みクリップの前後に余白を加える。

    前の発話から十分離れた独立クリップだけ、語頭保護を追加する。
    近接クリップでは追加分を使わず、直前の発話を再び拾うのを防ぐ。
    """

    padded: list[dict[str, Any]] = []

    for index, segment in enumerate(segments):
        previous_gap = float("inf")

        if index > 0:
            previous_gap = max(
                0.0,
                segment["start"] - segments[index - 1]["end"],
            )

        extra_for_isolated_onset = (
            isolated_onset_extra
            if previous_gap > close_gap_boundary
            else 0.0
        )

        padded.append({
            "start": max(
                0.0,
                segment["start"]
                - pre_padding
                - speech_onset_guard
                - word_onset_extra_guard
                - extra_for_isolated_onset,
            ),
            "end": segment["end"] + post_padding,
            "raw_start": segment["start"],
            "raw_end": segment["end"],
            "texts": list(segment["texts"]),
            "original_segment_count": segment["original_segment_count"],
        })

    return padded



def remove_source_overlaps(
    segments: list[dict[str, Any]],
    close_gap_boundary: float,
    close_clip_pre_roll: float,
) -> list[dict[str, Any]]:
    """
    隣接クリップのソース範囲を重複させない。

    近接クリップでは、次クリップを元発話開始の少し前から始める。
    従来の「余白の中央」で分ける方式より、次クリップが直前の発話を
    再び拾いにくくしつつ、語頭保護は確保する。
    """

    if not segments:
        return []

    adjusted = [{
        "start": segment["start"],
        "end": segment["end"],
        "raw_start": segment.get("raw_start", segment["start"]),
        "raw_end": segment.get("raw_end", segment["end"]),
        "texts": list(dict.fromkeys(segment["texts"])),
        "original_segment_count": segment["original_segment_count"],
    } for segment in segments]

    adjusted.sort(key=lambda item: item["start"])

    for index in range(len(adjusted) - 1):
        current = adjusted[index]
        following = adjusted[index + 1]

        raw_gap = following["raw_start"] - current["raw_end"]

        if raw_gap <= 0.0:
            # 念のため、元区間自体が重なる場合は中央で分ける。
            boundary = (
                current["raw_end"] + following["raw_start"]
            ) / 2.0
        elif raw_gap <= close_gap_boundary:
            # 次の元発話開始から必要最小限だけ前を残す。
            boundary = max(
                current["raw_end"],
                following["raw_start"] - close_clip_pre_roll,
            )
        elif current["end"] > following["start"]:
            # 独立クリップの長い語頭保護が重なった場合だけ中央で分ける。
            boundary = (
                current["end"] + following["start"]
            ) / 2.0
        else:
            continue

        boundary = max(boundary, current["start"] + 0.001)
        boundary = min(boundary, following["end"] - 0.001)

        current["end"] = boundary
        following["start"] = boundary

    return [
        segment
        for segment in adjusted
        if segment["end"] > segment["start"]
    ]



def remove_isolated_short_segments(
    segments: list[dict[str, Any]],
    minimum_duration: float,
    neighbor_gap: float,
) -> list[dict[str, Any]]:
    """
    短い区間でも、前後の発話と近い場合は語頭・語尾断片として残す。
    """
    if not segments:
        return []

    ordered = sorted(segments, key=lambda item: item["start"])
    kept: list[dict[str, Any]] = []

    for index, segment in enumerate(ordered):
        duration = segment["end"] - segment["start"]

        if duration >= minimum_duration:
            kept.append(segment)
            continue

        previous_gap = float("inf")
        following_gap = float("inf")

        if index > 0:
            previous_gap = max(
                0.0,
                segment["start"] - ordered[index - 1]["end"],
            )

        if index + 1 < len(ordered):
            following_gap = max(
                0.0,
                ordered[index + 1]["start"] - segment["end"],
            )

        if min(previous_gap, following_gap) <= neighbor_gap:
            kept.append(segment)

    return kept


def remove_short_segments(
    segments: list[dict[str, Any]],
    minimum_duration: float,
) -> list[dict[str, Any]]:
    """指定秒数より短い区間を除外する。"""

    return [
        segment
        for segment in segments
        if segment["end"] - segment["start"]
        >= minimum_duration
    ]


def seconds_to_frames(
    seconds: float,
    fps: int,
    rounding: str = "nearest",
) -> int:
    """秒数をフレーム数へ変換する。"""

    exact_frames = seconds * fps

    if rounding == "floor":
        return math.floor(exact_frames)

    if rounding == "ceil":
        return math.ceil(exact_frames)

    return round(exact_frames)


def frames_to_timecode(
    total_frames: int,
    fps: int,
) -> str:
    """
    フレーム数をノンドロップフレームの
    HH:MM:SS:FF形式へ変換する。
    """

    if total_frames < 0:
        raise ValueError(
            "フレーム数を負の値にはできません。"
        )

    frames_per_hour = fps * 60 * 60
    frames_per_minute = fps * 60

    hours = total_frames // frames_per_hour
    remaining = total_frames % frames_per_hour

    minutes = remaining // frames_per_minute
    remaining %= frames_per_minute

    seconds = remaining // fps
    frames = remaining % fps

    return (
        f"{hours:02d}:"
        f"{minutes:02d}:"
        f"{seconds:02d}:"
        f"{frames:02d}"
    )


def timecode_to_frames(
    timecode: str,
    fps: int,
) -> int:
    """HH:MM:SS:FFを総フレーム数へ変換する。"""

    normalized = timecode.replace(";", ":")
    parts = normalized.split(":")

    if len(parts) != 4:
        raise ValueError(
            "タイムコードはHH:MM:SS:FF形式で"
            "指定してください。"
        )

    hours, minutes, seconds, frames = map(
        int,
        parts,
    )

    if minutes >= 60 or seconds >= 60:
        raise ValueError(
            f"不正なタイムコードです: {timecode}"
        )

    if frames >= fps:
        raise ValueError(
            f"フレーム番号は{fps - 1}以下に"
            f"してください: {timecode}"
        )

    return (
        hours * 60 * 60 * fps
        + minutes * 60 * fps
        + seconds * fps
        + frames
    )


def create_clip_records(
    segments: list[dict[str, Any]],
    fps: int,
    timeline_start_timecode: str,
) -> list[dict[str, Any]]:
    """
    EDL作成用に、ソース位置と
    レコードタイムライン位置を計算する。
    """

    timeline_frame = timecode_to_frames(
        timeline_start_timecode,
        fps,
    )

    clips: list[dict[str, Any]] = []
    previous_source_out_frame: int | None = None

    for index, segment in enumerate(
        segments,
        start=1,
    ):
        # 開始位置は切り捨て、終了位置は切り上げて、
        # 発言が切れにくいようにする
        source_in_frame = seconds_to_frames(
            segment["start"],
            fps,
            rounding="floor",
        )

        source_out_frame = seconds_to_frames(
            segment["end"],
            fps,
            rounding="ceil",
        )

        if (
            previous_source_out_frame is not None
            and source_in_frame < previous_source_out_frame
        ):
            source_in_frame = previous_source_out_frame

        if source_out_frame <= source_in_frame:
            source_out_frame = source_in_frame + 1

        duration_frames = (
            source_out_frame - source_in_frame
        )

        record_in_frame = timeline_frame
        record_out_frame = (
            record_in_frame + duration_frames
        )

        text = " ".join(
            text
            for text in segment["texts"]
            if text
        )

        clips.append({
            "event": index,
            "source_start": (
                source_in_frame / fps
            ),
            "source_end": (
                source_out_frame / fps
            ),
            "duration": (
                duration_frames / fps
            ),
            "source_in_tc": frames_to_timecode(
                source_in_frame,
                fps,
            ),
            "source_out_tc": frames_to_timecode(
                source_out_frame,
                fps,
            ),
            "record_in_tc": frames_to_timecode(
                record_in_frame,
                fps,
            ),
            "record_out_tc": frames_to_timecode(
                record_out_frame,
                fps,
            ),
            "original_segment_count":
                segment["original_segment_count"],
            "text": text,
        })

        timeline_frame = record_out_frame
        previous_source_out_frame = source_out_frame

    return clips


def save_clips_csv(
    clips: list[dict[str, Any]],
    output_path: Path,
) -> None:
    """編集候補区間をCSVへ保存する。"""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fieldnames = [
        "event",
        "source_start",
        "source_end",
        "duration",
        "source_in_tc",
        "source_out_tc",
        "record_in_tc",
        "record_out_tc",
        "original_segment_count",
        "text",
    ]

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=fieldnames,
        )

        writer.writeheader()

        for clip in clips:
            writer.writerow({
                "event": clip["event"],
                "source_start": round(
                    clip["source_start"],
                    3,
                ),
                "source_end": round(
                    clip["source_end"],
                    3,
                ),
                "duration": round(
                    clip["duration"],
                    3,
                ),
                "source_in_tc":
                    clip["source_in_tc"],
                "source_out_tc":
                    clip["source_out_tc"],
                "record_in_tc":
                    clip["record_in_tc"],
                "record_out_tc":
                    clip["record_out_tc"],
                "original_segment_count":
                    clip["original_segment_count"],
                "text": clip["text"],
            })


def sanitize_reel_name(name: str) -> str:
    """
    CMX3600で扱いやすいように、
    リール名を最大8文字へ制限する。
    """

    cleaned = "".join(
        character
        for character in name.upper()
        if character.isalnum()
    )

    if not cleaned:
        cleaned = "ARCHIVE"

    return cleaned[:8]


def sanitize_edl_comment(text: str) -> str:
    """EDLコメントを1行へ整形する。"""

    return " ".join(
        text.replace("\r", " ")
        .replace("\n", " ")
        .split()
    )


def save_edl(
    clips: list[dict[str, Any]],
    output_path: Path,
    reel_name: str,
    clip_name: str,
    title: str = "MY SPEAKER CLIPS",
) -> None:
    """CMX3600形式のEDLを保存する。"""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    reel = sanitize_reel_name(reel_name)

    lines = [
        f"TITLE: {title}",
        "FCM: NON-DROP FRAME",
        "",
    ]

    for clip in clips:
        event_number = f"{clip['event']:03d}"

        edit_line = (
            f"{event_number}  "
            f"{reel:<8} "
            f"V     C        "
            f"{clip['source_in_tc']} "
            f"{clip['source_out_tc']} "
            f"{clip['record_in_tc']} "
            f"{clip['record_out_tc']}"
        )

        lines.append(edit_line)
        lines.append(
            f"* FROM CLIP NAME: {clip_name}"
        )

        comment = sanitize_edl_comment(
            clip["text"]
        )

        if comment:
            # 長すぎるコメントはEDLの可読性を考慮して制限
            lines.append(
                f"* COMMENT: {comment[:200]}"
            )

        lines.append("")

    with output_path.open(
        "w",
        encoding="utf-8",
        newline="\n",
    ) as edl_file:
        edl_file.write("\n".join(lines))


def main() -> None:
    print("設定を読み込んでいます。")
    settings = load_settings(CONFIG_PATH)

    pre_padding = float(
        settings["pre_padding_seconds"]
    )
    post_padding = float(
        settings["post_padding_seconds"]
    )
    merge_gap = float(
        settings["merge_gap_seconds"]
    )
    minimum_duration = float(
        settings["minimum_clip_seconds"]
    )
    continuation_merge_gap = float(
        settings["continuation_merge_gap_seconds"]
    )
    speech_onset_guard = float(
        settings["speech_onset_guard_seconds"]
    )
    close_gap_boundary = float(
        settings["close_gap_boundary_seconds"]
    )
    word_onset_extra_guard = float(
        settings["word_onset_extra_guard_seconds"]
    )
    isolated_onset_extra = float(
        settings["isolated_onset_extra_seconds"]
    )
    close_clip_pre_roll = float(
        settings["close_clip_pre_roll_seconds"]
    )
    short_neighbor_gap = float(
        settings["short_segment_neighbor_gap_seconds"]
    )

    fps = int(settings["video_fps"])
    timeline_start = settings[
        "timeline_start_timecode"
    ]

    source_reel = settings["source_reel"]
    source_clip_name = settings[
        "source_clip_name"
    ]

    print(f"フレームレート: {fps} fps")
    print(
        f"前余白: {pre_padding:.2f}秒"
    )
    print(
        f"後余白: {post_padding:.2f}秒"
    )
    print(
        f"通常の結合間隔: {merge_gap:.2f}秒"
    )
    print(
        f"文章途中の結合間隔: "
        f"{continuation_merge_gap:.2f}秒"
    )
    print(
        f"最短の元発話区間: {minimum_duration:.2f}秒"
    )

    print()
    print("自分の発言を読み込んでいます。")
    transcript_segments = read_my_transcript(
        INPUT_PATH
    )

    print(
        f"元の発言区間数: "
        f"{len(transcript_segments)}"
    )

    # 1. 前後余白を加える前の「元発話時間」で短い断片を除外する。
    #    余白込みで判定すると、短い「から」などが残ってしまう。
    filtered_raw_segments = remove_isolated_short_segments(
        transcript_segments,
        minimum_duration,
        short_neighbor_gap,
    )

    print(
        f"短い元発話を除外: "
        f"{len(transcript_segments) - len(filtered_raw_segments)}件"
    )

    # 2. 通常の短い間に加え、文章途中だけ少し長い間まで結合する。
    merged_segments = merge_nearby_segments(
        filtered_raw_segments,
        merge_gap,
        continuation_merge_gap,
    )

    # 3. 結合後に前後余白を付け、語頭・語尾を保護する。
    padded_segments = add_padding(
        merged_segments,
        pre_padding,
        post_padding,
        speech_onset_guard,
        word_onset_extra_guard,
        isolated_onset_extra,
        close_gap_boundary,
    )

    # 4. 前後余白で隣接クリップが重なった場合は境界を分け、
    #    同じ映像・音声がタイムラインへ二度入るのを防ぐ。
    filtered_segments = remove_source_overlaps(
        padded_segments,
        close_gap_boundary,
        close_clip_pre_roll,
    )

    clips = create_clip_records(
        filtered_segments,
        fps,
        timeline_start,
    )

    # CMX3600はイベント数が多すぎる場合に
    # 互換性上の問題が出やすいため警告する
    if len(clips) > 999:
        print()
        print(
            "警告: クリップ数が999件を超えています。"
        )
        print(
            "merge_gap_secondsを大きくするか、"
            "動画を分割してください。"
        )

    save_clips_csv(
        clips,
        CLIPS_CSV_PATH,
    )

    save_edl(
        clips,
        EDL_PATH,
        source_reel,
        source_clip_name,
    )

    total_duration = sum(
        clip["duration"]
        for clip in clips
    )

    print()
    print("Version 0.5の処理が完了しました。")
    print(
        f"結合後のクリップ数: {len(clips)}"
    )
    print(
        f"完成尺: {total_duration:.1f}秒 "
        f"({total_duration / 60:.1f}分)"
    )
    print(
        f"クリップCSV: "
        f"{CLIPS_CSV_PATH.resolve()}"
    )
    print(
        f"EDL: {EDL_PATH.resolve()}"
    )

    print()
    print("先頭のクリップ:")

    for clip in clips[:10]:
        print(
            f"{clip['event']:03d} "
            f"[{clip['source_in_tc']} ～ "
            f"{clip['source_out_tc']}] "
            f"{clip['duration']:.2f}秒 "
            f"{clip['text'][:60]}"
        )


if __name__ == "__main__":
    main()