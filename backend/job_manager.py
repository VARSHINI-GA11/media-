"""In-memory job registry with thread-safe updates and metadata tracking."""

from __future__ import annotations

import threading
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStage(str, Enum):
    UPLOAD = "upload"
    AUDIO_EXTRACTION = "audio_extraction"
    TRANSCRIPTION = "transcription"
    CONTEXT_ANALYSIS = "context_analysis"
    LOCALIZATION = "localization"
    SUBTITLE_GENERATION = "subtitle_generation"
    ANALYTICS = "analytics"
    CLEANUP = "cleanup"
    DONE = "done"


class JobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.RLock()

    def create_job(
        self,
        video_filename: str,
        target_languages: list[str] | None = None,
    ) -> str:
        job_id = uuid.uuid4().hex[:12]
        now = datetime.now(timezone.utc).isoformat()
        job = {
            "job_id": job_id,
            "status": JobStatus.PENDING.value,
            "progress": 0,
            "stage": JobStage.UPLOAD.value,
            "video": video_filename,
            "video_path": None,
            "audio_path": None,
            "target_languages": target_languages or ["es"],
            "transcript": [],
            "context": None,
            "localized_segments": {},
            "output_srt": {},
            "output_vtt": {},
            "analytics": None,
            "error": None,
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            self._jobs[job_id] = job
        return job_id

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return deepcopy(job) if job else None

    def update_job(self, job_id: str, **fields: Any) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            job.update(fields)
            job["updated_at"] = datetime.now(timezone.utc).isoformat()
            return deepcopy(job)

    def set_progress(self, job_id: str, progress: int, stage: str | JobStage) -> None:
        stage_value = stage.value if isinstance(stage, JobStage) else stage
        self.update_job(
            job_id,
            progress=max(0, min(100, progress)),
            stage=stage_value,
            status=JobStatus.PROCESSING.value,
        )

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            return [deepcopy(j) for j in self._jobs.values()]


job_manager = JobManager()
