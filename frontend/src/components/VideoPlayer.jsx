import { useEffect, useRef } from "react";

export default function VideoPlayer({ src, currentTime, onTimeUpdate }) {
  const videoRef = useRef(null);

  useEffect(() => {
    const video = videoRef.current;
    if (!video || currentTime == null) return;
    if (Math.abs(video.currentTime - currentTime) > 0.3) {
      video.currentTime = currentTime;
    }
  }, [currentTime]);

  if (!src) {
    return (
      <div className="card flex aspect-video items-center justify-center bg-slate-950/50">
        <p className="text-sm text-slate-500">No video preview available</p>
      </div>
    );
  }

  return (
    <div className="card overflow-hidden p-0">
      <video
        ref={videoRef}
        src={src}
        controls
        className="aspect-video w-full bg-black"
        onTimeUpdate={(e) => onTimeUpdate?.(e.target.currentTime)}
      />
    </div>
  );
}
