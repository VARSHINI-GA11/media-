import { useMemo, useState } from "react";
import { LANGUAGE_CODES, LANGUAGES } from "../constants/languages";

export default function LanguageSelector({ selected, onChange, multiple = true }) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return LANGUAGES;
    return LANGUAGES.filter(
      (lang) =>
        lang.label.toLowerCase().includes(q) || lang.code.toLowerCase().includes(q)
    );
  }, [query]);

  const toggle = (code) => {
    if (multiple) {
      if (selected.includes(code)) {
        onChange(selected.filter((c) => c !== code));
      } else {
        onChange([...selected, code]);
      }
    } else {
      onChange([code]);
    }
  };

  const selectAll = () => onChange([...LANGUAGE_CODES]);
  const clearAll = () => onChange([]);

  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-400">
        Source language is detected automatically from your video (e.g. Tamil, Hindi, English).
        Choose the languages you want for subtitles below — Tamil → English works: select{" "}
        <strong className="text-slate-300">English</strong>.
      </p>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <label className="text-sm font-medium text-slate-300">
          Output / target languages ({selected.length} selected)
        </label>
        {multiple && (
          <div className="flex gap-2">
            <button type="button" className="text-xs text-brand-400 hover:text-brand-300" onClick={selectAll}>
              Select all
            </button>
            <span className="text-slate-600">|</span>
            <button type="button" className="text-xs text-slate-400 hover:text-slate-200" onClick={clearAll}>
              Clear
            </button>
          </div>
        )}
      </div>

      <input
        type="search"
        placeholder="Search languages…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-brand-500 focus:outline-none"
      />

      <div className="max-h-56 overflow-y-auto rounded-xl border border-slate-800 bg-slate-950/50 p-3">
        <div className="flex flex-wrap gap-2">
          {filtered.map((lang) => {
            const active = selected.includes(lang.code);
            return (
              <button
                key={lang.code}
                type="button"
                onClick={() => toggle(lang.code)}
                title={lang.code}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                  active
                    ? "bg-brand-600 text-white ring-2 ring-brand-400/50"
                    : "bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-slate-200"
                }`}
              >
                {lang.label}
              </button>
            );
          })}
        </div>
        {filtered.length === 0 && (
          <p className="py-4 text-center text-sm text-slate-500">No languages match your search</p>
        )}
      </div>
    </div>
  );
}
