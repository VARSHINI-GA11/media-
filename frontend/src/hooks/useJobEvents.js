import { useEffect, useRef } from "react";
import toast from "react-hot-toast";
import { createJobEventSource } from "../services/api";

const EVENT_MESSAGES = {
  uploaded: { icon: "✅", text: "Upload successful" },
  audio_extracted: { icon: "⏳", text: "Extracting audio" },
  transcription_started: { icon: "⏳", text: "Generating transcript" },
  transcription_completed: { icon: "✅", text: "Transcript ready" },
  localization_started: { icon: "⏳", text: "Localizing subtitles" },
  localization_completed: { icon: "✅", text: "Localization complete" },
  subtitle_generated: { icon: "✅", text: "Subtitles generated" },
  processing_completed: { icon: "📥", text: "Download ready" },
  connected: null,
};

export function useJobEvents(jobId, { onEvent, enabled = true } = {}) {
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    if (!jobId || !enabled) return undefined;

    const source = createJobEventSource(jobId);

    const handlePayload = (eventName, raw) => {
      try {
        const payload = JSON.parse(raw.data);
        const meta = EVENT_MESSAGES[eventName];
        if (meta) {
          toast(`${meta.icon} ${meta.text}`, { id: `${jobId}-${eventName}` });
        }
        onEventRef.current?.(eventName, payload);
      } catch {
        /* ignore parse errors */
      }
    };

    Object.keys(EVENT_MESSAGES).forEach((name) => {
      source.addEventListener(name, (e) => handlePayload(name, e));
    });

    source.onmessage = (e) => {
      try {
        const payload = JSON.parse(e.data);
        if (payload.event) handlePayload(payload.event, e);
      } catch {
        /* ignore */
      }
    };

    source.onerror = () => {
      source.close();
    };

    return () => source.close();
  }, [jobId, enabled]);
}
