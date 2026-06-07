"""Outbound webhook dispatcher for pipeline lifecycle events."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any

import requests

logger = logging.getLogger(__name__)

WEBHOOK_EVENTS = frozenset(
    {
        "upload_completed",
        "transcription_completed",
        "localization_completed",
        "subtitle_generated",
        "processing_completed",
    }
)


class WebhookService:
    def __init__(self) -> None:
        self._url = os.getenv("WEBHOOK_URL", "").strip()
        self._secret = os.getenv("WEBHOOK_SECRET", "").strip()
        self._timeout = int(os.getenv("WEBHOOK_TIMEOUT_SECONDS", "10"))

    def configure(self, url: str | None = None) -> None:
        if url is not None:
            self._url = url.strip()

    @property
    def url(self) -> str:
        return self._url

    def trigger(
        self,
        event: str,
        job_id: str,
        status: str,
        file_name: str,
        output: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> bool:
        if event not in WEBHOOK_EVENTS:
            logger.warning("Ignoring unknown webhook event: %s", event)
            return False
        if not self._url:
            logger.debug("Webhook URL not configured; skipping %s", event)
            return False

        payload = {
            "event": event,
            "job_id": job_id,
            "status": status,
            "file_name": file_name,
            "output": output,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if extra:
            payload.update(extra)

        headers = {"Content-Type": "application/json"}
        if self._secret:
            headers["X-Webhook-Secret"] = self._secret

        try:
            response = requests.post(
                self._url,
                json=payload,
                headers=headers,
                timeout=self._timeout,
            )
            response.raise_for_status()
            logger.info("Webhook %s delivered for job %s", event, job_id)
            return True
        except requests.RequestException as exc:
            logger.error("Webhook %s failed for job %s: %s", event, job_id, exc)
            return False


webhook_service = WebhookService()
