"use client";

import { useEffect, useState } from "react";
import { useScreenContextStore } from "@/components/ScreenContextProvider";

interface ScenarioResult {
  changed_feature: string;
  old_value: number;
  new_value: number;
  base_score: number;
  scenario_score: number;
  delta: number;
  interval_low: number;
  interval_high: number;
  coverage: number;
  category?: string;
  model_version?: string;
  caution: string;
}

interface HealthInfo {
  status: string;
  model_version?: string;
  observed_bounds?: Record<string, [number, number]> | null;
  feature_means?: Record<string, number> | null;
  detail?: string;
}

const DEFAULT_OPTIONS = [
  {
    key: "glofas_discharge_mean_lag0",
    label: "River discharge (same month mean, m³/s)",
    min: 0,
    max: 35000,
    step: "any",
    defaultVal: 1250,
  },
  {
    key: "era5_precipitation_lag0",
    label: "Monthly rainfall (m equivalent)",
    min: 0,
    max: 0.05,
    step: "any",
    defaultVal: 0.012,
  },
];

export function ScenarioPanel() {
  const externalEndpoint = process.env.NEXT_PUBLIC_SCORING_SERVICE_URL?.replace(/\/$/, "");
  const healthUrl = externalEndpoint ? `${externalEndpoint}/health` : "/api/health/";
  const scenarioUrl = externalEndpoint ? `${externalEndpoint}/scenario` : "/api/scenario/";

  const { setOverlay, clearOverlay } = useScreenContextStore();
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [featureKey, setFeatureKey] = useState(DEFAULT_OPTIONS[0].key);
  const [valueStr, setValueStr] = useState(String(DEFAULT_OPTIONS[0].defaultVal));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScenarioResult | null>(null);

  useEffect(() => {
    let active = true;
    fetch(healthUrl, { cache: "no-store" })
      .then(async (res) => {
        const body = (await res.json().catch(() => null)) as HealthInfo | null;
        if (!active || !body) return;
        setHealth(body);
        if (body.status === "healthy" && body.feature_means?.[DEFAULT_OPTIONS[0].key] !== undefined) {
          setValueStr(Number(body.feature_means[DEFAULT_OPTIONS[0].key]).toFixed(4));
        }
      })
      .catch(() => {
        if (active) setHealth({ status: "unavailable" });
      });
    return () => {
      active = false;
    };
  }, [healthUrl]);

  const baseOpt = DEFAULT_OPTIONS.find((o) => o.key === featureKey) ?? DEFAULT_OPTIONS[0];
  const liveBounds = health?.observed_bounds?.[featureKey];
  const selected = {
    ...baseOpt,
    min: liveBounds ? liveBounds[0] : baseOpt.min,
    max: liveBounds ? liveBounds[1] : baseOpt.max,
    defaultVal: health?.feature_means?.[featureKey] ?? baseOpt.defaultVal,
  };

  useEffect(() => {
    setOverlay({ scenarioFeatureKey: featureKey, scenarioInputValue: valueStr });
  }, [setOverlay, featureKey, valueStr]);

  useEffect(() => () => clearOverlay(), [clearOverlay]);

  function handleFeatureChange(nextKey: string) {
    setFeatureKey(nextKey);
    const nextBase = DEFAULT_OPTIONS.find((o) => o.key === nextKey) ?? DEFAULT_OPTIONS[0];
    const nextMean = health?.feature_means?.[nextKey];
    setValueStr(
      nextMean !== undefined ? Number(nextMean).toFixed(4) : String(nextBase.defaultVal),
    );
    setError(null);
    setResult(null);
  }

  async function runScenario(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setResult(null);

    const parsed = Number(valueStr);
    if (!Number.isFinite(parsed) || parsed < selected.min || parsed > selected.max) {
      setError(
        `Enter a value between ${selected.min} and ${selected.max} for ${selected.label}.`,
      );
      return;
    }

    setBusy(true);
    try {
      const res = await fetch(scenarioUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          change: { feature: featureKey, new_value: parsed },
        }),
      });
      const body = (await res.json().catch(() => ({}))) as ScenarioResult & { detail?: string };
      if (!res.ok) {
        if (res.status === 503) {
          setError(
            "Scoring service is awaiting the verified Ridge JSON bundle from the 2021–2026 Colab export. No scenario score was generated locally.",
          );
        } else {
          setError(body.detail || `Scoring service returned HTTP ${res.status}.`);
        }
        return;
      }
      setResult(body);
    } catch {
      setError(
        "Could not reach the scoring API right now. No scenario score was generated locally.",
      );
    } finally {
      setBusy(false);
    }
  }

  const isLive = health?.status === "healthy";

  return (
    <section className="panel" aria-labelledby="scenario-form-heading">
      <h2 id="scenario-form-heading" style={{ marginTop: 0 }}>
        Test one input change
      </h2>
      {isLive ? (
        <div className="notice-box" role="status">
          <strong>Scoring API connected:</strong> Verified Ridge model{" "}
          <span className="mono">{health?.model_version}</span> running on{" "}
          <span className="mono">{externalEndpoint ? "external service" : "/api/scenario/"}</span>{" "}
          (zero browser-side prediction).
        </div>
      ) : (
        <div className="notice-box notice-box-warn" role="status">
          <strong>Awaiting Colab Ridge JSON bundle:</strong> Same-origin{" "}
          <span className="mono">/api/scenario/</span> is deployed and fail-closed. Once the{" "}
          <span className="mono">2021–2026</span> Colab export commits{" "}
          <span className="mono">ridge_bundle.json</span> &amp;{" "}
          <span className="mono">ridge_run_record.json</span>, this form goes live automatically.
        </div>
      )}

      <form onSubmit={runScenario} style={{ display: "grid", gap: "0.9rem", maxWidth: "520px" }}>
        <div className="field">
          <label htmlFor="scenario-feature">Predictor to adjust (one at a time)</label>
          <select
            id="scenario-feature"
            value={featureKey}
            onChange={(e) => handleFeatureChange(e.target.value)}
          >
            {DEFAULT_OPTIONS.map((o) => (
              <option key={o.key} value={o.key}>
                {o.label}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="scenario-value">
            New value ({selected.min} to {selected.max})
          </label>
          <input
            id="scenario-value"
            type="number"
            min={selected.min}
            max={selected.max}
            step={selected.step}
            value={valueStr}
            onChange={(e) => setValueStr(e.target.value)}
            style={{
              padding: "0.45rem 0.6rem",
              border: "1px solid var(--md-sys-color-outline)",
              borderRadius: "8px",
              background: "var(--md-sys-color-surface-container-lowest)",
              color: "var(--md-sys-color-on-surface)",
              font: "inherit",
            }}
          />
        </div>

        <div>
          <button type="submit" className="btn-primary" disabled={busy}>
            {busy ? "Requesting scenario…" : "Run scenario check"}
          </button>
        </div>
      </form>

      <div aria-live="polite" style={{ marginTop: "1rem" }}>
        {error && (
          <div className="notice-box notice-box-warn" role="alert">
            {error}
          </div>
        )}
        {result && (
          <div className="notice-box" role="region" aria-label="Scenario result">
            <ul className="kv-list" style={{ marginTop: 0 }}>
              <li className="kv-row">
                <span className="kv-label">Base score (feature mean)</span>
                <span className="kv-val tabular">{result.base_score.toFixed(3)}</span>
              </li>
              <li className="kv-row">
                <span className="kv-label">Scenario score</span>
                <span className="kv-val tabular">{result.scenario_score.toFixed(3)}</span>
              </li>
              <li className="kv-row">
                <span className="kv-label">Predicted change (delta)</span>
                <span className="kv-val tabular">
                  {result.delta >= 0 ? "+" : ""}
                  {result.delta.toFixed(4)}
                </span>
              </li>
              <li className="kv-row">
                <span className="kv-label">90% conformal interval</span>
                <span className="kv-val tabular">
                  {result.interval_low.toFixed(3)} to {result.interval_high.toFixed(3)}
                </span>
              </li>
            </ul>
            <p style={{ margin: 0, fontSize: "0.9rem" }}>{result.caution}</p>
          </div>
        )}
      </div>
    </section>
  );
}
