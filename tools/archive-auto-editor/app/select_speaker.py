import csv
import json
import re
import unicodedata
from pathlib import Path

INPUT_PATH = Path("output/aligned_transcript.csv")
CONFIG_PATH = Path("config/settings.json")
OUTPUT_PATH = Path("output/my_transcript.csv")

DEFAULT_FILLER_WORDS = [
    "えー", "ええ", "えーと", "えっと", "あの", "あのー", "あのですね",
    "うーん", "うーむ", "その", "そのー", "まあ", "まー", "はい",
]


def load_settings(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"設定ファイルが見つかりません: {path.resolve()}")
    with path.open("r", encoding="utf-8") as config_file:
        settings = json.load(config_file)
    if not settings.get("my_speaker"):
        raise ValueError("settings.jsonにmy_speakerが設定されていません。")
    settings.setdefault("include_review_segments", True)
    settings.setdefault("remove_filler_only_segments", True)
    settings.setdefault("filler_words", DEFAULT_FILLER_WORDS)
    settings.setdefault("filler_max_duration_seconds", 3.0)
    return settings


def read_aligned_transcript(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"入力ファイルが見つかりません: {path.resolve()}")
    segments = []
    with path.open("r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"start", "end", "duration", "speaker", "review", "text"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("aligned_transcript.csvに必要な列がありません。")
        segments.extend(reader)
    return segments


def string_to_bool(value: str) -> bool:
    return value.strip().lower() in {"true", "1", "yes"}


def normalize_for_filler_check(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower().strip()
    text = re.sub(r"[\s\u3000、。,.!！?？…・~〜ーｰ]+", "", text)
    return text


def is_filler_only(text: str, duration: float, filler_words: list[str], max_duration: float) -> bool:
    if duration > max_duration:
        return False
    normalized = normalize_for_filler_check(text)
    if not normalized:
        return True
    normalized_fillers = {normalize_for_filler_check(word) for word in filler_words}
    return normalized in normalized_fillers


def select_my_segments(segments: list[dict], settings: dict) -> tuple[list[dict], int]:
    selected = []
    removed_fillers = 0
    my_speaker = str(settings["my_speaker"])
    include_review = bool(settings["include_review_segments"])
    remove_fillers = bool(settings["remove_filler_only_segments"])
    filler_words = [str(x) for x in settings["filler_words"]]
    filler_max_duration = float(settings["filler_max_duration_seconds"])

    for segment in segments:
        speaker = segment["speaker"].strip()
        review = string_to_bool(segment["review"])
        if speaker != my_speaker:
            continue
        if review and not include_review:
            continue
        duration = float(segment["duration"])
        text = segment["text"].strip()
        if remove_fillers and is_filler_only(text, duration, filler_words, filler_max_duration):
            removed_fillers += 1
            continue
        selected.append({
            "start": float(segment["start"]),
            "end": float(segment["end"]),
            "duration": duration,
            "speaker": speaker,
            "speaker_overlap": float(segment.get("speaker_overlap", 0)),
            "overlap_ratio": float(segment.get("overlap_ratio", 0)),
            "review": review,
            "text": text,
        })
    selected.sort(key=lambda item: item["start"])
    return selected, removed_fillers


def save_csv(segments: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["start", "end", "duration", "speaker", "speaker_overlap", "overlap_ratio", "review", "text"]
    with output_path.open("w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for segment in segments:
            row = dict(segment)
            for key in ("start", "end", "duration", "speaker_overlap", "overlap_ratio"):
                row[key] = round(float(row[key]), 3)
            writer.writerow(row)


def main() -> None:
    print("設定を読み込んでいます。")
    settings = load_settings(CONFIG_PATH)
    print(f"自分の話者ID: {settings['my_speaker']}")
    print(f"フィラーだけの短い発話を除外: {settings['remove_filler_only_segments']}")
    all_segments = read_aligned_transcript(INPUT_PATH)
    print(f"全区間数: {len(all_segments)}")
    my_segments, removed_fillers = select_my_segments(all_segments, settings)
    save_csv(my_segments, OUTPUT_PATH)
    total_duration = sum(segment["duration"] for segment in my_segments)
    review_count = sum(1 for segment in my_segments if segment["review"])
    print("\n自分の発言の抽出が完了しました。")
    print(f"保存先: {OUTPUT_PATH.resolve()}")
    print(f"抽出した区間数: {len(my_segments)}")
    print(f"フィラーとして除外: {removed_fillers}件")
    print(f"合計発言時間: {total_duration:.1f}秒 ({total_duration / 60:.1f}分)")
    print(f"確認推奨区間数: {review_count}")


if __name__ == "__main__":
    main()
