"""WhisperX transcription with optional alignment; graceful fallback for unsupported languages."""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

Segment = dict[str, Any]

# Languages WhisperX often cannot align without a custom wav2vec2 model.
# Transcription still works; we skip phoneme alignment and use segment timestamps.
SKIP_ALIGN_LANGS = frozenset(
    lang.strip().lower()
    for lang in os.getenv(
        "WHISPER_SKIP_ALIGN_LANGS",
        "ta,te,ml,kn,gu,pa,bn,mr,ne,si,my,km,lo,am,sw,zu,cy,bg,mk,sq,hy,ka,mn,uz,kk",
    ).split(",")
    if lang.strip()
)


def _base_lang(code: str) -> str:
    return code.lower().strip().split("-")[0]


class WhisperService:
    def __init__(self) -> None:
        self._model_name = os.getenv("WHISPER_MODEL", "base")
        self._device = os.getenv("WHISPER_DEVICE", "cpu")
        self._compute_type = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
        self._batch_size = int(os.getenv("WHISPER_BATCH_SIZE", "16"))
        self._force_no_align = os.getenv("WHISPER_NO_ALIGN", "false").lower() == "true"
        self._model = None
        self._align_cache: dict[str, tuple[Any, Any]] = {}

    def _load_model(self) -> Any:
        if self._model is None:
            import whisperx

            logger.info(
                "Loading WhisperX model=%s device=%s",
                self._model_name,
                self._device,
            )
            self._model = whisperx.load_model(
                self._model_name,
                self._device,
                compute_type=self._compute_type,
            )
        return self._model

    def _try_align(
        self,
        segments: list[dict[str, Any]],
        language_code: str,
        audio: Any,
    ) -> list[dict[str, Any]] | None:
        import whisperx

        lang = _base_lang(language_code)

        if self._force_no_align or lang in SKIP_ALIGN_LANGS:
            logger.info(
                "Skipping alignment for language=%s (no default align model or configured skip)",
                language_code,
            )
            return None

        try:
            if lang not in self._align_cache:
                model_a, metadata = whisperx.load_align_model(
                    language_code=lang,
                    device=self._device,
                )
                self._align_cache[lang] = (model_a, metadata)

            align_model, metadata = self._align_cache[lang]
            aligned = whisperx.align(
                segments,
                align_model,
                metadata,
                audio,
                self._device,
                return_char_alignments=False,
            )
            return aligned.get("segments", [])
        except (ValueError, RuntimeError, Exception) as exc:
            msg = str(exc).lower()
            if "align" in msg or lang in SKIP_ALIGN_LANGS:
                logger.warning(
                    "Alignment unavailable for %s: %s — using unaligned segments",
                    language_code,
                    exc,
                )
                return None
            raise

    def transcribe(self, audio_path: str, language: str | None = None) -> list[Segment]:
        import whisperx

        model = self._load_model()
        audio = whisperx.load_audio(audio_path)

        transcribe_kwargs: dict[str, Any] = {"batch_size": self._batch_size}
        if language:
            transcribe_kwargs["language"] = language

        result = model.transcribe(audio, **transcribe_kwargs)
        detected_language = _base_lang(result.get("language") or language or "en")
        raw_segments = result.get("segments") or []

        aligned_segments = self._try_align(raw_segments, detected_language, audio)
        use_segments = aligned_segments if aligned_segments is not None else raw_segments

        if aligned_segments is None and raw_segments:
            logger.info(
                "Transcription for %s completed without word alignment (%d segments)",
                detected_language,
                len(use_segments),
            )

        return self._normalize_segments(use_segments, detected_language)

    @staticmethod
    def _normalize_segments(raw_segments: list[dict[str, Any]], language: str) -> list[Segment]:
        segments: list[Segment] = []
        for seg in raw_segments:
            text = (seg.get("text") or "").strip()
            if not text:
                continue
            start = float(seg.get("start", 0.0))
            end = float(seg.get("end", start + 0.5))
            segments.append(
                {
                    "start": round(start, 3),
                    "end": round(max(end, start + 0.1), 3),
                    "text": text,
                    "language": language,
                }
            )
        return segments


whisper_service = WhisperService()
