import csv
import os
from pathlib import Path

import soundfile as sf
import torch
from pyannote.audio import Pipeline


AUDIO_PATH = Path("cache/analysis.wav")
OUTPUT_PATH = Path("output/speakers.csv")


def load_audio(path: Path) -> dict:
    """WAVを読み込み、pyannote用の波形辞書へ変換する。"""

    if not path.exists():
        raise FileNotFoundError(
            f"音声ファイルが見つかりません: {path.resolve()}"
        )

    audio, sample_rate = sf.read(
        path,
        dtype="float32",
        always_2d=True,
    )

    waveform = torch.from_numpy(audio.T).contiguous()

    return {
        "waveform": waveform,
        "sample_rate": sample_rate,
    }


def save_csv(diarization, output_path: Path) -> int:
    """話者分離結果をCSVに保存する。"""

    # outputフォルダがなければ自動で作る
    output_path.parent.mkdir(parents=True, exist_ok=True)

    segment_count = 0

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as csv_file:
        writer = csv.writer(csv_file)

        # 1行目の見出し
        writer.writerow([
            "start",
            "end",
            "duration",
            "speaker",
        ])

        for turn, _, speaker in diarization.itertracks(
            yield_label=True
        ):
            start = round(turn.start, 3)
            end = round(turn.end, 3)
            duration = round(end - start, 3)

            writer.writerow([
                start,
                end,
                duration,
                speaker,
            ])

            segment_count += 1

    return segment_count


def main() -> None:
    token = os.environ.get("HF_TOKEN")

    if not token:
        raise RuntimeError(
            "環境変数 HF_TOKEN が設定されていません。"
        )

    cuda_available = torch.cuda.is_available()
    device = torch.device("cuda" if cuda_available else "cpu")

    print(f"PyTorch: {torch.__version__}")
    print(f"PyTorch CUDA runtime: {torch.version.cuda}")
    print(f"CUDA available: {cuda_available}")

    print("pyannoteモデルを読み込んでいます。")

    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-community-1",
        token=token,
    )

    pipeline.to(device)

    print(f"使用デバイス: {device}")

    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    print(f"音声を読み込んでいます: {AUDIO_PATH}")

    audio = load_audio(AUDIO_PATH)

    print(f"サンプルレート: {audio['sample_rate']} Hz")
    print(f"波形サイズ: {tuple(audio['waveform'].shape)}")

    print("話者分離を開始します。")

    output = pipeline(audio)

    print("解析が完了しました。")

    diarization = getattr(
        output,
        "speaker_diarization",
        output,
    )

    # 画面にも結果を表示
    for turn, _, speaker in diarization.itertracks(
        yield_label=True
    ):
        print(
            f"{turn.start:.2f}秒 ～ "
            f"{turn.end:.2f}秒: {speaker}"
        )

    segment_count = save_csv(
        diarization,
        OUTPUT_PATH,
    )

    print()
    print(f"CSVを保存しました: {OUTPUT_PATH.resolve()}")
    print(f"保存した発話区間数: {segment_count}")


if __name__ == "__main__":
    main()