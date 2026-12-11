import csv
from pathlib import Path

import torch
from faster_whisper import WhisperModel


AUDIO_PATH = Path("cache/analysis.wav")
OUTPUT_PATH = Path("output/transcript.csv")
WORDS_OUTPUT_PATH = Path("output/words.csv")

# 初回確認では medium を推奨します。
# 高精度を試す場合は "large-v3" に変更できます。
MODEL_NAME = "medium"


def save_transcript_and_words(
    segments,
    transcript_output_path: Path,
    words_output_path: Path,
) -> tuple[int, int]:
    """文章単位CSVと単語単位CSVを同時に保存する。"""

    transcript_output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    words_output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    segment_count = 0
    word_count = 0

    with (
        transcript_output_path.open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as transcript_file,
        words_output_path.open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as words_file,
    ):
        transcript_writer = csv.writer(transcript_file)
        words_writer = csv.writer(words_file)

        transcript_writer.writerow([
            "segment_id",
            "start",
            "end",
            "duration",
            "text",
        ])

        words_writer.writerow([
            "segment_id",
            "word_index",
            "start",
            "end",
            "duration",
            "probability",
            "word",
        ])

        for segment_id, segment in enumerate(segments, start=1):
            segment_start = round(segment.start, 3)
            segment_end = round(segment.end, 3)
            segment_text = segment.text.strip()

            if not segment_text:
                continue

            transcript_writer.writerow([
                segment_id,
                segment_start,
                segment_end,
                round(segment_end - segment_start, 3),
                segment_text,
            ])

            print(
                f"[{segment_start:.2f}秒 ～ {segment_end:.2f}秒] "
                f"{segment_text}"
            )

            segment_count += 1

            for word_index, word in enumerate(
                segment.words or [],
                start=1,
            ):
                word_text = word.word.strip()

                if not word_text:
                    continue

                word_start = round(word.start, 3)
                word_end = round(word.end, 3)

                words_writer.writerow([
                    segment_id,
                    word_index,
                    word_start,
                    word_end,
                    round(word_end - word_start, 3),
                    round(float(word.probability), 4),
                    word_text,
                ])

                word_count += 1

    return segment_count, word_count


def main() -> None:
    if not AUDIO_PATH.exists():
        raise FileNotFoundError(
            f"音声ファイルが見つかりません: "
            f"{AUDIO_PATH.resolve()}"
        )

    cuda_available = torch.cuda.is_available()

    print(f"PyTorch: {torch.__version__}")
    print(f"PyTorch CUDA runtime: {torch.version.cuda}")
    print(f"CUDA available: {cuda_available}")

    if cuda_available:
        device = "cuda"
        compute_type = "float16"
    else:
        device = "cpu"
        compute_type = "int8"

    print(f"使用モデル: {MODEL_NAME}")
    print(f"使用デバイス: {device}")
    print(f"計算形式: {compute_type}")

    if cuda_available:
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    print("Whisperモデルを読み込んでいます。")

    model = WhisperModel(
        MODEL_NAME,
        device=device,
        compute_type=compute_type,
    )

    print(f"文字起こしを開始します: {AUDIO_PATH}")

    segments, info = model.transcribe(
        str(AUDIO_PATH),
        language="ja",
        beam_size=5,
        vad_filter=True,
        condition_on_previous_text=False,
        word_timestamps=True,
    )

    print(f"検出言語: {info.language}")
    print(
        f"言語判定確率: "
        f"{info.language_probability:.3f}"
    )

    # segmentsは遅延実行されるため、ここで実際の解析が進む。
    segment_count, word_count = save_transcript_and_words(
        segments,
        OUTPUT_PATH,
        WORDS_OUTPUT_PATH,
    )

    print()
    print("文字起こしが完了しました。")
    print(f"文章CSV: {OUTPUT_PATH.resolve()}")
    print(f"単語CSV: {WORDS_OUTPUT_PATH.resolve()}")
    print(f"保存した文字起こし区間数: {segment_count}")
    print(f"保存した単語数: {word_count}")


if __name__ == "__main__":
    main()