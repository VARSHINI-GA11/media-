"""Flask API — thin routes; business logic lives in services."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

from ffmpeg_service import FFmpegError, get_ffmpeg_service
from job_manager import JobStatus, job_manager
from languages import LANGUAGE_NAMES
from notification_service import SSE_HEADERS, notification_service
from pipeline_service import pipeline_service
from webhook_service import webhook_service

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(BASE_DIR / "outputs")))
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(500 * 1024 * 1024)))

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_SIZE
CORS(app, resources={r"/api/*": {"origins": os.getenv("CORS_ORIGINS", "*")}})

ffmpeg_service = get_ffmpeg_service()


def _parse_languages(raw: str | None) -> list[str]:
    if not raw:
        return ["es"]
    return [code.strip().lower() for code in raw.split(",") if code.strip()]


@app.errorhandler(413)
def request_entity_too_large(_exc):
    return jsonify({"error": "File exceeds maximum upload size (500 MB)"}), 413


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "service": "subtitle-localization-api"})


@app.get("/api/languages")
def list_languages():
    return jsonify(
        {
            "languages": [
                {"code": code, "name": name}
                for code, name in sorted(LANGUAGE_NAMES.items(), key=lambda x: x[1])
            ]
        }
    )


@app.post("/api/upload")
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename"}), 400

    filename = secure_filename(file.filename)
    try:
        ffmpeg_service.validate_extension(filename)
    except FFmpegError as exc:
        return jsonify({"error": str(exc)}), 400

    languages = _parse_languages(request.form.get("languages"))
    job_id = job_manager.create_job(filename, target_languages=languages)
    save_path = UPLOAD_DIR / f"{job_id}_{filename}"
    file.save(save_path)

    job_manager.update_job(
        job_id,
        video_path=str(save_path),
        status=JobStatus.PROCESSING.value,
        progress=8,
    )
    notification_service.emit("uploaded", job_id=job_id, data={"video": filename})
    webhook_service.trigger(
        "upload_completed",
        job_id,
        JobStatus.PROCESSING.value,
        filename,
    )
    pipeline_service.start_processing(job_id)

    return jsonify(
        {
            "job_id": job_id,
            "video": filename,
            "message": "Upload successful — processing started",
            "target_languages": languages,
            "status": JobStatus.PROCESSING.value,
        }
    ), 201


@app.post("/api/jobs/<job_id>/process")
def process_job(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    if job["status"] == JobStatus.PROCESSING.value:
        return jsonify({"error": "Job already processing"}), 409
    if job["status"] == JobStatus.COMPLETED.value:
        return jsonify({"error": "Job already completed"}), 409

    job_manager.update_job(job_id, status=JobStatus.PROCESSING.value, progress=8, error=None)
    pipeline_service.start_processing(job_id)
    return jsonify({"job_id": job_id, "message": "Processing started"})


@app.get("/api/jobs")
def list_jobs():
    return jsonify({"jobs": job_manager.list_jobs()})


@app.get("/api/jobs/<job_id>")
def get_job(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify(job)


@app.get("/api/jobs/<job_id>/transcript")
def get_transcript(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify({"transcript": job.get("transcript", [])})


@app.get("/api/jobs/<job_id>/analytics")
def get_analytics(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    if not job.get("analytics"):
        return jsonify({"error": "Analytics not available yet"}), 404
    return jsonify(job["analytics"])


@app.get("/api/jobs/<job_id>/download/<lang>/<fmt>")
def download_subtitle(job_id: str, lang: str, fmt: str):
    job = job_manager.get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404

    fmt = fmt.lower()
    if fmt == "srt":
        path = (job.get("output_srt") or {}).get(lang)
        mimetype = "application/x-subrip"
    elif fmt == "vtt":
        path = (job.get("output_vtt") or {}).get(lang)
        mimetype = "text/vtt"
    else:
        return jsonify({"error": "Format must be srt or vtt"}), 400

    if not path or not Path(path).exists():
        return jsonify({"error": "Subtitle file not found"}), 404

    return send_file(path, mimetype=mimetype, as_attachment=True)


@app.get("/api/events")
def global_events():
    def generate():
        yield from notification_service.stream_events(job_id=None)

    return Response(generate(), headers=SSE_HEADERS)


@app.get("/api/jobs/<job_id>/events")
def job_events(job_id: str):
    if not job_manager.get_job(job_id):
        return jsonify({"error": "Job not found"}), 404

    def generate():
        yield from notification_service.stream_events(job_id=job_id)

    return Response(generate(), headers=SSE_HEADERS)


@app.get("/api/webhook")
def get_webhook_config():
    return jsonify({"url": webhook_service.url})


@app.put("/api/webhook")
def set_webhook_config():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "")
    webhook_service.configure(url)
    os.environ["WEBHOOK_URL"] = url
    return jsonify({"url": webhook_service.url, "message": "Webhook URL updated"})


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("PORT", os.getenv("FLASK_PORT", "5000")))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host=host, port=port, debug=debug, threaded=True)
