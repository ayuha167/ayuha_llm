from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import sys
import threading
import traceback
import wave
from datetime import datetime
from pathlib import Path
from tkinter import (
    BOTH,
    END,
    LEFT,
    RIGHT,
    X,
    Button,
    Frame,
    Label,
    StringVar,
    Text,
    messagebox,
)
from tkinter import ttk

from tkinterdnd2 import DND_FILES, TkinterDnD


APP_NAME = "アーカイブ自動編集くん"

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_DIR = PROJECT_ROOT / "input"
OUTPUT_DIR = PROJECT_ROOT / "output"
CACHE_DIR = PROJECT_ROOT / "cache"
RESULTS_DIR = PROJECT_ROOT / "results"
CONFIG_PATH = PROJECT_ROOT / "config" / "settings.json"

WORK_VIDEO_PATH = INPUT_DIR / "archive.mp4"

PIPELINE_SCRIPTS = [
    ("音声を抽出しています", "extract_audio.py"),
    ("話者を分離しています", "diarize.py"),
    ("単語時刻つきで文字起こしをしています", "transcribe.py"),
]

CLEANUP_FILES = [
    CACHE_DIR / "analysis.wav",
    OUTPUT_DIR / "speakers.csv",
    OUTPUT_DIR / "transcript.csv",
    OUTPUT_DIR / "words.csv",
    OUTPUT_DIR / "aligned_transcript.csv",
    OUTPUT_DIR / "my_transcript.csv",
    OUTPUT_DIR / "my_clips.csv",
    OUTPUT_DIR / "my_clips.edl",
]

RESULT_FILES = [
    "speakers.csv",
    "transcript.csv",
    "words.csv",
    "aligned_transcript.csv",
    "my_transcript.csv",
    "my_clips.csv",
    "my_clips.edl",
]


