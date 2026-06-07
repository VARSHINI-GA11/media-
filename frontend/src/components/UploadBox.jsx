import { useCallback, useState } from "react";

const ALLOWED = [".mp4", ".mkv", ".mov", ".avi", ".wav", ".mp3", ".aac"];
const MAX_MB = 500;

export default function UploadBox({ onFileSelect, disabled }) {
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState("");

  const validate = (file) => {
    const ext = "." + file.name.split(".").pop()?.toLowerCase();
    if (!ALLOWED.includes(ext)) {
      return `Unsupported format. Allowed: ${ALLOWED.join(", ")}`;
    }
    if (file.size > MAX_MB * 1024 * 1024) {
      return `File exceeds ${MAX_MB} MB limit`;
    }
    return null;
  };

  const handleFile = useCallback(
    (file) => {
      const err = validate(file);
      if (err) {
        setError(err);
        return;
      }
      setError("");
      onFileSelect(file);
    },
    [onFileSelect]
  );

  const onDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    if (disabled) return;
    const file = e.dataTransfer.files?.[0];
    if (file) handleFile(file);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        if (!disabled) setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
      className={`card border-dashed transition ${
        dragOver ? "border-brand-500 bg-brand-950/30" : "border-slate-700"
      } ${disabled ? "opacity-60" : ""}`}
    >
      <div className="flex flex-col items-center gap-4 py-8 text-center">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-brand-600/20 text-3xl">
          🎬
        </div>
        <div>
          <p className="font-display text-lg font-semibold text-white">
            Drag & drop your media file
          </p>
          <p className="mt-1 text-sm text-slate-400">
            MP4, MKV, MOV, AVI, WAV, MP3, AAC — up to {MAX_MB} MB
          </p>
        </div>
        <label className="btn-primary cursor-pointer">
          Browse files
          <input
            type="file"
            className="hidden"
            accept={ALLOWED.join(",")}
            disabled={disabled}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) handleFile(file);
            }}
          />
        </label>
        {error && <p className="text-sm text-red-400">{error}</p>}
      </div>
    </div>
  );
}
