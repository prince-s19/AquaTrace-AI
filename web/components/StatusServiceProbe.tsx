"use client";

import { useState } from "react";

export function StatusServiceProbe() {
  const endpoint = process.env.NEXT_PUBLIC_SCORING_SERVICE_URL;
  const [statusText, setStatusText] = useState<string>(
    endpoint
      ? "Not checked yet. Click below to test the optional scoring service."
      : "Scoring service URL is not configured in this static build (awaiting H5 Hugging Face Space deployment). The Coastal risk map does not depend on it.",
  );
  const [busy, setBusy] = useState(false);

  if (!endpoint) {
    return <p>{statusText}</p>;
  }

  async function checkHealth() {
    if (!endpoint) return;
    setBusy(true);
    setStatusText("Checking scoring service health (free tier may sleep after inactivity)…");
    try {
      const res = await fetch(`${endpoint.replace(/\/$/, "")}/health`);
      if (!res.ok) {
        setStatusText(`Service responded with HTTP ${res.status}.`);
        return;
      }
      const json = (await res.json()) as { model_version?: string };
      setStatusText(`Healthy — active model version: ${json.model_version ?? "unknown"}.`);
    } catch {
      setStatusText(
        "Could not reach scoring service. It may be sleeping on the free CPU tier. The Coastal risk map remains unaffected.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <p>{statusText}</p>
      <button type="button" className="btn-secondary" onClick={checkHealth} disabled={busy}>
        {busy ? "Checking…" : "Check scoring service /health"}
      </button>
    </div>
  );
}
