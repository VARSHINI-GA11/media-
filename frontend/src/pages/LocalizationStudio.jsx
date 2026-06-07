import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import toast from "react-hot-toast";
import VideoPlayer from "../components/VideoPlayer";
import SubtitleViewer from "../components/SubtitleViewer";
import AnalyticsPanel from "../components/AnalyticsPanel";
import NotificationPanel from "../components/NotificationPanel";
import { getJob, getTranscript, getAnalytics, startProcessing } from "../services/api";
import { getLanguageLabel } from "../constants/languages";
import { useJobEvents } from "../hooks/useJobEvents";

export default function LocalizationStudio() {
  const { jobId } = useParams();
  const [job, setJob] = useState(null);
  const [segments, setSegments] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [events, setEvents] = useState([]);
  const [activeIndex, setActiveIndex] = useState(0);
  const [lang, setLang] = useState("es");
  const [videoUrl, setVideoUrl] = useState(null);

  const refresh = useCallback(async () => {
    if (!jobId) return;
    try {
      const jobData = await getJob(jobId);
      setJob(jobData);
      setLang((jobData.target_languages || ["es"])[0]);

      if (jobData.transcript?.length) {
        setSegments(jobData.transcript);
      } else {
        try {
          const transcript = await getTranscript(jobId);
          setSegments(transcript);
        } catch {
          /* not ready */
        }
      }

      const localized = jobData.localized_segments?.[lang];
      if (localized?.length) setSegments(localized);

      if (jobData.analytics) {
        setAnalytics(jobData.analytics);
      } else if (jobData.status === "completed") {
        try {
          const a = await getAnalytics(jobId);
          setAnalytics(a);
        } catch {
          /* optional */
        }
      }
    } catch {
      toast.error("Failed to load job");
    }
  }, [jobId, lang]);

  useEffect(() => {
    refresh();
    const stored = sessionStorage.getItem(`video_${jobId}`);
    if (stored) setVideoUrl(stored);
    const interval = setInterval(refresh, 4000);
    return () => clearInterval(interval);
  }, [refresh, jobId]);

  useEffect(() => {
    if (!job?.localized_segments) return;
    const localized = job.localized_segments[lang];
    if (localized?.length) setSegments(localized);
  }, [job, lang]);

  useJobEvents(jobId, {
    onEvent: (eventName, payload) => {
      setEvents((prev) => [...prev, { event: eventName, ...payload }]);
      if (
        eventName === "transcription_completed" ||
        eventName === "localization_completed" ||
        eventName === "processing_completed"
      ) {
        refresh();
      }
    },
  });

  const handleEdit = (index, text) => {
    setSegments((prev) =>
      prev.map((s, i) => (i === index ? { ...s, text } : s))
    );
  };

  const activeSeg = segments[activeIndex];

  return (
    <div className="space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-bold text-white">Localization Studio</h1>
          <p className="mt-1 text-slate-400">
            Preview, edit, and review subtitles with context analytics.
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/" className="btn-secondary">
            Upload
          </Link>
          <Link to={`/download/${jobId}`} className="btn-primary">
            Download center
          </Link>
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <VideoPlayer
            src={videoUrl}
            currentTime={activeSeg?.start}
            onTimeUpdate={() => {}}
          />

          {job?.target_languages?.length > 1 && (
            <div className="flex flex-wrap gap-2">
              {job.target_languages.map((code) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => setLang(code)}
                  className={`rounded-lg px-3 py-1 text-sm font-medium ${
                    lang === code ? "bg-brand-600 text-white" : "bg-slate-800 text-slate-400"
                  }`}
                >
                  {getLanguageLabel(code)}
                </button>
              ))}
            </div>
          )}

          <div>
            <h2 className="mb-3 font-display text-lg font-semibold">Subtitle editor</h2>
            <SubtitleViewer
              segments={segments}
              activeIndex={activeIndex}
              onSelect={(i) => setActiveIndex(i)}
              editable={job?.status === "completed"}
              onEdit={handleEdit}
            />
          </div>
        </div>

        <div className="space-y-6">
          {job?.status === "failed" && (
            <div className="card border-red-900/50 bg-red-950/30 space-y-3">
              <p className="font-medium text-red-300">Job did not complete</p>
              <p className="text-sm text-red-200/90">
                {job.error || "Processing stopped during localization. Check GEMINI_API_KEY and try again."}
              </p>
              <button
                type="button"
                className="btn-primary"
                onClick={async () => {
                  try {
                    await startProcessing(jobId);
                    toast("Retrying processing…");
                    refresh();
                  } catch (err) {
                    toast.error(err.response?.data?.error || "Could not restart");
                  }
                }}
              >
                Retry processing
              </button>
            </div>
          )}
          <NotificationPanel job={job} events={events} />
          <AnalyticsPanel analytics={analytics} job={job} context={job?.context} />
        </div>
      </div>
    </div>
  );
}
