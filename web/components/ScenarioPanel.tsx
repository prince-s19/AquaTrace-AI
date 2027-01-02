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
  caution: string;
}

const OPTIONS = [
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
  const endpoint = process.env.NEXT_PUBLIC_SCORING_SERVICE_URL;
  const { setOverlay, clearOverlay } = useScreenContextStore();
  const [featureKey, setFeatureKey] = useState(OPTIONS[0].key);
  const selected = OPTIONS.find((o) => o.key === featureKey) ?? OPTIONS[0];
  const [valueStr, setValueStr] = useState(String(selected.defaultVal));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScenarioResult | null>(null);

  useEffect(() => {
    setOverlay({ scenarioFeatureKey: featureKey, scenarioInputValue: valueStr });
  }, [setOverlay, featureKey, valueStr]);

  useEffect(() => () => clearOverlay(), [clearOverlay]);

  function handleFeatureChange(nextKey: string) {
    setFeatureKey(nextKey);
    const next = OPTIONS.find((o) => o.key === nextKey) ?? OPTIONS[0];
    setValueStr(String(next.defaultVal));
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

    if (!endpoint) {
      setError(
        "Scoring service is unavailable or not configured yet (awaiting H5 Hugging Face Space deployment). No scenario score was generated locally.",
      );
      return;
    }

    setBusy(true);
    try {
      const res = await fetch(`${endpoint.replace(/\/$/, "")}/scenario`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          base_features: { [featureKey]: selected.defaultVal },
          change: { feature: featureKey, new_value: parsed },
        }),
      });
      if (!res.ok) {
        const body = (await res.json().catch(() => ({}))) as { detail?: string };
        setError(body.detail || `Scoring service returned HTTP ${res.status}.`);
        return;
      }
      const data = (await res.json()) as ScenarioResult;
      setResult(data);
    } catch {
      setError(
        "Could not reach the scoring service. It may be sleeping on the free CPU tier. The Coastal risk map continues to work normally.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="scenario-form-heading">
      <h2 id="scenario-form-heading" style={{ marginTop: 0 }}>
        Test one input change
      </h2>
      {!endpoint && (
        <div className="notice-box notice-box-warn" role="status">
          <strong>Scoring service not connected yet:</strong> This static build does not compute
          fake scenario scores in the browser. Once the private Hugging Face Space is deployed
          (<span className="mono">H5</span>), connect{" "}
          <span className="mono">NEXT_PUBLIC_SCORING_SERVICE_URL</span> to enable live API calls.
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
            {OPTIONS.map((o) => (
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
              border: "1px solid var(--border-strong)",
              borderRadius: "3px",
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
                <span className="kv-label">Base score</span>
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
            <p style={{ margin: 0, fontSize: "0.9rem" }}>
              <strong>Caution:</strong> {result.caution}
            </p>
          </div>
        )}
      </div>
    </section>
  );
}
