import csv
from collections import defaultdict
from pathlib import Path
from typing import Optional


SPEAKERS_PATH = Path("output/speakers.csv")
TRANSCRIPT_PATH = Path("output/transcript.csv")
OUTPUT_PATH = Path("output/aligned_transcript.csv")

# Whisper区間に対する話者区間の重なり率が、
# この値未満なら確認対象にする
MIN_OVERLAP_RATIO = 0.20


def read_speaker_segments(path: Path) -> list[dict]:
    """speakers.csvを読み込む。"""

    if not path.exists():
        raise FileNotFoundError(
            f"話者CSVが見つかりません: {path.resolve()}"
        )

    segments = []

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        reader = csv.DictReader(csv_file)

        required_columns = {
            "start",
            "end",
            "speaker",
        }

        if not required_columns.issubset(
            reader.fieldnames or []
        ):
            raise ValueError(
                "speakers.csvに必要な列がありません。"
                "start、end、speaker列を確認してください。"
            )

        for row in reader:
            start = float(row["start"])
            end = float(row["end"])
            speaker = row["speaker"].strip()

            if end <= start:
                continue

            segments.append({
                "start": start,
                "end": end,
                "speaker": speaker,
            })

    return segments


def read_transcript_segments(path: Path) -> list[dict]:
    """transcript.csvを読み込む。"""

    if not path.exists():
        raise FileNotFoundError(
            f"文字起こしCSVが見つかりません: "
            f"{path.resolve()}"
        )

    segments = []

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
                "transcript.csvに必要な列がありません。"
                "start、end、text列を確認してください。"
            )

        for row in reader:
            start = float(row["start"])
            end = float(row["end"])
            text = row["text"].strip()

            if end <= start or not text:
                continue

            segments.append({
                "start": start,
                "end": end,
                "text": text,
            })

    return segments


def calculate_overlap(
    start_a: float,
    end_a: float,
    start_b: float,
    end_b: float,
) -> float:
    """2つの時間区間が重なっている秒数を返す。"""

    overlap_start = max(start_a, start_b)
    overlap_end = min(end_a, end_b)

    return max(0.0, overlap_end - overlap_start)


def find_best_speaker(
    transcript_start: float,
    transcript_end: float,
    speaker_segments: list[dict],
) -> tuple[str, float, float, bool]:
    """
    Whisper区間と最も長く重なる話者を返す。

    戻り値:
        speaker
        overlap_seconds
        overlap_ratio
        review_required
    """

    overlap_by_speaker: dict[str, float] = defaultdict(float)

    for speaker_segment in speaker_segments:
        # 話者区間が文字起こし区間より前に終わっている
        if speaker_segment["end"] <= transcript_start:
            continue

        # 時系列順なので、ここから先は重ならない
        if speaker_segment["start"] >= transcript_end:
            break

        overlap = calculate_overlap(
            transcript_start,
            transcript_end,
            speaker_segment["start"],
            speaker_segment["end"],
        )

        if overlap > 0:
            overlap_by_speaker[
                speaker_segment["speaker"]
            ] += overlap

    transcript_duration = transcript_end - transcript_start

    if not overlap_by_speaker:
        return "UNKNOWN", 0.0, 0.0, True

    best_speaker = max(
        overlap_by_speaker,
        key=overlap_by_speaker.get,
    )

    best_overlap = overlap_by_speaker[best_speaker]

    if transcript_duration > 0:
        overlap_ratio = best_overlap / transcript_duration
    else:
        overlap_ratio = 0.0

    review_required = overlap_ratio < MIN_OVERLAP_RATIO

    return (
        best_speaker,
        best_overlap,
        overlap_ratio,
        review_required,
    )


