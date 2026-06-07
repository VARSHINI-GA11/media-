"""Remove temporary artifacts after pipeline completion."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Iterable

logger = logging.getLogger(__name__)


class CleanupService:
    def __init__(self, temp_dir: str | Path, uploads_dir: str | Path | None = None) -> None:
        self.temp_dir = Path(temp_dir)
        self.uploads_dir = Path(uploads_dir) if uploads_dir else None

    def delete_paths(self, paths: Iterable[str | Path]) -> list[str]:
        removed: list[str] = []
        for path in paths:
            p = Path(path)
            try:
                if p.is_file():
                    p.unlink(missing_ok=True)
                    removed.append(str(p))
                elif p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                    removed.append(str(p))
            except OSError as exc:
                logger.warning("Failed to delete %s: %s", p, exc)
        return removed

    def cleanup_job(
        self,
        job_id: str,
        audio_path: str | Path | None = None,
        chunk_dirs: list[str | Path] | None = None,
        remove_upload: bool = False,
        upload_path: str | Path | None = None,
    ) -> dict[str, list[str]]:
        targets: list[Path] = []
        if audio_path:
            targets.append(Path(audio_path))
        if chunk_dirs:
            targets.extend(Path(d) for d in chunk_dirs)
        # Remove any job-scoped temp files
        if self.temp_dir.exists():
            for pattern in (f"{job_id}_*", f"chunk_{job_id}_*"):
                targets.extend(self.temp_dir.glob(pattern))

        removed = self.delete_paths(targets)

        if remove_upload and upload_path:
            removed.extend(self.delete_paths([upload_path]))

        logger.info("Cleanup job %s removed %d paths", job_id, len(removed))
        return {"removed": removed}


def get_cleanup_service() -> CleanupService:
    base = Path(__file__).resolve().parent
    import os

    temp = os.getenv("TEMP_DIR", str(base / "temp"))
    uploads = os.getenv("UPLOAD_DIR", str(base / "uploads"))
    return CleanupService(temp, uploads)
