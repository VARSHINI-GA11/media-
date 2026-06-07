import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import UploadBox from "../components/UploadBox";
import LanguageSelector from "../components/LanguageSelector";
import NotificationPanel from "../components/NotificationPanel";
import { uploadFile, startProcessing, getJob } from "../services/api";
import { useJobEvents } from "../hooks/useJobEvents";

export default function UploadPage() {
  const navigate = useNavigate();
  const [file, setFile] = useState(null);
  const [languages, setLanguages] = useState(["es"]);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [job, setJob] = useState(null);
  const [events, setEvents] = useState([]);
  const [busy, setBusy] = useState(false);

  useJobEvents(job?.job_id, {
    enabled: !!job?.job_id,
    onEvent: async (eventName, payload) => {
      setEvents((prev) => [...prev, { event: eventName, ...payload }]);
      const id = payload?.job_id;
      if (id) {
        try {
          const updated = await getJob(id);
          setJob(updated);
          if (updated.status === "failed" && updated.error) {
            toast.error(updated.error);
          }
        } catch {
          /* ignore */
        }
      }
      if (eventName === "processing_completed" && payload?.job_id) {
        navigate(`/studio/${payload.job_id}`);
      }
    },
  });

  const handleUpload = async () => {
    if (!file) {
      toast.error("Select a file first");
      return;
    }
    if (!languages.length) {
      toast.error("Select at least one target language");
      return;
    }

    setBusy(true);
    setUploadProgress(0);
    try {
      uploadFile.onProgress = setUploadProgress;
      const result = await uploadFile(file, languages);
      toast.success("✅ Upload successful");
      setJob({
        job_id: result.job_id,
        video: result.video,
        status: result.status || "processing",
        progress: 8,
        stage: "audio_extraction",
        target_languages: result.target_languages,
      });
      sessionStorage.setItem(`video_${result.job_id}`, URL.createObjectURL(file));
    } catch (err) {
      toast.error(err.response?.data?.error || "Upload failed");
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!job?.job_id) return undefined;
    if (job.status === "completed" || job.status === "failed") return undefined;

    const poll = setInterval(async () => {
      try {
        const updated = await getJob(job.job_id);
        setJob(updated);
        if (updated.status === "failed" && updated.error) {
          toast.error(updated.error);
        }
      } catch {
        /* ignore */
      }
    }, 2000);
    return () => clearInterval(poll);
  }, [job?.job_id, job?.status]);

  const handleProcess = async () => {
    if (!job?.job_id) return;
    setBusy(true);
    try {
      await startProcessing(job.job_id);
      toast("⏳ Processing started", { icon: "⏳" });
      setJob((j) => ({ ...j, status: "processing", progress: 10 }));
    } catch (err) {
      toast.error(err.response?.data?.error || "Failed to start processing");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <header>
        <h1 className="font-display text-3xl font-bold tracking-tight text-white">
          Upload Dashboard
        </h1>
        <p className="mt-2 text-slate-400">
          Upload media, choose languages, and start context-aware subtitle localization.
        </p>
      </header>

      <UploadBox onFileSelect={setFile} disabled={busy} />

      {file && (
        <div className="card flex items-center justify-between gap-4">
          <div>
            <p className="font-medium text-white">{file.name}</p>
            <p className="text-sm text-slate-500">
              {(file.size / (1024 * 1024)).toFixed(2)} MB
            </p>
          </div>
          {!job && (
            <button type="button" className="btn-primary" disabled={busy} onClick={handleUpload}>
              Upload
            </button>
          )}
        </div>
      )}

      {uploadProgress > 0 && uploadProgress < 100 && !job && (
        <div className="card">
          <p className="mb-2 text-sm text-slate-400">Uploading… {uploadProgress}%</p>
          <div className="h-2 rounded-full bg-slate-800">
            <div
              className="h-full rounded-full bg-brand-500 transition-all"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
        </div>
      )}

      <LanguageSelector selected={languages} onChange={setLanguages} />

      {job && job.status !== "processing" && job.status !== "completed" && (
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            className="btn-primary"
            disabled={busy || job.status === "processing"}
            onClick={handleProcess}
          >
            {job.status === "failed" ? "Retry processing" : "Start processing"}
          </button>
          <button
            type="button"
            className="btn-secondary"
            onClick={() => navigate(`/studio/${job.job_id}`)}
          >
            Open studio
          </button>
        </div>
      )}

      {job?.status === "processing" && (
        <button
          type="button"
          className="btn-secondary"
          onClick={() => navigate(`/studio/${job.job_id}`)}
        >
          Open studio
        </button>
      )}

      {job?.status === "failed" && job.error && (
        <div className="card border-red-900/50 bg-red-950/30 text-sm text-red-300">
          Processing failed: {job.error}
        </div>
      )}

      {job && <NotificationPanel job={job} events={events} />}
    </div>
  );
}
