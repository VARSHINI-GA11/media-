"""Gemini-powered localization pipeline with batched chunk translation."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

import google.generativeai as genai

from chunking_service import chunking_service
from languages import get_language_name

logger = logging.getLogger(__name__)


class LocalizationService:
    def __init__(self) -> None:
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required for localization")
        genai.configure(api_key=api_key)
        model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        self._model = genai.GenerativeModel(model_name)

    def localize(
        self,
        segments: list[dict[str, Any]],
        target_language_code: str,
        context: dict[str, Any],
    ) -> list[dict[str, Any]]:
        target_language = get_language_name(target_language_code)

        classification = self._classify_content(segments, context)
        style_profile = self._build_style_profile(context, classification, target_language)

        def translate_chunk(chunk: list[dict[str, Any]]) -> list[dict[str, Any]]:
            translated = self._translate_chunk(
                chunk, target_language, context, style_profile, classification
            )
            return self._validate_formatting(chunk, translated)

        return chunking_service.process_in_batches(segments, translate_chunk)

    def _classify_content(
        self, segments: list[dict[str, Any]], context: dict[str, Any]
    ) -> dict[str, Any]:
        sample = "\n".join(s["text"] for s in segments[:30])
        return {
            "topic": context.get("topic", "Entertainment"),
            "audience": context.get("audience", "General"),
            "tone": context.get("tone", "Casual"),
            "source_language": context.get("language", "English"),
            "sample_excerpt": sample[:2000],
        }

    def _build_style_profile(
        self,
        context: dict[str, Any],
        classification: dict[str, Any],
        target_language: str,
    ) -> dict[str, Any]:
        return {
            "max_chars_per_line": 42,
            "max_lines": 2,
            "reading_speed": "moderate",
            "formality": "formal" if context.get("tone") == "Formal" else "neutral",
            "preserve_names": True,
            "target_language": target_language,
            "audience": classification.get("audience", "General"),
            "topic": classification.get("topic", "Entertainment"),
        }

    def _translate_chunk(
        self,
        chunk: list[dict[str, Any]],
        target_language: str,
        context: dict[str, Any],
        style_profile: dict[str, Any],
        classification: dict[str, Any],
    ) -> list[dict[str, Any]]:
        payload = [
            {
                "index": seg.get("_batch_index", i),
                "start": seg["start"],
                "end": seg["end"],
                "text": seg["text"],
            }
            for i, seg in enumerate(chunk)
        ]
        prompt = f"""You are a professional subtitle localization engine.

STAGE 1 - Content: {json.dumps(classification)}
STAGE 2 - Style: {json.dumps(style_profile)}
STAGE 3 - Localize each subtitle block into {target_language}.

Rules:
- Preserve start/end timestamps exactly.
- Keep the same number of blocks and order.
- Optimize for on-screen readability (max ~{style_profile['max_chars_per_line']} chars/line).
- Preserve meaning, cultural references, and terminology from: {context.get('terminology_notes', [])}
- Return ONLY a JSON array of objects: index, start, end, text

Input blocks:
{json.dumps(payload, ensure_ascii=False)}
"""
        response = self._model.generate_content(
            prompt,
            generation_config={"temperature": 0.3, "response_mime_type": "application/json"},
        )
        raw = response.text or "[]"
        translated_items = json.loads(self._extract_json_array(raw))
        by_index = {int(item["index"]): item for item in translated_items if "index" in item}

        result: list[dict[str, Any]] = []
        for seg in chunk:
            idx = seg.get("_batch_index")
            item = by_index.get(idx, {})
            result.append(
                {
                    "start": float(item.get("start", seg["start"])),
                    "end": float(item.get("end", seg["end"])),
                    "text": (item.get("text") or seg["text"]).strip(),
                    "language": target_language,
                }
            )
        return result

    def _validate_formatting(
        self,
        original: list[dict[str, Any]],
        translated: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        validated: list[dict[str, Any]] = []
        for orig, trans in zip(original, translated):
            text = trans.get("text", "").strip()
            if not text:
                text = orig["text"]
            if len(text) > 120:
                text = text[:117] + "..."
            validated.append(
                {
                    "start": float(orig["start"]),
                    "end": float(orig["end"]),
                    "text": text,
                    "language": trans.get("language"),
                }
            )
        return validated

    @staticmethod
    def _extract_json_array(text: str) -> str:
        match = re.search(r"\[.*\]", text, re.DOTALL)
        return match.group(0) if match else text


_localization_service: LocalizationService | None = None


def get_localization_service() -> LocalizationService:
    global _localization_service
    if _localization_service is None:
        _localization_service = LocalizationService()
    return _localization_service
