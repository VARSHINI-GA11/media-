"""FFmpeg/ffprobe media validation and mono 16 kHz WAV extraction."""

from __future__ import annotations

import json
import logging
import os
import subprocess
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ALLOWED_VIDEO = {".mp4", ".mkv", ".mov", ".avi"}
ALLOWED_AUDIO = {".wav", ".mp3", ".aac"}
ALLOWED_EXTENSIONS = ALLOWED_VIDEO | ALLOWED_AUDIO

SAMPLE_RATE = 16000
CHANNELS = 1


class FFmpegError(Exception):
    pass


class FFmpegService:
    def __init__(self, temp_dir: str | Path) -> None:
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def validate_extension(filename: str) -> str:
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise FFmpegError(
                f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )
        return ext

    def probe(self, input_path: str | Path) -> dict[str, Any]:
        input_path = Path(input_path)
        if not input_path.exists():
            raise FFmpegError(f"File not found: {input_path}")

        cmd = [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(input_path),
        ]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=120,
            )
            return json.loads(result.stdout)
        except subprocess.CalledProcessError as exc:
            raise FFmpegError(f"ffprobe failed: {exc.stderr}") from exc
        except FileNotFoundError as exc:
            raise FFmpegError(
                "ffprobe not found. Install FFmpeg and ensure it is on PATH."
            ) from exc
        except json.JSONDecodeError as exc:
            raise FFmpegError("Invalid ffprobe JSON output") from exc

    def get_duration_seconds(self, probe_data: dict[str, Any]) -> float:
        try:
            return float(probe_data["format"]["duration"])
        except (KeyError, TypeError, ValueError):
            return 0.0

    def extract_audio(self, input_path: str | Path, job_id: str) -> Path:
        """Extract mono 16 kHz PCM WAV suitable for WhisperX."""
        input_path = Path(input_path)
        output_path = self.temp_dir / f"{job_id}_audio.wav"

        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-ac",
            str(CHANNELS),
            "-ar",
            str(SAMPLE_RATE),
            "-c:a",
            "pcm_s16le",
            str(output_path),
        ]
        logger.info("Extracting audio: %s -> %s", input_path.name, output_path.name)
        try:
            subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=600,
            )
        except subprocess.CalledProcessError as exc:
            raise FFmpegError(f"ffmpeg audio extraction failed: {exc.stderr}") from exc
        except FileNotFoundError as exc:
            raise FFmpegError(
                "ffmpeg not found. Install FFmpeg and ensure it is on PATH."
            ) from exc

        if not output_path.exists() or output_path.stat().st_size == 0:
            raise FFmpegError("Audio extraction produced an empty file")

        return output_path

    def convert_audio_to_wav(self, input_path: str | Path, job_id: str) -> Path:
        """Normalize standalone audio uploads to WhisperX-compatible WAV."""
        return self.extract_audio(input_path, job_id)

    def needs_extraction(self, filename: str) -> bool:
        return Path(filename).suffix.lower() in ALLOWED_VIDEO


def get_ffmpeg_service() -> FFmpegService:
    base = Path(__file__).resolve().parent
    temp = os.getenv("TEMP_DIR", str(base / "temp"))
    return FFmpegService(temp)
