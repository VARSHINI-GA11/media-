export default function AnalyticsPanel({ analytics, job, context }) {
  if (!analytics && !job) {
    return (
      <div className="card">
        <p className="text-sm text-slate-500">Analytics will appear after processing</p>
      </div>
    );
  }

  const items = analytics
    ? [
        { label: "Duration", value: `${analytics.duration_seconds}s` },
        { label: "Subtitles", value: analytics.subtitle_count },
        { label: "Source language", value: analytics.detected_language },
        { label: "Translation", value: analytics.translation_language },
        { label: "Processing time", value: `${analytics.processing_time}s` },
        { label: "Word count", value: analytics.words },
        { label: "Avg caption length", value: `${analytics.average_caption_length} chars` },
      ]
    : [];

  return (
    <div className="card space-y-4">
      <h3 className="font-display text-lg font-semibold text-white">Analytics</h3>
      {job && (
        <div className="rounded-xl bg-slate-950/60 p-3 text-xs text-slate-400">
          <p>
            Job <span className="font-mono text-brand-400">{job.job_id}</span>
          </p>
          <p className="mt-1">
            Status: <span className="text-slate-200">{job.status}</span> · {job.progress}%
          </p>
          <p className="mt-1">Stage: {job.stage}</p>
        </div>
      )}
      {context && (
        <div className="grid grid-cols-2 gap-2 text-sm">
          <span className="rounded-lg bg-slate-800 px-2 py-1 text-slate-300">
            Topic: {context.topic}
          </span>
          <span className="rounded-lg bg-slate-800 px-2 py-1 text-slate-300">
            Audience: {context.audience}
          </span>
          <span className="rounded-lg bg-slate-800 px-2 py-1 text-slate-300">
            Tone: {context.tone}
          </span>
          <span className="rounded-lg bg-slate-800 px-2 py-1 text-slate-300">
            Language: {context.language}
          </span>
        </div>
      )}
      {items.length > 0 && (
        <dl className="grid grid-cols-2 gap-3">
          {items.map((item) => (
            <div key={item.label} className="rounded-xl bg-slate-950/50 px-3 py-2">
              <dt className="text-xs text-slate-500">{item.label}</dt>
              <dd className="mt-0.5 font-semibold text-slate-100">{item.value}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}
