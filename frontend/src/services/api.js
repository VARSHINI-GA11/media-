import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "";

const client = axios.create({
  baseURL: API_BASE,
  timeout: 600000,
});

export async function healthCheck() {
  const { data } = await client.get("/api/health");
  return data;
}

export async function uploadFile(file, languages) {
  const form = new FormData();
  form.append("file", file);
  if (languages?.length) {
    form.append("languages", languages.join(","));
  }
  const { data } = await client.post("/api/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (event.total) {
        const percent = Math.round((event.loaded * 100) / event.total);
        uploadFile.onProgress?.(percent);
      }
    },
  });
  return data;
}

export async function startProcessing(jobId) {
  const { data } = await client.post(`/api/jobs/${jobId}/process`);
  return data;
}

export async function getJob(jobId) {
  const { data } = await client.get(`/api/jobs/${jobId}`);
  return data;
}

export async function listJobs() {
  const { data } = await client.get("/api/jobs");
  return data.jobs || [];
}

export async function getTranscript(jobId) {
  const { data } = await client.get(`/api/jobs/${jobId}/transcript`);
  return data.transcript || [];
}

export async function getAnalytics(jobId) {
  const { data } = await client.get(`/api/jobs/${jobId}/analytics`);
  return data;
}

export function getDownloadUrl(jobId, lang, format) {
  return `${API_BASE}/api/jobs/${jobId}/download/${lang}/${format}`;
}

export function createJobEventSource(jobId) {
  const base = API_BASE || window.location.origin;
  return new EventSource(`${base}/api/jobs/${jobId}/events`);
}

export function createGlobalEventSource() {
  const base = API_BASE || window.location.origin;
  return new EventSource(`${base}/api/events`);
}

export default client;
