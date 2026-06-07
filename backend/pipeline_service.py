"""End-to-end media localization pipeline orchestration."""

from __future__ import annotations

import logging
import os
import threading
import time
from pathlib import Path
from typing import Any

from analytics_service import analytics_service
from cleanup_service import get_cleanup_service
from context_service import get_context_service
from ffmpeg_service import FFmpegError, get_ffmpeg_service
from job_manager import JobStage, JobStatus, job_manager
from languages import get_language_name
from localization_service import get_localization_service
from notification_service import notification_service
from subtitle_service import subtitle_service
from webhook_service import webhook_service
from whisper_service import whisper_service

logger = logging.getLogger(__name__)


class PipelineService:
    def __init__(self) -> None:
        base = Path(__file__).resolve().parent
        self.upload_dir = Path(os.getenv("UPLOAD_DIR", str(base / "uploads")))
        self.output_dir = Path(os.getenv("OUTPUT_DIR", str(base / "outputs")))
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ffmpeg = get_ffmpeg_service()
        self.cleanup = get_cleanup_service()

    def start_processing(self, job_id: str) -> None:
        thread = threading.Thread(
            target=self._run_pipeline,
            args=(job_id,),
            name=f"pipeline-{job_id}",
            daemon=True,
        )
        thread.start()

    def _emit(self, event: str, job_id: str, data: dict[str, Any] | None = None) -> None:
        notification_service.emit(event, job_id=job_id, data=data)

    def _run_with_heartbeat(
        self,
        job_id: str,
        stage: JobStage,
        progress_start: int,
        progress_end: int,
        fn,
    ):
        """Tick progress while a long CPU/API step runs so the UI does not look frozen."""
        stop = threading.Event()

        def heartbeat() -> None:
            p = progress_start
            while not stop.is_set() and p < progress_end:
                job_manager.set_progress(job_id, p, stage)
                if stop.wait(4):
                    break
                p = min(p + 1, progress_end - 1)

        ticker = threading.Thread(target=heartbeat, daemon=True)
        ticker.start()
        try:
            return fn()
        finally:
            stop.set()
            ticker.join(timeout=2)

    def _run_pipeline(self, job_id: str) -> None:
        started = time.time()
        job = job_manager.get_job(job_id)
        if not job:
            logger.error("Job %s not found", job_id)
            return

        video_path = job.get("video_path")
        if not video_path or not Path(video_path).exists():
            job_manager.update_job(
                job_id,
                status=JobStatus.FAILED.value,
                error="Upload file missing",
            )
            return

        audio_path: Path | None = None
        try:
            # FFmpeg
            job_manager.set_progress(job_id, 10, JobStage.AUDIO_EXTRACTION)
            self._emit("audio_extracted", job_id, {"stage": "starting"})
            audio_path = self.ffmpeg.extract_audio(video_path, job_id)
            job_manager.update_job(job_id, audio_path=str(audio_path))
            self._emit("audio_extracted", job_id, {"audio_path": str(audio_path)})
            job_manager.set_progress(job_id, 20, JobStage.AUDIO_EXTRACTION)

            # WhisperX
            job_manager.set_progress(job_id, 25, JobStage.TRANSCRIPTION)
            self._emit("transcription_started", job_id)
            segments = self._run_with_heartbeat(
                job_id,
                JobStage.TRANSCRIPTION,
                25,
                44,
                lambda: whisper_service.transcribe(str(audio_path)),
            )
            job_manager.update_job(job_id, transcript=segments)
            self._emit("transcription_completed", job_id, {"segments": len(segments)})
            webhook_service.trigger(
                "transcription_completed",
                job_id,
                JobStatus.PROCESSING.value,
                job["video"],
            )
            job_manager.set_progress(job_id, 45, JobStage.TRANSCRIPTION)

            # Context
            job_manager.set_progress(job_id, 50, JobStage.CONTEXT_ANALYSIS)
            context = self._run_with_heartbeat(
                job_id,
                JobStage.CONTEXT_ANALYSIS,
                50,
                54,
                lambda: get_context_service().analyze(segments),
            )
            job_manager.update_job(job_id, context=context)
            job_manager.set_progress(job_id, 55, JobStage.CONTEXT_ANALYSIS)

            probe = self.ffmpeg.probe(video_path)
            duration = self.ffmpeg.get_duration_seconds(probe)

            localized_all: dict[str, list[dict[str, Any]]] = {}
            output_srt: dict[str, str] = {}
            output_vtt: dict[str, str] = {}
            stem = Path(job["video"]).stem

            targets = job.get("target_languages") or ["es"]
            progress_per_lang = 35 / max(len(targets), 1)

            for idx, lang_code in enumerate(targets):
                # Localization
                job_manager.set_progress(
                    job_id,
                    int(55 + (idx * progress_per_lang)),
                    JobStage.LOCALIZATION,
                )
                self._emit("localization_started", job_id, {"language": lang_code})
                lang_start = int(55 + (idx * progress_per_lang))
                lang_end = int(55 + ((idx + 1) * progress_per_lang))
                localized = self._run_with_heartbeat(
                    job_id,
                    JobStage.LOCALIZATION,
                    lang_start,
                    max(lang_end, lang_start + 1),
                    lambda lc=lang_code: get_localization_service().localize(
                        segments, lc, context
                    ),
                )
                localized_all[lang_code] = localized
                self._emit("localization_completed", job_id, {"language": lang_code})
                webhook_service.trigger(
                    "localization_completed",
                    job_id,
                    JobStatus.PROCESSING.value,
                    job["video"],
                    extra={"language": lang_code},
                )

                # Subtitles
                job_manager.set_progress(job_id, int(75 + idx * 5), JobStage.SUBTITLE_GENERATION)
                srt_path = self.output_dir / f"{stem}_{lang_code}.srt"
                vtt_path = self.output_dir / f"{stem}_{lang_code}.vtt"
                subtitle_service.write_srt(localized, srt_path)
                subtitle_service.write_vtt(localized, vtt_path)
                output_srt[lang_code] = str(srt_path)
                output_vtt[lang_code] = str(vtt_path)
                self._emit(
                    "subtitle_generated",
                    job_id,
                    {"language": lang_code, "srt": str(srt_path), "vtt": str(vtt_path)},
                )
                webhook_service.trigger(
                    "subtitle_generated",
                    job_id,
                    JobStatus.PROCESSING.value,
                    job["video"],
                    output=str(srt_path),
                    extra={"language": lang_code, "vtt": str(vtt_path)},
                )

            primary_lang = targets[0]
            primary_segments = localized_all.get(primary_lang, segments)
            translation_name = get_language_name(primary_lang)

            # Analytics
            job_manager.set_progress(job_id, 92, JobStage.ANALYTICS)
            analytics = analytics_service.compute(
                segments=primary_segments,
                detected_language=context.get("language", "English"),
                translation_language=translation_name,
                duration_seconds=duration,
                processing_started_at=started,
            )
            job_manager.update_job(
                job_id,
                localized_segments=localized_all,
                output_srt=output_srt,
                output_vtt=output_vtt,
                analytics=analytics,
            )

            # Cleanup
            job_manager.set_progress(job_id, 96, JobStage.CLEANUP)
            self.cleanup.cleanup_job(
                job_id,
                audio_path=audio_path,
                remove_upload=False,
            )

            job_manager.update_job(
                job_id,
                status=JobStatus.COMPLETED.value,
                progress=100,
                stage=JobStage.DONE.value,
            )
            self._emit("processing_completed", job_id, {"analytics": analytics})
            webhook_service.trigger(
                "processing_completed",
                job_id,
                JobStatus.COMPLETED.value,
                job["video"],
                output=output_srt.get(primary_lang),
                extra={"analytics": analytics},
            )
            logger.info("Pipeline completed for job %s", job_id)

        except FFmpegError as exc:
            self._fail_job(job_id, str(exc))
        except Exception as exc:
            logger.exception("Pipeline failed for job %s", job_id)
            self._fail_job(job_id, str(exc))
        finally:
            if audio_path:
                try:
                    self.cleanup.delete_paths([audio_path])
                except Exception:
                    pass

    def _fail_job(self, job_id: str, error: str) -> None:
        job = job_manager.get_job(job_id)
        failed_stage = job.get("stage") if job else JobStage.LOCALIZATION.value
        job_manager.update_job(
            job_id,
            status=JobStatus.FAILED.value,
            error=error,
            stage=failed_stage,
        )
        self._emit("processing_completed", job_id, {"status": "failed", "error": error})


pipeline_service = PipelineService()
