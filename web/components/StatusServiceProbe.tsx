"use client";

import { useState } from "react";

interface HealthResponse {
  status?: string;
  model_version?: string;
  primary_model?: string;
  artefact_sha256?: string;
  data_window?: { start_date: string; end_date: string };
  detail?: string;
}

export function StatusServiceProbe() {
  const externalEndpoint = process.env.NEXT_PUBLIC_SCORING_SERVICE_URL?.replace(/\/$/, "");
  const healthUrl = externalEndpoint ? `${externalEndpoint}/health` : "/api/health/";
  const label = externalEndpoint ? `${externalEndpoint}/health` : "/api/health/";

  const [statusText, setStatusText] = useState<string>(
    `Not checked yet. Click below to test the same-origin scoring API (${label}).`,
  );
  const [busy, setBusy] = useState(false);

  async function checkHealth() {
    setBusy(true);
    setStatusText(`Checking ${label}…`);
    try {
      const res = await fetch(healthUrl, { cache: "no-store" });
      const json = (await res.json().catch(() => ({}))) as HealthResponse;
      if (!res.ok) {
        setStatusText(
          res.status === 503
            ? `Awaiting verified Ridge JSON bundle (${json.detail ?? "HTTP 503"}). The Coastal risk map continues to work normally.`
            : `Service responded with HTTP ${res.status}.`,
        );
        return;
      }
      const win = json.data_window ? ` · window ${json.data_window.start_date} to ${json.data_window.end_date}` : "";
      const sha = json.artefact_sha256 ? ` · SHA256 ${json.artefact_sha256.slice(0, 12)}…` : "";
      setStatusText(
        `Healthy — model ${json.model_version ?? "unknown"} (${json.primary_model ?? "ridge"})${win}${sha}.`,
      );
    } catch {
      setStatusText(
        "Could not reach the scoring API right now. The Coastal risk map remains unaffected.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <p>{statusText}</p>
      <button type="button" className="btn-secondary" onClick={checkHealth} disabled={busy}>
        {busy ? "Checking…" : "Check scoring API /api/health/"}
      </button>
    </div>
  );
}
