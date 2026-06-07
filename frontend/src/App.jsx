import { useEffect, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import UploadPage from "./pages/UploadPage";
import LocalizationStudio from "./pages/LocalizationStudio";
import DownloadCenter from "./pages/DownloadCenter";
import { healthCheck } from "./services/api";

function Nav() {
  const [apiOnline, setApiOnline] = useState(null);

  useEffect(() => {
    healthCheck()
      .then(() => setApiOnline(true))
      .catch(() => setApiOnline(false));
    const id = setInterval(() => {
      healthCheck()
        .then(() => setApiOnline(true))
        .catch(() => setApiOnline(false));
    }, 30000);
    return () => clearInterval(id);
  }, []);

  return (
    <nav className="border-b border-slate-800/80 bg-slate-950/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
        <NavLink to="/" className="flex items-center gap-2 font-display text-lg font-bold text-white">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-600 text-sm">
            SL
          </span>
          Amagi Subtitle Studio
        </NavLink>
        <div className="flex items-center gap-4">
          <span
            className={`flex items-center gap-1.5 text-xs font-medium ${
              apiOnline === true
                ? "text-emerald-400"
                : apiOnline === false
                  ? "text-red-400"
                  : "text-slate-500"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                apiOnline === true ? "bg-emerald-400 animate-pulse" : "bg-red-400"
              }`}
            />
            {apiOnline === true ? "API online" : apiOnline === false ? "API offline" : "Checking…"}
          </span>
          <NavLink
            to="/"
            end
            className={({ isActive }) =>
              `rounded-lg px-3 py-2 text-sm font-medium transition ${
                isActive ? "bg-slate-800 text-white" : "text-slate-400 hover:text-slate-200"
              }`
            }
          >
            Upload
          </NavLink>
        </div>
      </div>
    </nav>
  );
}

export default function App() {
  return (
    <div className="min-h-screen">
      <Nav />
      <main className="mx-auto max-w-6xl px-4 py-10">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/studio/:jobId" element={<LocalizationStudio />} />
          <Route path="/download/:jobId" element={<DownloadCenter />} />
        </Routes>
      </main>
    </div>
  );
}
