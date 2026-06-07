"""SRT and WebVTT subtitle generation and parsing."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


class SubtitleService:
    @staticmethod
    def _format_timestamp_srt(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int(round((seconds - int(seconds)) * 1000))
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    @staticmethod
    def _format_timestamp_vtt(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int(round((seconds - int(seconds)) * 1000))
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"

    def generate_srt(self, segments: list[dict[str, Any]]) -> str:
        lines: list[str] = []
        for i, seg in enumerate(segments, start=1):
            start = self._format_timestamp_srt(float(seg["start"]))
            end = self._format_timestamp_srt(float(seg["end"]))
            text = (seg.get("text") or "").strip()
            lines.append(str(i))
            lines.append(f"{start} --> {end}")
            lines.append(text)
            lines.append("")
        return "\n".join(lines).strip() + "\n"

    def generate_vtt(self, segments: list[dict[str, Any]]) -> str:
        lines = ["WEBVTT", ""]
        for seg in segments:
            start = self._format_timestamp_vtt(float(seg["start"]))
            end = self._format_timestamp_vtt(float(seg["end"]))
            text = (seg.get("text") or "").strip()
            lines.append(f"{start} --> {end}")
            lines.append(text)
            lines.append("")
        return "\n".join(lines).strip() + "\n"

    def write_srt(self, segments: list[dict[str, Any]], path: str | Path) -> Path:
        path = Path(path)
        path.write_text(self.generate_srt(segments), encoding="utf-8")
        return path

    def write_vtt(self, segments: list[dict[str, Any]], path: str | Path) -> Path:
        path = Path(path)
        path.write_text(self.generate_vtt(segments), encoding="utf-8")
        return path

    def parse_srt(self, content: str) -> list[dict[str, Any]]:
        blocks = re.split(r"\n\s*\n", content.strip(), flags=re.MULTILINE)
        segments: list[dict[str, Any]] = []
        time_re = re.compile(
            r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
        )

        def to_seconds(h: str, m: str, s: str, ms: str) -> float:
            return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

        for block in blocks:
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if len(lines) < 2:
                continue
            time_line = lines[1] if lines[0].isdigit() else lines[0]
            text_lines = lines[2:] if lines[0].isdigit() else lines[1:]
            match = time_re.search(time_line)
            if not match:
                continue
            g = match.groups()
            segments.append(
                {
                    "start": to_seconds(g[0], g[1], g[2], g[3]),
                    "end": to_seconds(g[4], g[5], g[6], g[7]),
                    "text": "\n".join(text_lines),
                }
            )
        return segments

    def parse_vtt(self, content: str) -> list[dict[str, Any]]:
        content = re.sub(r"^WEBVTT.*\n", "", content, flags=re.MULTILINE)
        content = content.replace(".", ",")
        return self.parse_srt(content)


subtitle_service = SubtitleService()