class ArchiveAutoEditor(TkinterDnD.Tk):
    def __init__(self) -> None:
        super().__init__()

        self.title(APP_NAME)
        self.geometry("760x610")
        self.minsize(680, 520)

        self.selected_video: Path | None = None
        self.is_running = False

        self.status_var = StringVar(
            value="動画ファイルをドラッグ＆ドロップしてください"
        )
        self.file_var = StringVar(value="動画は選択されていません")

        self.create_widgets()

    def create_widgets(self) -> None:
        header = Label(
            self,
            text=APP_NAME,
            font=("Yu Gothic UI", 20, "bold"),
            pady=16,
        )
        header.pack()

        description = Label(
            self,
            text=(
                "配信アーカイブをドロップすると、"
                "話者分離・文字起こし・EDL作成まで実行します。"
            ),
            font=("Yu Gothic UI", 10),
        )
        description.pack(pady=(0, 14))

        self.drop_area = Label(
            self,
            text=(
                "ここに動画を\n"
                "ドラッグ＆ドロップ\n\n"
                "MP4 / MOV / MKV / M4V / AVI / WEBM"
            ),
            relief="groove",
            borderwidth=2,
            width=60,
            height=9,
            font=("Yu Gothic UI", 13, "bold"),
        )
        self.drop_area.pack(fill=X, padx=30, pady=8)

        self.drop_area.drop_target_register(DND_FILES)
        self.drop_area.dnd_bind("<<Drop>>", self.on_drop)

        file_label = Label(
            self,
            textvariable=self.file_var,
            font=("Yu Gothic UI", 10),
            wraplength=680,
        )
        file_label.pack(padx=30, pady=8)

        options_frame = Frame(self)
        options_frame.pack(fill=X, padx=30, pady=6)

        self.auto_speaker_var = StringVar(value="auto")

        Label(
            options_frame,
            text="話者選択:",
            font=("Yu Gothic UI", 10),
        ).pack(side=LEFT)

        self.auto_radio = ttk.Radiobutton(
            options_frame,
            text="発言時間が最長の話者を自分として自動選択",
            variable=self.auto_speaker_var,
            value="auto",
        )
        self.auto_radio.pack(side=LEFT, padx=8)

        self.settings_radio = ttk.Radiobutton(
            options_frame,
            text="settings.jsonの話者を使用",
            variable=self.auto_speaker_var,
            value="settings",
        )
        self.settings_radio.pack(side=LEFT, padx=8)

        button_frame = Frame(self)
        button_frame.pack(fill=X, padx=30, pady=10)

        self.start_button = Button(
            button_frame,
            text="自動編集を開始",
            command=self.start_processing,
            font=("Yu Gothic UI", 12, "bold"),
            height=2,
        )
        self.start_button.pack(side=LEFT, fill=X, expand=True, padx=(0, 5))

        self.info_button = Button(
            button_frame,
            text="情報を作成",
            command=self.start_information_generation,
            font=("Yu Gothic UI", 10, "bold"),
            height=2,
        )
        self.info_button.pack(side=LEFT, padx=5)

        self.resolve_button = Button(
            button_frame,
            text="Resolve素材を作成",
            command=self.start_resolve_asset_generation,
            font=("Yu Gothic UI", 10, "bold"),
            height=2,
        )
        self.resolve_button.pack(side=LEFT, padx=5)

        settings_button = Button(
            button_frame,
            text="設定を開く",
            command=self.open_settings,
            font=("Yu Gothic UI", 10),
            height=2,
        )
        settings_button.pack(side=LEFT, padx=5)

        results_button = Button(
            button_frame,
            text="結果フォルダ",
            command=self.open_results,
            font=("Yu Gothic UI", 10),
            height=2,
        )
        results_button.pack(side=RIGHT, padx=(5, 0))

        status_frame = Frame(self)
        status_frame.pack(fill=X, padx=30, pady=(5, 0))

        Label(
            status_frame,
            textvariable=self.status_var,
            font=("Yu Gothic UI", 10, "bold"),
        ).pack(anchor="w")

        self.progress = ttk.Progressbar(
            self,
            mode="determinate",
            maximum=7,
        )
        self.progress.pack(fill=X, padx=30, pady=8)

        self.log_text = Text(
            self,
            height=12,
            wrap="word",
            font=("Consolas", 9),
        )
        self.log_text.pack(
            fill=BOTH,
            expand=True,
            padx=30,
            pady=(2, 20),
        )

    def on_drop(self, event) -> None:
        if self.is_running:
            return

        paths = self.tk.splitlist(event.data)

        if not paths:
            return

        path = Path(paths[0].strip("{}")).resolve()

        allowed_extensions = {
            ".mp4",
            ".mov",
            ".mkv",
            ".m4v",
            ".avi",
            ".webm",
        }

        if not path.is_file():
            messagebox.showerror(
                APP_NAME,
                "動画ファイルを選択してください。",
            )
            return

        if path.suffix.lower() not in allowed_extensions:
            messagebox.showerror(
                APP_NAME,
                f"未対応のファイル形式です: {path.suffix}",
            )
            return

        self.selected_video = path
        self.file_var.set(str(path))
        self.status_var.set("動画を受け付けました")
        self.log(f"選択された動画: {path}")

    def start_processing(self) -> None:
        if self.is_running:
            return

        if self.selected_video is None:
            messagebox.showwarning(
                APP_NAME,
                "先に動画ファイルをドラッグ＆ドロップしてください。",
            )
            return

        self.is_running = True
        self.start_button.config(state="disabled")
        self.info_button.config(state="disabled")
        self.resolve_button.config(state="disabled")
        self.progress["value"] = 0
        self.log_text.delete("1.0", END)

        worker = threading.Thread(
            target=self.process_video,
            daemon=True,
        )
        worker.start()

    def process_video(self) -> None:
        try:
            video_path = self.selected_video

            if video_path is None:
                raise RuntimeError("動画が選択されていません。")

            self.prepare_directories()
            self.set_status("前回の作業ファイルを整理しています")
            self.cleanup_previous_outputs()

            self.set_status("動画を作業フォルダへ準備しています")
            self.log("動画を作業用ファイルとしてコピーします。")

            self.copy_video_to_work_path(video_path)
            self.update_source_filename(video_path.name)

            self.advance_progress()

            for status, script_name in PIPELINE_SCRIPTS:
                self.set_status(status)
                self.run_script(script_name)
                if script_name == "extract_audio.py":
                    self.validate_audio_duration()
                self.advance_progress()

            if self.auto_speaker_var.get() == "auto":
                self.set_status("自分の話者を自動判定しています")
                speaker = self.detect_dominant_speaker()
                self.update_my_speaker(speaker)
                self.log(f"自動選択した話者: {speaker}")
            else:
                speaker = self.read_configured_speaker()
                self.log(f"設定済みの話者を使用: {speaker}")

            self.advance_progress()

            self.set_status("単語単位で自分の発言を抽出しています")
            self.run_script("align_words.py")

            self.set_status("DaVinci Resolve用EDLを作成しています")
            self.run_script("create_edl.py")

            self.advance_progress()

            self.set_status("結果を保存しています")
            summary = self.build_summary(video_path, speaker)
            result_dir = self.archive_results(video_path, summary)

            self.progress["value"] = 7
            self.set_status("処理が完了しました")

            self.log("")
            self.log("すべての処理が完了しました。")
            self.log(f"結果フォルダ: {result_dir}")
            self.log(f"EDL: {result_dir / 'my_clips.edl'}")
            self.log("")
            self.log(summary)

            self.after(
                0,
                lambda: self.show_completion(result_dir, summary),
            )

        except Exception as error:
            self.log("")
            self.log("エラーが発生しました。")
            self.log(str(error))
            self.log(traceback.format_exc())

            self.set_status("処理中にエラーが発生しました")

            self.after(
                0,
                lambda: messagebox.showerror(
                    APP_NAME,
                    f"処理に失敗しました。\n\n{error}",
                ),
            )

        finally:
            self.is_running = False
            self.after(
                0,
                lambda: self.start_button.config(
                    state="normal"
                ),
            )
            self.after(
                0,
                lambda: self.info_button.config(
                    state="normal"
                ),
            )
            self.after(
                0,
                lambda: self.resolve_button.config(
                    state="normal"
                ),
            )


    def cleanup_previous_outputs(self) -> None:
        removed = 0
        for path in CLEANUP_FILES:
            if path.exists():
                try:
                    path.unlink()
                    removed += 1
                    self.log(f"削除: {path.relative_to(PROJECT_ROOT)}")
                except OSError as error:
                    raise RuntimeError(f"前回の作業ファイルを削除できません: {path}\n{error}") from error
        self.log(f"前回の作業ファイルを{removed}件削除しました。")

    def get_media_duration(self, path: Path) -> float:
        if path.suffix.lower() == ".wav":
            with wave.open(str(path), "rb") as wav_file:
                return wav_file.getnframes() / float(wav_file.getframerate())
        command = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return float(result.stdout.strip())

    def validate_audio_duration(self) -> None:
        audio_path = CACHE_DIR / "analysis.wav"
        if not audio_path.exists():
            raise RuntimeError("音声抽出後のanalysis.wavが見つかりません。")
        video_duration = self.get_media_duration(WORK_VIDEO_PATH)
        audio_duration = self.get_media_duration(audio_path)
        tolerance = float(self.load_settings().get("audio_duration_tolerance_seconds", 5.0))
        difference = abs(video_duration - audio_duration)
        self.log(f"動画長: {self.format_duration(video_duration)} / 音声長: {self.format_duration(audio_duration)}")
        if difference > tolerance:
            raise RuntimeError(
                "音声の長さが元動画と一致しません。\n"
                f"動画: {self.format_duration(video_duration)}\n"
                f"音声: {self.format_duration(audio_duration)}\n"
                f"差: {difference:.1f}秒（許容値 {tolerance:.1f}秒）"
            )

    @staticmethod
    def format_duration(seconds: float) -> str:
        total = max(0, round(seconds))
        hours, remainder = divmod(total, 3600)
        minutes, secs = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}" if hours else f"{minutes:02d}:{secs:02d}"

    @staticmethod
    def count_csv_rows(path: Path) -> int:
        if not path.exists():
            return 0
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            return sum(1 for _ in csv.DictReader(file))

    def build_summary(self, source_video: Path, speaker: str) -> str:
        video_duration = self.get_media_duration(WORK_VIDEO_PATH)
        audio_duration = self.get_media_duration(CACHE_DIR / "analysis.wav")
        transcript_count = self.count_csv_rows(OUTPUT_DIR / "transcript.csv")
        speaker_count = self.count_csv_rows(OUTPUT_DIR / "my_transcript.csv")
        clip_count = self.count_csv_rows(OUTPUT_DIR / "my_clips.csv")
        clip_duration = 0.0
        clips_path = OUTPUT_DIR / "my_clips.csv"
        if clips_path.exists():
            with clips_path.open("r", encoding="utf-8-sig", newline="") as file:
                clip_duration = sum(float(row.get("duration", 0) or 0) for row in csv.DictReader(file))
        removed_duration = max(0.0, video_duration - clip_duration)
        return (
            "──────────────\n"
            "アーカイブ自動編集くん Version 2.0\n"
            "解析完了\n\n"
            f"元動画: {source_video.name}\n"
            f"動画長: {self.format_duration(video_duration)}\n"
            f"抽出音声: {self.format_duration(audio_duration)}\n"
            f"採用区間: {self.format_duration(clip_duration)}\n"
            f"削除時間: {self.format_duration(removed_duration)}\n"
            f"文字起こし数: {transcript_count}件\n"
            f"本人の発話数: {speaker_count}件\n"
            f"最終クリップ数: {clip_count}件\n"
            f"使用話者: {speaker}\n"
            "──────────────"
        )

    def prepare_directories(self) -> None:
        for directory in [
            INPUT_DIR,
            OUTPUT_DIR,
            CACHE_DIR,
            RESULTS_DIR,
            CONFIG_PATH.parent,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

    def copy_video_to_work_path(self, source: Path) -> None:
        if source.resolve() == WORK_VIDEO_PATH.resolve():
            return

        if WORK_VIDEO_PATH.exists():
            WORK_VIDEO_PATH.unlink()

        shutil.copy2(source, WORK_VIDEO_PATH)

    def run_script(self, script_name: str) -> None:
        script_path = PROJECT_ROOT / "app" / script_name

        if not script_path.exists():
            raise FileNotFoundError(
                f"スクリプトがありません: {script_path}"
            )

        python_path = self.get_venv_python()

        env = os.environ.copy()

        cuda_path = (
            Path(
                r"C:\Program Files\NVIDIA GPU Computing Toolkit"
            )
            / "CUDA"
            / "v12.8"
            / "bin"
        )

        if cuda_path.exists():
            env["PATH"] = (
                str(cuda_path)
                + os.pathsep
                + env.get("PATH", "")
            )

        command = [
            str(python_path),
            str(script_path),
        ]

        self.log("")
        self.log(f"> {' '.join(command)}")

        process = subprocess.Popen(
            command,
            cwd=PROJECT_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

        assert process.stdout is not None

        for line in process.stdout:
            self.log(line.rstrip())

        return_code = process.wait()

        if return_code != 0:
            raise RuntimeError(
                f"{script_name}がエラー終了しました。"
                f" 終了コード: {return_code}"
            )

    def get_venv_python(self) -> Path:
        local_python = (
            PROJECT_ROOT
            / ".venv"
            / "Scripts"
            / "python.exe"
        )

        if local_python.exists():
            return local_python

        # GUIを通常のPythonから起動した場合は、同じPython環境を
        # 後続スクリプトにも使用します。
        current_python = Path(sys.executable)
        if current_python.exists() and current_python.name.lower() in {
            "python.exe",
            "pythonw.exe",
        }:
            return current_python

        raise FileNotFoundError(
            "実行用Pythonが見つかりません。\n"
            "setup_environment.batを実行して、.venvを作成してください。"
        )

    def detect_dominant_speaker(self) -> str:
        """speakers.csvから発言時間が最長の話者を選ぶ。

        Version 2.0ではalign.pyを実行しないため、
        aligned_transcript.csvではなく話者分離結果を直接使用する。
        """
        speakers_path = OUTPUT_DIR / "speakers.csv"

        if not speakers_path.exists():
            raise FileNotFoundError(
                f"話者分離結果がありません: {speakers_path}"
            )

        durations: dict[str, float] = {}

        with speakers_path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as csv_file:
            reader = csv.DictReader(csv_file)

            required = {"start", "end", "speaker"}
            if not required.issubset(reader.fieldnames or []):
                raise ValueError(
                    "speakers.csvにstart、end、speaker列がありません。"
                )

            for row in reader:
                speaker = row["speaker"].strip()
                start = float(row["start"])
                end = float(row["end"])

                if not speaker or end <= start:
                    continue

                durations[speaker] = (
                    durations.get(speaker, 0.0)
                    + (end - start)
                )

        if not durations:
            raise RuntimeError(
                "有効な話者を検出できませんでした。"
            )

        sorted_speakers = sorted(
            durations.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        self.log("話者ごとの発言時間:")

        for speaker, duration in sorted_speakers:
            self.log(
                f"  {speaker}: "
                f"{duration:.1f}秒 "
                f"({duration / 60:.1f}分)"
            )

        return sorted_speakers[0][0]

    def load_settings(self) -> dict:
        if not CONFIG_PATH.exists():
            return {}

        with CONFIG_PATH.open(
            "r",
            encoding="utf-8",
        ) as file:
            return json.load(file)

    def save_settings(self, settings: dict) -> None:
        CONFIG_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with CONFIG_PATH.open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                settings,
                file,
                ensure_ascii=False,
                indent=2,
            )

    def update_my_speaker(self, speaker: str) -> None:
        settings = self.load_settings()
        settings["my_speaker"] = speaker
        self.save_settings(settings)

    def read_configured_speaker(self) -> str:
        settings = self.load_settings()
        speaker = settings.get("my_speaker")

        if not speaker:
            raise ValueError(
                "settings.jsonにmy_speakerがありません。"
            )

        return str(speaker)

    def update_source_filename(self, filename: str) -> None:
        settings = self.load_settings()

        settings["source_clip_name"] = filename

        if not settings.get("source_reel"):
            settings["source_reel"] = "ARCHIVE"

        self.save_settings(settings)

    def archive_results(self, source_video: Path, summary: str) -> Path:
        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        safe_stem = "".join(
            character
            if character.isalnum() or character in "-_"
            else "_"
            for character in source_video.stem
        )

        result_dir = (
            RESULTS_DIR
            / f"{timestamp}_{safe_stem}"
        )

        result_dir.mkdir(
            parents=True,
            exist_ok=False,
        )

        for filename in RESULT_FILES:
            source = OUTPUT_DIR / filename

            if source.exists():
                shutil.copy2(
                    source,
                    result_dir / filename,
                )

        if CONFIG_PATH.exists():
            shutil.copy2(
                CONFIG_PATH,
                result_dir / "settings.json",
            )

        (result_dir / "summary.txt").write_text(summary + "\n", encoding="utf-8")

        source_info = {
            "original_video": str(source_video),
            "processed_at": datetime.now().isoformat(),
        }

        with (
            result_dir / "source.json"
        ).open(
            "w",
            encoding="utf-8",
        ) as file:
            json.dump(
                source_info,
                file,
                ensure_ascii=False,
                indent=2,
            )

        return result_dir

    def start_information_generation(self) -> None:
        if self.is_running:
            return

        self.is_running = True
        self.start_button.config(state="disabled")
        self.info_button.config(state="disabled")
        self.resolve_button.config(state="disabled")
        self.set_status("動画情報作成用ファイルを準備しています")

        worker = threading.Thread(
            target=self.generate_information_file,
            daemon=True,
        )
        worker.start()

    def generate_information_file(self) -> None:
        try:
            self.prepare_directories()
            self.run_script("generate_information.py")
            latest_result = self.find_latest_result_directory()
            requirements_path = latest_result / "video_requirements.txt"

            if not requirements_path.exists():
                raise FileNotFoundError(
                    f"生成結果が見つかりません: {requirements_path}"
                )

            self.set_status("動画情報作成用ファイルを生成しました")
            self.log("")
            self.log(f"生成ファイル: {requirements_path}")
            self.log("このvideo_requirements.txtをChatGPTへ添付してください。")
            self.after(
                0,
                lambda: self.show_information_completion(requirements_path),
            )

        except Exception as error:
            self.log("")
            self.log("情報作成中にエラーが発生しました。")
            self.log(str(error))
            self.log(traceback.format_exc())
            self.set_status("情報作成中にエラーが発生しました")
            self.after(
                0,
                lambda: messagebox.showerror(
                    APP_NAME,
                    f"情報作成に失敗しました。\n\n{error}",
                ),
            )

        finally:
            self.is_running = False
            self.after(0, lambda: self.start_button.config(state="normal"))
            self.after(0, lambda: self.info_button.config(state="normal"))
            self.after(0, lambda: self.resolve_button.config(state="normal"))

    def start_resolve_asset_generation(self) -> None:
        if self.is_running:
            return

        self.is_running = True
        self.start_button.config(state="disabled")
        self.info_button.config(state="disabled")
        self.resolve_button.config(state="disabled")
        self.set_status("DaVinci Resolve用素材を準備しています")

        worker = threading.Thread(
            target=self.generate_resolve_assets,
            daemon=True,
        )
        worker.start()

    def generate_resolve_assets(self) -> None:
        try:
            self.prepare_directories()
            self.run_script("generate_davinci_assets.py")

            latest_result = self.find_latest_result_directory()
            package_dir = latest_result / "resolve_assets"

            if not package_dir.exists():
                raise FileNotFoundError(
                    f"生成結果が見つかりません: {package_dir}"
                )

            self.set_status("DaVinci Resolve用素材を生成しました")
            self.log("")
            self.log(f"生成フォルダ: {package_dir}")
            self.log(
                "lower_thirds.srtはDaVinci Resolveへ"
                "字幕として読み込めます。"
            )

            self.after(
                0,
                lambda: self.show_resolve_completion(package_dir),
            )

        except Exception as error:
            self.log("")
            self.log("Resolve素材作成中にエラーが発生しました。")
            self.log(str(error))
            self.log(traceback.format_exc())
            self.set_status("Resolve素材作成中にエラーが発生しました")

            self.after(
                0,
                lambda: messagebox.showerror(
                    APP_NAME,
                    f"Resolve素材の作成に失敗しました。\n\n{error}",
                ),
            )

        finally:
            self.is_running = False
            self.after(0, lambda: self.start_button.config(state="normal"))
            self.after(0, lambda: self.info_button.config(state="normal"))
            self.after(0, lambda: self.resolve_button.config(state="normal"))

    def show_resolve_completion(self, package_dir: Path) -> None:
        answer = messagebox.askyesno(
            APP_NAME,
            "DaVinci Resolve用素材を生成しました。\n\n"
            f"保存先:\n{package_dir}\n\n"
            "保存先フォルダを開きますか？",
        )

        if answer:
            os.startfile(package_dir)

    def find_latest_result_directory(self) -> Path:
        result_directories = [
            path for path in RESULTS_DIR.iterdir() if path.is_dir()
        ]
        if not result_directories:
            raise FileNotFoundError(
                "resultsフォルダに解析結果がありません。\n"
                "先に『自動編集を開始』を実行してください。"
            )
        return max(
            result_directories,
            key=lambda path: path.stat().st_mtime,
        )

    def show_information_completion(self, requirements_path: Path) -> None:
        answer = messagebox.askyesno(
            APP_NAME,
            "video_requirements.txtを生成しました。\n\n"
            f"保存先:\n{requirements_path}\n\n"
            "保存先フォルダを開きますか？",
        )
        if answer:
            os.startfile(requirements_path.parent)

    def open_settings(self) -> None:
        CONFIG_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not CONFIG_PATH.exists():
            self.save_settings({
                "my_speaker": "SPEAKER_00",
                "minimum_word_speaker_overlap_ratio": 0.35,
                "word_group_gap_seconds": 0.55,
                "word_group_pre_padding_seconds": 0.08,
                "word_group_post_padding_seconds": 0.12,
                "include_review_segments": True,
                "pre_padding_seconds": 0.7,
                "post_padding_seconds": 1.0,
                "merge_gap_seconds": 2.0,
                "minimum_clip_seconds": 1.0,
                "video_fps": 30,
                "drop_frame": False,
                "timeline_start_timecode": "01:00:00:00",
                "source_reel": "ARCHIVE",
                "source_clip_name": "archive.mp4",
                "remove_filler_only_segments": True,
                "filler_words": ["えー", "えっと", "あの", "あのー", "うーん", "そのー", "まあ", "はい"],
                "filler_max_duration_seconds": 3.0,
                "audio_duration_tolerance_seconds": 5.0,
            })

        os.startfile(CONFIG_PATH)

    def open_results(self) -> None:
        RESULTS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )
        os.startfile(RESULTS_DIR)

    def show_completion(self, result_dir: Path, summary: str) -> None:
        answer = messagebox.askyesno(
            APP_NAME,
            summary + "\n\n"
            f"保存先:\n{result_dir}\n\n"
            "結果フォルダを開きますか？",
        )

        if answer:
            os.startfile(result_dir)

    def set_status(self, text: str) -> None:
        self.after(
            0,
            lambda: self.status_var.set(text),
        )
        self.log(text)

    def advance_progress(self) -> None:
        self.after(
            0,
            lambda: self.progress.configure(
                value=min(
                    7,
                    float(self.progress["value"]) + 1,
                )
            ),
        )

    def log(self, text: str) -> None:
        def append() -> None:
            self.log_text.insert(END, text + "\n")
            self.log_text.see(END)

        self.after(0, append)


def main() -> None:
    app = ArchiveAutoEditor()
    app.mainloop()


if __name__ == "__main__":
    main()