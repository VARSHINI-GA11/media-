"""Batch subtitle segments for cost-efficient Gemini API calls."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable, TypeVar

T = TypeVar("T")

DEFAULT_CHUNK_SIZE = 50


class ChunkingService:
    def __init__(self, chunk_size: int = DEFAULT_CHUNK_SIZE) -> None:
        self.chunk_size = max(1, chunk_size)

    def chunk_segments(self, segments: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
        chunks: list[list[dict[str, Any]]] = []
        for i in range(0, len(segments), self.chunk_size):
            chunk = deepcopy(segments[i : i + self.chunk_size])
            for idx, seg in enumerate(chunk):
                seg["_batch_index"] = i + idx
            chunks.append(chunk)
        return chunks

    def merge_translated_chunks(
        self,
        translated_chunks: list[list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        merged: list[dict[str, Any]] = []
        for chunk in translated_chunks:
            for seg in chunk:
                clean = {k: v for k, v in seg.items() if not k.startswith("_")}
                merged.append(clean)
        merged.sort(key=lambda s: s.get("start", 0.0))
        return merged

    def process_in_batches(
        self,
        segments: list[dict[str, Any]],
        processor: Callable[[list[dict[str, Any]]], list[dict[str, Any]]],
    ) -> list[dict[str, Any]]:
        chunks = self.chunk_segments(segments)
        results: list[list[dict[str, Any]]] = []
        for chunk in chunks:
            results.append(processor(chunk))
        return self.merge_translated_chunks(results)


chunking_service = ChunkingService(
    chunk_size=int(__import__("os").getenv("GEMINI_CHUNK_SIZE", str(DEFAULT_CHUNK_SIZE)))
)
