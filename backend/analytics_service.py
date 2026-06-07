"""Subtitle and processing analytics aggregation."""

from __future__ import annotations

import time
from typing import Any


class AnalyticsService:
    def compute(
        self,
        segments: list[dict[str, Any]],
        detected_language: str,
        translation_language: str,
        duration_seconds: float,
        processing_started_at: float,
    ) -> dict[str, Any]:
        word_count = sum(len((s.get("text") or "").split()) for s in segments)
        lengths = [len((s.get("text") or "")) for s in segments if s.get("text")]
        avg_len = round(sum(lengths) / len(lengths), 1) if lengths else 0.0
        processing_time = round(time.time() - processing_started_at, 2)

        return {
            "duration_seconds": round(duration_seconds, 2),
            "subtitle_count": len(segments),
            "detected_language": detected_language,
            "translation_language": translation_language,
            "processing_time": processing_time,
            "words": word_count,
            "average_caption_length": avg_len,
        }


analytics_service = AnalyticsService()
