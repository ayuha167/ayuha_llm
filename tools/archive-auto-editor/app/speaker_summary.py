import csv
from collections import defaultdict
from pathlib import Path


INPUT_PATH = Path("output/aligned_transcript.csv")


def main() -> None:
    if not INPUT_PATH.exists():
        raise FileNotFoundError(
            f"ファイルが見つかりません: {INPUT_PATH.resolve()}"
        )

    summary = defaultdict(
        lambda: {
            "segment_count": 0,
            "total_duration": 0.0,
            "examples": [],
        }
    )

    with INPUT_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        reader = csv.DictReader(csv_file)

        for row in reader:
            speaker = row["speaker"].strip()

            if speaker == "UNKNOWN":
                continue

            start = float(row["start"])
            end = float(row["end"])
            duration = end - start
            text = row["text"].strip()

            summary[speaker]["segment_count"] += 1
            summary[speaker]["total_duration"] += duration

            # 各話者につき、例文を最大5件保存する
            if text and len(summary[speaker]["examples"]) < 5:
                summary[speaker]["examples"].append(
                    {
                        "start": start,
                        "end": end,
                        "text": text,
                    }
                )

    if not summary:
        print("話者情報が見つかりませんでした。")
        return

    sorted_speakers = sorted(
        summary.items(),
        key=lambda item: item[1]["total_duration"],
        reverse=True,
    )

    print()
    print("話者ごとの集計")
    print("=" * 60)

    for speaker, data in sorted_speakers:
        minutes = data["total_duration"] / 60

        print()
        print(f"話者ID: {speaker}")
        print(f"発言区間数: {data['segment_count']}")
        print(
            f"合計発言時間: "
            f"{data['total_duration']:.1f}秒 "
            f"({minutes:.1f}分)"
        )

        print("発言例:")

        for example in data["examples"]:
            print(
                f"  [{example['start']:.1f}秒～"
                f"{example['end']:.1f}秒] "
                f"{example['text']}"
            )

        print("-" * 60)


if __name__ == "__main__":
    main()