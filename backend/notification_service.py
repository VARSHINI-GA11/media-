"""Server-Sent Events (SSE) notification hub for real-time job updates."""

from __future__ import annotations

import json
import logging
import queue
import threading
from typing import Any, Generator

logger = logging.getLogger(__name__)

SSE_HEADERS = {
    "Content-Type": "text/event-stream",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


class NotificationService:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[queue.Queue[dict[str, Any]]]] = {}
        self._global_subscribers: list[queue.Queue[dict[str, Any]]] = []
        self._lock = threading.RLock()

    def subscribe(self, job_id: str | None = None) -> queue.Queue[dict[str, Any]]:
        q: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=256)
        with self._lock:
            if job_id:
                self._subscribers.setdefault(job_id, []).append(q)
            else:
                self._global_subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue[dict[str, Any]], job_id: str | None = None) -> None:
        with self._lock:
            if job_id and job_id in self._subscribers:
                subs = self._subscribers[job_id]
                if q in subs:
                    subs.remove(q)
                if not subs:
                    del self._subscribers[job_id]
            elif q in self._global_subscribers:
                self._global_subscribers.remove(q)

    def emit(self, event: str, job_id: str | None = None, data: dict[str, Any] | None = None) -> None:
        payload = {"event": event, "job_id": job_id, "data": data or {}}
        logger.info("SSE event: %s job=%s", event, job_id)
        with self._lock:
            targets: list[queue.Queue[dict[str, Any]]] = list(self._global_subscribers)
            if job_id and job_id in self._subscribers:
                targets.extend(self._subscribers[job_id])
        for q in targets:
            try:
                q.put_nowait(payload)
            except queue.Full:
                logger.warning("Dropped SSE event %s — subscriber queue full", event)

    def stream_events(
        self, job_id: str | None = None, heartbeat_seconds: int = 15
    ) -> Generator[str, None, None]:
        q = self.subscribe(job_id)
        try:
            yield self._format_sse("connected", {"job_id": job_id})
            while True:
                try:
                    message = q.get(timeout=heartbeat_seconds)
                    yield self._format_sse(message["event"], message)
                except queue.Empty:
                    yield ": heartbeat\n\n"
        finally:
            self.unsubscribe(q, job_id)

    @staticmethod
    def _format_sse(event: str, data: dict[str, Any]) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"


notification_service = NotificationService()
