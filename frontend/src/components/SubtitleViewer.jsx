export default function SubtitleViewer({
  segments,
  activeIndex,
  onSelect,
  editable = false,
  onEdit,
}) {
  if (!segments?.length) {
    return (
      <div className="card flex h-64 items-center justify-center">
        <p className="text-sm text-slate-500">No subtitles yet</p>
      </div>
    );
  }

  const formatTime = (s) => {
    const m = Math.floor(s / 60);
    const sec = Math.floor(s % 60);
    const ms = Math.floor((s % 1) * 1000);
    return `${m}:${String(sec).padStart(2, "0")}.${String(ms).padStart(3, "0")}`;
  };

  return (
    <div className="card max-h-[420px] overflow-y-auto p-0">
      <ul className="divide-y divide-slate-800">
        {segments.map((seg, i) => (
          <li
            key={`${seg.start}-${i}`}
            className={`cursor-pointer px-4 py-3 transition hover:bg-slate-800/50 ${
              activeIndex === i ? "bg-brand-950/40 ring-1 ring-inset ring-brand-600/40" : ""
            }`}
            onClick={() => onSelect?.(i, seg)}
          >
            <div className="mb-1 font-mono text-xs text-brand-400">
              {formatTime(seg.start)} → {formatTime(seg.end)}
            </div>
            {editable ? (
              <textarea
                className="w-full resize-none rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-brand-500 focus:outline-none"
                rows={2}
                value={seg.text}
                onChange={(e) => onEdit?.(i, e.target.value)}
                onClick={(e) => e.stopPropagation()}
              />
            ) : (
              <p className="text-sm leading-relaxed text-slate-200">{seg.text}</p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
