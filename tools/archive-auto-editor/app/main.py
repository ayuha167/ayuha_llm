from pathlib import Path

from extract_audio import extract_audio

video = Path("input/archive.mp4")
wav = Path("cache/analysis.wav")

extract_audio(video, wav)

print("OK")