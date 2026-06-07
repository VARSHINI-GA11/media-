import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import toast from "react-hot-toast";
import AnalyticsPanel from "../components/AnalyticsPanel";
import { getJob, getAnalytics, getDownloadUrl } from "../services/api";
import { getLanguageLabel } from "../constants/languages";

export default function DownloadCenter() {
  const { jobId } = useParams();
  const [job, setJob] = useState(null);
  const [analytics, setAnalytics] = useState(null);

  useEffect(() => {
    if (!jobId) return;
    (async () => {
      try {
        const jobData = await getJob(jobId);
        setJob(jobData);
        if (jobData.analytics) {
          setAnalytics(jobData.analytics);
        } else {
          try {
            setAnalytics(await getAnalytics(jobId));
          } catch {
            /* pending */
          }
        }
      } catch {
        toast.error("Job not found");
      }
    })();
  }, [jobId]);

  const languages = job?.target_languages || Object.keys(job?.output_srt || {});

  const download = (lang, format) => {
    const url = getDownloadUrl(jobId, lang, format);
    window.open(url, "_blank");
    toast.success(`📥 Downloading ${format.toUpperCase()} (${getLanguageLabel(lang)})`);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <header>
        <h1 className="font-display text-3xl font-bold text-white">Download Center</h1>
        <p className="mt-2 text-slate-400">Export industry-standard SRT and WebVTT subtitle files.</p>
      </header>

      {job && (
        <div className="card space-y-4">
          <h2 className="font-display text-lg font-semibold">{job.video}</h2>
          <p className="text-sm text-slate-400">
            Job <span className="font-mono text-brand-400">{job.job_id}</span> · Status:{" "}
            <span className="capitalize text-slate-200">{job.status}</span>
          </p>

          {job.status !== "completed" && (
            <p className="rounded-lg bg-amber-950/40 px-4 py-3 text-sm text-amber-200">
              Processing may still be in progress. Refresh or return when status is completed.
            </p>
          )}

          <div className="space-y-4">
            {languages.map((lang) => (
              <div
                key={lang}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3"
              >
                <span className="font-medium text-white">{getLanguageLabel(lang)}</span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={job.status !== "completed"}
                    onClick={() => download(lang, "srt")}
                  >
                    Download SRT
                  </button>
                  <button
                    type="button"
                    className="btn-primary"
                    disabled={job.status !== "completed"}
                    onClick={() => download(lang, "vtt")}
                  >
                    Download VTT
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <AnalyticsPanel analytics={analytics} job={job} context={job?.context} />

      <div className="flex gap-3">
        <Link to={`/studio/${jobId}`} className="btn-secondary">
          Back to studio
        </Link>
        <Link to="/" className="btn-secondary">
          New upload
        </Link>
      </div>
    </div>
  );
}
