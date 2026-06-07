# AI-Powered Context-Aware Subtitle Localization System

Production-style full-stack platform for video upload, WhisperX transcription, Gemini-powered context-aware localization, SSE notifications, webhooks, analytics, and SRT/VTT export.

## Deploy for company demo

| Component | Platform |
|-----------|----------|
| Frontend | **Vercel** |
| Backend | **Render** (Docker) |

**Full step-by-step:** see [DEPLOYMENT.md](./DEPLOYMENT.md)

Quick local run:
```powershell
.\scripts\start-backend.ps1   # terminal 1
.\scripts\start-frontend.ps1  # terminal 2
```

**Cloud deploy:**
- **[BEGINNER-AWS-GUIDE.md](./BEGINNER-AWS-GUIDE.md)** — AWS step-by-step (start here if new to AWS/Docker)
- [DEPLOYMENT-AWS.md](./DEPLOYMENT-AWS.md) — AWS reference (ECR, ECS, Amplify)
- [DEPLOYMENT.md](./DEPLOYMENT.md) — Vercel + Render (easier alternative)

## Architecture

```text
Upload → FFmpeg → WhisperX → Context (Gemini) → Localization (Gemini, batched) → SRT/VTT → Analytics → Webhooks → Cleanup
```

Business logic lives in `backend/*_service.py`. `app.py` only exposes HTTP routes.

## Prerequisites

- Python 3.10+
- [FFmpeg](https://ffmpeg.org/download.html) (`ffmpeg` and `ffprobe` on PATH)
- Google Gemini API key
- GPU optional (WhisperX runs on CPU with `WHISPER_DEVICE=cpu`)

## Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env
# Edit .env and set GEMINI_API_KEY
python app.py
```

API base URL: `http://localhost:5000`

## API documentation

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/upload` | Upload video/audio (`file`, optional `languages=es,fr`) |
| POST | `/api/jobs/<job_id>/process` | Start processing pipeline |
| GET | `/api/jobs` | List all jobs |
| GET | `/api/jobs/<job_id>` | Job status and metadata |
| GET | `/api/jobs/<job_id>/transcript` | Timestamped transcript segments |
| GET | `/api/jobs/<job_id>/analytics` | Processing analytics |
| GET | `/api/jobs/<job_id>/download/<lang>/<fmt>` | Download `srt` or `vtt` |
| GET | `/api/events` | Global SSE stream |
| GET | `/api/jobs/<job_id>/events` | Job-scoped SSE stream |
| GET/PUT | `/api/webhook` | Read/update webhook URL |

### Upload example

```bash
curl -X POST http://localhost:5000/api/upload \
  -F "file=@sample.mp4" \
  -F "languages=es"
```

### Start processing

```bash
curl -X POST http://localhost:5000/api/jobs/<job_id>/process
```

### SSE events

`uploaded`, `audio_extracted`, `transcription_started`, `transcription_completed`, `localization_started`, `localization_completed`, `subtitle_generated`, `processing_completed`

## Folder structure

```text
media-subtitle-localization/
├── backend/
│   ├── uploads/
│   ├── outputs/
│   ├── temp/
│   ├── app.py
│   ├── pipeline_service.py
│   ├── job_manager.py
│   ├── ffmpeg_service.py
│   ├── whisper_service.py
│   ├── subtitle_service.py
│   ├── localization_service.py
│   ├── context_service.py
│   ├── chunking_service.py
│   ├── analytics_service.py
│   ├── cleanup_service.py
│   ├── notification_service.py
│   ├── webhook_service.py
│   ├── requirements.txt
│   └── .env.example
└── README.md
```

## Security

- Allowed extensions: `mp4`, `mkv`, `mov`, `avi`, `wav`, `mp3`, `aac`
- Max upload size: 500 MB (configurable via `MAX_UPLOAD_SIZE`)
- Store secrets in `.env` only

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to the Flask backend on port 5000.

### Pages

| Route | Page |
|-------|------|
| `/` | Upload dashboard — drag & drop, languages, start processing |
| `/studio/:jobId` | Localization studio — video preview, subtitle editor, analytics |
| `/download/:jobId` | Download center — SRT/VTT export |

### Stack

React, Vite, TailwindCSS, Axios, React HoAt Toast, React Router
