import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


WORDS_PATH = Path("output/words.csv")
SPEAKERS_PATH = Path("output/speakers.csv")
CONFIG_PATH = Path("config/settings.json")
OUTPUT_PATH = Path("output/my_transcript.csv")


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(
            f"ファイルが見つかりません: {path.resolve()}"
        )

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        return list(csv.DictReader(csv_file))


def load_settings(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(
            f"設定ファイルが見つかりません: {path.resolve()}"
        )

    with path.open("r", encoding="utf-8") as file:
        settings = json.load(file)

    if not settings.get("my_speaker"):
        raise ValueError(
            "settings.jsonにmy_speakerが設定されていません。"
        )

    settings.setdefault(
        "minimum_word_speaker_overlap_ratio",
        0.35,
    )
    settings.setdefault(
        "word_group_gap_seconds",
        0.55,
    )
    settings.setdefault(
        "word_group_pre_padding_seconds",
        0.08,
    )
    settings.setdefault(
        "word_group_post_padding_seconds",
        0.12,
    )
    settings.setdefault(
        "word_context_rescue_gap_seconds",
        0.18,
    )
    settings.setdefault(
        "word_context_rescue_overlap_ratio",
        0.15,
    )
    settings.setdefault(
        "word_bridge_rescue_max_duration_seconds",
        2.50,
    )
    settings.setdefault(
        "word_bridge_rescue_gap_seconds",
        0.25,
    )

    return settings


def calculate_overlap(
    start_a: float,
    end_a: float,
    start_b: float,
    end_b: float,
) -> float:
    return max(
        0.0,
        min(end_a, end_b) - max(start_a, start_b),
    )


def assign_word_speaker(
    word_start: float,
    word_end: float,
    speaker_segments: list[dict],
) -> tuple[str, float]:
    overlap_by_speaker: dict[str, float] = defaultdict(float)

    for segment in speaker_segments:
        if segment["end"] <= word_start:
            continue

        if segment["start"] >= word_end:
            break

        overlap = calculate_overlap(
            word_start,
            word_end,
            segment["start"],
            segment["end"],
        )

        if overlap > 0:
            overlap_by_speaker[segment["speaker"]] += overlap

    if not overlap_by_speaker:
        return "UNKNOWN", 0.0

    speaker = max(
        overlap_by_speaker,
        key=overlap_by_speaker.get,
    )

    duration = max(0.001, word_end - word_start)
    overlap_ratio = overlap_by_speaker[speaker] / duration

    return speaker, overlap_ratio



def rescue_context_words(
    evaluated_words: list[dict],
    my_speaker: str,
    minimum_overlap_ratio: float,
    rescue_gap: float,
    rescue_overlap_ratio: float,
    bridge_max_duration: float,
    bridge_gap: float,
) -> list[dict]:
    """
    同じWhisperセグメント内で、採用語に隣接する短い語を救済する。
    """
    by_segment: dict[int, list[dict]] = {}

    for word in evaluated_words:
        by_segment.setdefault(word["segment_id"], []).append(word)

    selected: list[dict] = []

    for segment_words in by_segment.values():
        segment_words.sort(key=lambda item: item["word_index"])

        accepted = [
            word["speaker"] == my_speaker
            and word["speaker_overlap_ratio"] >= minimum_overlap_ratio
            for word in segment_words
        ]

        # 同一Whisperセグメント内で、採用語に前後から挟まれた
        # 1語だけの橋渡し区間を救済する。
        # 長い無音や別話者のまとまった発話は対象にしない。
        for index in range(1, len(segment_words) - 1):
            if accepted[index]:
                continue

            previous_word = segment_words[index - 1]
            current_word = segment_words[index]
            following_word = segment_words[index + 1]

            duration = current_word["end"] - current_word["start"]
            previous_gap = current_word["start"] - previous_word["end"]
            following_gap = following_word["start"] - current_word["end"]

            if (
                accepted[index - 1]
                and accepted[index + 1]
                and duration <= bridge_max_duration
                and previous_gap <= bridge_gap
                and following_gap <= bridge_gap
            ):
                accepted[index] = True

        changed = True
        while changed:
            changed = False

            for index, word in enumerate(segment_words):
                if accepted[index]:
                    continue

                if word["speaker"] not in {my_speaker, "UNKNOWN"}:
                    continue

                if (
                    word["speaker"] == my_speaker
                    and word["speaker_overlap_ratio"] < rescue_overlap_ratio
                ):
                    continue

                previous_ok = False
                following_ok = False

                if index > 0 and accepted[index - 1]:
                    previous_gap = (
                        word["start"] - segment_words[index - 1]["end"]
                    )
                    previous_ok = previous_gap <= rescue_gap

                if index + 1 < len(segment_words) and accepted[index + 1]:
                    following_gap = (
                        segment_words[index + 1]["start"] - word["end"]
                    )
                    following_ok = following_gap <= rescue_gap

                if previous_ok or following_ok:
                    accepted[index] = True
                    changed = True

        for word, is_accepted in zip(segment_words, accepted):
            if is_accepted:
                selected.append({
                    "start": word["start"],
                    "end": word["end"],
                    "word": word["word"],
                    "probability": word["probability"],
                })

    selected.sort(key=lambda item: item["start"])
    return selected


def group_words(
    words: list[dict],
    max_gap: float,
    pre_padding: float,
    post_padding: float,
) -> list[dict]:
    if not words:
        return []

    words.sort(key=lambda item: item["start"])

    groups: list[dict] = []

    for word in words:
        if not groups:
            groups.append({
                "start": word["start"],
                "end": word["end"],
                "words": [word["word"]],
                "probabilities": [word["probability"]],
            })
            continue

        current = groups[-1]
        gap = word["start"] - current["end"]

        if gap <= max_gap:
            current["end"] = max(
                current["end"],
                word["end"],
            )
            current["words"].append(word["word"])
            current["probabilities"].append(
                word["probability"]
            )
        else:
            groups.append({
                "start": word["start"],
                "end": word["end"],
                "words": [word["word"]],
                "probabilities": [word["probability"]],
            })

    output = []

    for group in groups:
        text = "".join(group["words"]).strip()

        if not text:
            continue

        average_probability = (
            sum(group["probabilities"])
            / len(group["probabilities"])
        )

        start = max(
            0.0,
            group["start"] - pre_padding,
        )
        end = group["end"] + post_padding

        output.append({
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(end - start, 3),
            "speaker": "",
            "speaker_overlap": round(end - start, 3),
            "overlap_ratio": round(
                average_probability,
                3,
            ),
            "review": average_probability < 0.50,
            "text": text,
        })

    return output


def save_csv(
    segments: list[dict],
    output_path: Path,
) -> None:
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
        writer.writerows(segments)


def main() -> None:
    settings = load_settings(CONFIG_PATH)

    my_speaker = str(settings["my_speaker"])
    minimum_overlap_ratio = float(
        settings[
            "minimum_word_speaker_overlap_ratio"
        ]
    )
    group_gap = float(
        settings["word_group_gap_seconds"]
    )
    pre_padding = float(
        settings[
            "word_group_pre_padding_seconds"
        ]
    )
    post_padding = float(
        settings[
            "word_group_post_padding_seconds"
        ]
    )
    rescue_gap = float(
        settings["word_context_rescue_gap_seconds"]
    )
    rescue_overlap_ratio = float(
        settings["word_context_rescue_overlap_ratio"]
    )
    bridge_max_duration = float(
        settings["word_bridge_rescue_max_duration_seconds"]
    )
    bridge_gap = float(
        settings["word_bridge_rescue_gap_seconds"]
    )

    raw_words = read_csv(WORDS_PATH)
    raw_speakers = read_csv(SPEAKERS_PATH)

    speaker_segments = [
        {
            "start": float(row["start"]),
            "end": float(row["end"]),
            "speaker": row["speaker"].strip(),
        }
        for row in raw_speakers
        if float(row["end"]) > float(row["start"])
    ]
    speaker_segments.sort(
        key=lambda item: item["start"]
    )

    evaluated_words = []

    for row in raw_words:
        word_start = float(row["start"])
        word_end = float(row["end"])

        if word_end <= word_start:
            continue

        speaker, overlap_ratio = assign_word_speaker(
            word_start,
            word_end,
            speaker_segments,
        )

        evaluated_words.append({
            "segment_id": int(row["segment_id"]),
            "word_index": int(row["word_index"]),
            "start": word_start,
            "end": word_end,
            "word": row["word"].strip(),
            "probability": float(
                row.get("probability", 1.0)
            ),
            "speaker": speaker,
            "speaker_overlap_ratio": overlap_ratio,
        })

    selected_words = rescue_context_words(
        evaluated_words,
        my_speaker=my_speaker,
        minimum_overlap_ratio=minimum_overlap_ratio,
        rescue_gap=rescue_gap,
        rescue_overlap_ratio=rescue_overlap_ratio,
        bridge_max_duration=bridge_max_duration,
        bridge_gap=bridge_gap,
    )

    groups = group_words(
        selected_words,
        max_gap=group_gap,
        pre_padding=pre_padding,
        post_padding=post_padding,
    )

    for group in groups:
        group["speaker"] = my_speaker

    save_csv(groups, OUTPUT_PATH)

    print("単語単位の話者抽出が完了しました。")
    print(f"抽出単語数: {len(selected_words)}")
    print(f"発話グループ数: {len(groups)}")
    print(f"保存先: {OUTPUT_PATH.resolve()}")


if __name__ == "__main__":
    main()