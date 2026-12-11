import os

import torch
from pyannote.audio import Pipeline


def main() -> None:
    token = os.environ.get("HF_TOKEN")

    if not token:
        raise RuntimeError("環境変数 HF_TOKEN が設定されていません。")

    print("モデルを読み込んでいます。")

    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-community-1",
        token=token,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    pipeline.to(device)

    print("モデルの読み込みに成功しました。")
    print(f"使用デバイス: {device}")

    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")


if __name__ == "__main__":
    main()