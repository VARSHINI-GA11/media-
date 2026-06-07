"""Transcript context analysis: topic, audience, tone, and language."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

import google.generativeai as genai

logger = logging.getLogger(__name__)

VALID_TOPICS = {"News", "Sports", "Entertainment", "Education"}
VALID_AUDIENCES = {"Kids", "General", "Professional", "Regional"}
VALID_TONES = {"Formal", "Casual", "Energetic", "Narrative", "Instructional"}


class ContextService:
    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required for context analysis")
        genai.configure(api_key=api_key)
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        self._model = genai.GenerativeModel(model_name)

    def analyze(self, segments: list[dict[str, Any]]) -> dict[str, Any]:
        transcript = "\n".join(seg.get("text", "") for seg in segments[:200])
        if not transcript.strip():
            return self._default_context()

        prompt = f"""Analyze this media transcript and return ONLY valid JSON with these exact keys:
- topic: one of {sorted(VALID_TOPICS)}
- audience: one of {sorted(VALID_AUDIENCES)}
- tone: one of {sorted(VALID_TONES)}
- language: detected source language name in English (e.g. "English")
- summary: one sentence describing content context
- terminology_notes: list of up to 5 domain-specific terms found

Transcript:
{transcript[:12000]}
"""
        try:
            response = self._model.generate_content(
                prompt,
                generation_config={"temperature": 0.2, "response_mime_type": "application/json"},
            )
            raw = response.text or "{}"
            data = json.loads(self._extract_json(raw))
            return self._normalize_context(data, segments)
        except Exception as exc:
            logger.warning("Gemini context analysis failed, using heuristics: %s", exc)
            return self._heuristic_context(segments)

    def _normalize_context(
        self, data: dict[str, Any], segments: list[dict[str, Any]]
    ) -> dict[str, Any]:
        topic = data.get("topic", "Entertainment")
        if topic not in VALID_TOPICS:
            topic = "Entertainment"
        audience = data.get("audience", "General")
        if audience not in VALID_AUDIENCES:
            audience = "General"
        tone = data.get("tone", "Casual")
        if tone not in VALID_TONES:
            tone = "Casual"
        language = data.get("language") or segments[0].get("language", "English")
        return {
            "topic": topic,
            "audience": audience,
            "tone": tone,
            "language": language,
            "summary": data.get("summary", ""),
            "terminology_notes": data.get("terminology_notes", []),
        }

    def _heuristic_context(self, segments: list[dict[str, Any]]) -> dict[str, Any]:
        text = " ".join(s.get("text", "") for s in segments).lower()
        topic = "Entertainment"
        if any(w in text for w in ("goal", "score", "match", "team", "player")):
            topic = "Sports"
        elif any(w in text for w in ("lesson", "learn", "course", "study", "exam")):
            topic = "Education"
        elif any(w in text for w in ("breaking", "report", "president", "election")):
            topic = "News"

        audience = "Kids" if any(w in text for w in ("kids", "children", "cartoon")) else "General"
        tone = "Instructional" if "step" in text or "how to" in text else "Casual"
        language = segments[0].get("language", "English") if segments else "English"
        return {
            "topic": topic,
            "audience": audience,
            "tone": tone,
            "language": language,
            "summary": "Heuristic context analysis fallback.",
            "terminology_notes": [],
        }

    @staticmethod
    def _extract_json(text: str) -> str:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        return match.group(0) if match else text

    @staticmethod
    def _default_context() -> dict[str, Any]:
        return {
            "topic": "Entertainment",
            "audience": "General",
            "tone": "Casual",
            "language": "English",
            "summary": "",
            "terminology_notes": [],
        }


_context_service: ContextService | None = None


def get_context_service() -> ContextService:
    global _context_service
    if _context_service is None:
        _context_service = ContextService()
    return _context_service
