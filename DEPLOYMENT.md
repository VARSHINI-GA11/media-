# Deployment Guide — Company Demo

This project uses a **split deployment** (industry standard for AI/media apps):

| Part | Platform | Why |
|------|----------|-----|
| **Frontend** (React) | **Vercel** | Fast CDN, free tier, perfect for static/Vite apps |
| **Backend** (Flask + FFmpeg + WhisperX) | **Render** (Docker) | Long jobs, FFmpeg, ML models — **not supported on Vercel serverless** |

> **Vercel alone cannot run this backend.** Video processing, WhisperX, and 100MB+ uploads need a full server (Render/Railway/Fly.io).

---

## Part 1 — Deploy backend (Render)

1. Push this repo to **GitHub** (do not commit `backend/.env` — it is gitignored).

2. Go to [render.com](https://render.com) → **New** → **Blueprint** → connect your repo.

3. Render reads `render.yaml` and creates the `subtitle-localization-api` service.

4. In Render dashboard → **Environment** → add:
   - `GEMINI_API_KEY` = your Google AI key
   - `CORS_ORIGINS` = `https://your-app.vercel.app` (or `*` for quick demo)

5. Wait for deploy (~10–20 min first build — installs PyTorch + WhisperX).

6. Copy your API URL, e.g. `https://subtitle-localization-api.onrender.com`

7. Test: `https://YOUR-API.onrender.com/api/health` → `{"status":"ok"}`

**Note:** Free tier sleeps after inactivity; first request may take ~30s to wake.

---

## Part 2 — Deploy frontend (Vercel)

1. Go to [vercel.com](https://vercel.com) → **Add New Project** → import the same GitHub repo.

2. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`

3. **Environment variables** (Vercel → Settings → Environment Variables):

   | Name | Value |
   |------|--------|
   | `VITE_API_URL` | `https://subtitle-localization-api.onrender.com` (your Render URL, no trailing slash) |

4. Deploy. Open your Vercel URL (e.g. `https://media-subtitle-localization.vercel.app`).

5. Update Render `CORS_ORIGINS` to your exact Vercel URL if you did not use `*`.

---

## Part 3 — Local demo (before cloud)

**Terminal 1 — Backend:**
```powershell
cd backend
.\.venv\Scripts\activate
pip install -r requirements.txt
# Ensure .env has GEMINI_API_KEY
python app.py
```

**Terminal 2 — Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## Company demo checklist

- [ ] Backend health URL returns `ok`
- [ ] Frontend shows **ONLINE** / loads without console CORS errors
- [ ] Upload a **short** clip (30–60s) for faster WhisperX on CPU
- [ ] Target language selected (e.g. Spanish)
- [ ] Progress moves past 5% → transcription → localization
- [ ] Download SRT/VTT from Download Center

**Demo tip:** Use a 30–60 second MP4. CPU transcription can take several minutes on cloud free/starter tiers.

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `ERR_CONNECTION_REFUSED` on :5000 | Start backend locally or set `VITE_API_URL` to Render URL on Vercel |
| CORS errors | Set `CORS_ORIGINS` on Render to your Vercel domain |
| Stuck at 5% | Backend not running or upload did not start pipeline — restart backend |
| `ffmpeg not found` | Only on broken Docker build — Render Dockerfile installs FFmpeg |
| WhisperX OOM | Use shorter video or upgrade Render plan (more RAM) |
| Render build timeout | Re-deploy; first ML build is slow |

---

## Optional: deploy with Docker locally

```powershell
cd backend
docker build -t subtitle-api .
docker run -p 5000:5000 -e GEMINI_API_KEY=your_key subtitle-api
```