def align_segments(
    speaker_segments: list[dict],
    transcript_segments: list[dict],
) -> list[dict]:
    """
    Whisperの文字起こし区間へ話者を割り当てる。

    文字起こし区間全体をそのまま採用せず、
    最も長く重なった話者の実際の発話区間との
    共通部分だけをaligned_transcript.csvへ出力する。
    """

    speaker_segments.sort(key=lambda item: item["start"])
    transcript_segments.sort(key=lambda item: item["start"])

    aligned = []

    for transcript in transcript_segments:
        transcript_start = transcript["start"]
        transcript_end = transcript["end"]
        transcript_duration = transcript_end - transcript_start

        speaker, total_overlap, ratio, review = find_best_speaker(
            transcript_start,
            transcript_end,
            speaker_segments,
        )

        if speaker == "UNKNOWN":
            aligned.append({
                "start": round(transcript_start, 3),
                "end": round(transcript_end, 3),
                "duration": round(transcript_duration, 3),
                "speaker": speaker,
                "speaker_overlap": 0.0,
                "overlap_ratio": 0.0,
                "review": True,
                "text": transcript["text"],
            })
            continue

        matching_ranges = []

        for speaker_segment in speaker_segments:
            if speaker_segment["end"] <= transcript_start:
                continue

            if speaker_segment["start"] >= transcript_end:
                break

            if speaker_segment["speaker"] != speaker:
                continue

            overlap_start = max(
                transcript_start,
                speaker_segment["start"],
            )
            overlap_end = min(
                transcript_end,
                speaker_segment["end"],
            )

            if overlap_end <= overlap_start:
                continue

            matching_ranges.append({
                "start": overlap_start,
                "end": overlap_end,
            })

        merged_ranges = []

        for current_range in matching_ranges:
            if not merged_ranges:
                merged_ranges.append(dict(current_range))
                continue

            previous = merged_ranges[-1]

            if current_range["start"] <= previous["end"]:
                previous["end"] = max(
                    previous["end"],
                    current_range["end"],
                )
            else:
                merged_ranges.append(dict(current_range))

        for current_range in merged_ranges:
            duration = (
                current_range["end"] - current_range["start"]
            )

            aligned.append({
                "start": round(current_range["start"], 3),
                "end": round(current_range["end"], 3),
                "duration": round(duration, 3),
                "speaker": speaker,
                "speaker_overlap": round(duration, 3),
                "overlap_ratio": round(ratio, 3),
                "review": review,
                "text": transcript["text"],
            })

    aligned.sort(key=lambda item: item["start"])
    return aligned

def save_aligned_csv(
    aligned_segments: list[dict],
    output_path: Path,
) -> None:
    """結合結果をCSVへ保存する。"""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fieldnames = [
        "start",
        "end",
        "duration",
        "speaker",
        "speaker_overlap",
        "overlap_ratio",
        "review",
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
        writer.writerows(aligned_segments)


def main() -> None:
    print("話者情報を読み込んでいます。")
    speaker_segments = read_speaker_segments(
        SPEAKERS_PATH
    )

    print(
        f"話者区間数: {len(speaker_segments)}"
    )

    print("文字起こしを読み込んでいます。")
    transcript_segments = read_transcript_segments(
        TRANSCRIPT_PATH
    )

    print(
        f"文字起こし区間数: "
        f"{len(transcript_segments)}"
    )

    print("話者と文字起こしを結合しています。")

    aligned_segments = align_segments(
        speaker_segments,
        transcript_segments,
    )

    save_aligned_csv(
        aligned_segments,
        OUTPUT_PATH,
    )

    unknown_count = sum(
        1
        for segment in aligned_segments
        if segment["speaker"] == "UNKNOWN"
    )

    review_count = sum(
        1
        for segment in aligned_segments
        if segment["review"]
    )

    print()
    print("結合が完了しました。")
    print(
        f"保存先: {OUTPUT_PATH.resolve()}"
    )
    print(
        f"保存した区間数: {len(aligned_segments)}"
    )
    print(
        f"話者不明区間数: {unknown_count}"
    )
    print(
        f"確認推奨区間数: {review_count}"
    )

    print()
    print("先頭の結果:")

    for segment in aligned_segments[:10]:
        print(
            f"[{segment['start']:.2f}秒～"
            f"{segment['end']:.2f}秒] "
            f"{segment['speaker']} "
            f"(重なり率 "
            f"{segment['overlap_ratio']:.1%}) "
            f"{segment['text']}"
        )


if __name__ == "__main__":
    main()