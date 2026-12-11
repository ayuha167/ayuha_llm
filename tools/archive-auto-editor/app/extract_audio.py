import subprocess
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
VIDEO_PATH = PROJECT_DIR / "input" / "archive.mp4"
WAV_PATH = PROJECT_DIR / "cache" / "analysis.wav"


def extract_audio(video_path: Path, wav_path: Path) -> None:
    if not video_path.exists():
        raise FileNotFoundError(f"入力動画が見つかりません: {video_path}")

    wav_path.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-map", "0:a:0",
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(wav_path),
    ]

    print(f"入力動画: {video_path}")
    print(f"出力音声: {wav_path}")

    subprocess.run(command, check=True)

    if not wav_path.exists():
        raise RuntimeError("音声ファイルが生成されませんでした。")

    print("音声抽出が完了しました。")


if __name__ == "__main__":
    extract_audio(VIDEO_PATH, WAV_PATH)