const STAGES = [
  { key: "upload", label: "Upload", threshold: 5 },
  { key: "audio_extraction", label: "Audio extraction", threshold: 20 },
  { key: "transcription", label: "Transcription", threshold: 45 },
  { key: "context_analysis", label: "Context analysis", threshold: 55 },
  { key: "localization", label: "Localization", threshold: 75 },
  { key: "subtitle_generation", label: "Subtitle export", threshold: 90 },
  { key: "done", label: "Complete", threshold: 100 },
];

const STAGE_INDEX = Object.fromEntries(STAGES.map((s, i) => [s.key, i]));

const STAGE_HINTS = {
  transcription:
    "WhisperX on CPU — often 2–10 min for a 1–3 min clip. Progress will tick slowly; this is normal.",
  context_analysis: "Gemini is analyzing topic, audience, and tone…",
  localization:
    "Gemini is translating subtitle batches. Each output language adds more time — use 1 language for fastest demos.",
};

function stageState(job, stage) {
  const progress = job?.progress ?? 0;
  const currentStage = job?.stage ?? "upload";
  const status = job?.status;
  const currentIdx = STAGE_INDEX[currentStage] ?? 0;
  const stageIdx = STAGE_INDEX[stage.key] ?? 0;

  if (status === "completed") {
    return { done: true, active: false, failed: false };
  }

  if (status === "failed") {
    const failedHere = stageIdx === currentIdx;
    const done = stageIdx < currentIdx;
    return { done, active: failedHere, failed: failedHere };
  }

  const done = progress >= stage.threshold && stageIdx < currentIdx;
  const active = currentStage === stage.key;
  return { done: done || (status === "processing" && active), active, failed: false };
}

export default function NotificationPanel({ job, events = [] }) {
  const progress = job?.progress ?? 0;
  const status = job?.status;

  const barColor =
    status === "failed"
      ? "from-red-600 to-red-400"
      : status === "completed"
        ? "from-emerald-600 to-emerald-400"
        : "from-brand-600 to-brand-400";

  return (
    <div className="card space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-display text-lg font-semibold text-white">Processing</h3>
        <span
          className={`text-sm font-medium ${
            status === "failed"
              ? "text-red-400"
              : status === "completed"
                ? "text-emerald-400"
                : "text-brand-400"
          }`}
        >
          {status === "failed" ? `Failed · ${progress}%` : status === "completed" ? "100%" : `${progress}%`}
        </span>
      </div>

      {status === "processing" && STAGE_HINTS[job?.stage] && (
        <p className="rounded-xl border border-brand-900/40 bg-brand-950/30 px-4 py-3 text-sm text-brand-200/90">
          {STAGE_HINTS[job.stage]}
        </p>
      )}

      <div className="h-2 overflow-hidden rounded-full bg-slate-800">
        <div
          className={`h-full rounded-full bg-gradient-to-r transition-all duration-500 ${barColor}`}
          style={{ width: `${status === "completed" ? 100 : progress}%` }}
        />
      </div>

      {status === "failed" && job?.error && (
        <div className="rounded-xl border border-red-900/50 bg-red-950/40 px-4 py-3 text-sm text-red-200">
          <p className="font-medium text-red-300">Processing failed</p>
          <p className="mt-1 text-red-200/90">{job.error}</p>
        </div>
      )}

      {status === "completed" && (
        <p className="text-sm text-emerald-400">All steps finished — subtitles ready to download.</p>
      )}

      <ol className="space-y-2">
        {STAGES.map((stage) => {
          const { done, active, failed } = stageState(job, stage);
          return (
            <li
              key={stage.key}
              className={`flex items-center gap-3 text-sm ${
                failed
                  ? "text-red-300"
                  : active
                    ? "text-brand-300"
                    : done
                      ? "text-slate-300"
                      : "text-slate-600"
              }`}
            >
              <span
                className={`flex h-6 w-6 items-center justify-center rounded-full text-xs ${
                  failed
                    ? "bg-red-600/30 text-red-300"
                    : done
                      ? "bg-brand-600/30 text-brand-300"
                      : "bg-slate-800"
                }`}
              >
                {failed ? "✕" : done ? "✓" : "·"}
              </span>
              {stage.label}
            </li>
          );
        })}
      </ol>

      {events.length > 0 && (
        <div className="max-h-32 overflow-y-auto rounded-xl bg-slate-950/60 p-3">
          <p className="mb-2 text-xs font-medium text-slate-500">Recent events</p>
          <ul className="space-y-1 text-xs text-slate-400">
            {[...events]
              .filter((ev) => ev.event && ev.event !== "connected")
              .reverse()
              .slice(0, 8)
              .map((ev, i) => (
                <li key={i}>
                  <span className="text-brand-400">{ev.event}</span>
                  {ev.data?.language && ` (${ev.data.language})`}
                </li>
              ))}
          </ul>
        </div>
      )}
    </div>
  );
}
