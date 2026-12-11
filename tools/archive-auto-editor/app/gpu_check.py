import sys


def main() -> int:
    print("=== Archive Auto Editor GPU Check ===")
    print(f"Python: {sys.executable}")

    try:
        import torch
    except Exception as exc:
        print(f"ERROR: PyTorch import failed: {exc}")
        return 1

    print(f"PyTorch: {torch.__version__}")
    print(f"PyTorch CUDA runtime: {torch.version.cuda}")
    print(f"CUDA available: {torch.cuda.is_available()}")

    if not torch.cuda.is_available():
        print("ERROR: CUDA is not available in this Python environment.")
        print("Run enable_gpu.bat and confirm that the NVIDIA driver is current.")
        return 2

    print(f"GPU count: {torch.cuda.device_count()}")
    for index in range(torch.cuda.device_count()):
        print(f"GPU {index}: {torch.cuda.get_device_name(index)}")

    try:
        x = torch.randn((2048, 2048), device="cuda")
        y = x @ x
        torch.cuda.synchronize()
        print(f"CUDA calculation: OK ({float(y[0, 0]):.3f})")
    except Exception as exc:
        print(f"ERROR: CUDA calculation failed: {exc}")
        return 3

    try:
        import ctranslate2
        print(f"CTranslate2: {ctranslate2.__version__}")
        count = ctranslate2.get_cuda_device_count()
        print(f"CTranslate2 CUDA device count: {count}")
        if count < 1:
            print("WARNING: faster-whisper may not be able to use CUDA.")
    except Exception as exc:
        print(f"WARNING: CTranslate2 GPU check failed: {exc}")

    print("GPU check completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
