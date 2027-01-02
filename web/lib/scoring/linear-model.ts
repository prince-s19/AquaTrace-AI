import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

export interface LinearModelBundle {
  format: "aquatrace_linear_json_v1";
  primary_model: string;
  selected_alpha?: number;
  target_level: number;
  score_scale: string;
  coverage: number;
  feature_names: string[];
  mean: Record<string, number>;
  scale: Record<string, number>;
  coef: Record<string, number>;
  intercept: number;
  conformal_half_width: number;
  quartiles: { p25: number; p50: number; p75: number };
  observed_bounds: Record<string, [number, number]>;
}

export interface ModelRunRecord {
  model_version: string;
  colab_session: string;
  git_commit_hash: string;
  completed_at_utc?: string;
  data_window: { start_date: string; end_date: string };
  model_artefact_sha256: string;
  leakage_audit_status: string;
}

export interface VerifiedLinearModel {
  modelVersion: string;
  primaryModel: string;
  gitCommitHash: string;
  colabSession: string;
  dataWindow: { start_date: string; end_date: string };
  artefactSha256: string;
  targetLevel: number;
  scoreScale: string;
  coverage: number;
  bundle: LinearModelBundle;
}

export interface ScenarioResult {
  changed_feature: string;
  old_value: number;
  new_value: number;
  base_score: number;
  scenario_score: number;
  delta: number;
  interval_low: number;
  interval_high: number;
  coverage: number;
  category: string;
  category_margin: number;
  model_version: string;
  caution: string;
}

const CAUTION_NOTE =
  "Relative Level 0 proxy sensitivity check only — reflects linear associations in the training window, never causal proof of pollution or beach/seafood safety advice.";

function isFiniteNum(v: unknown): v is number {
  return typeof v === "number" && Number.isFinite(v);
}

/**
 * Verify DEC-013 run record + SHA256 checksum before accepting any JSON Ridge bundle.
 * Pure arithmetic only — zero pickle, zero model fitting.
 */
export function verifyLinearModelBuffers(
  bundleBytes: Buffer,
  runRecordBytes: Buffer,
): { ok: true; model: VerifiedLinearModel } | { ok: false; error: string } {
  let rec: ModelRunRecord;
  try {
    rec = JSON.parse(runRecordBytes.toString("utf8")) as ModelRunRecord;
  } catch {
    return { ok: false, error: "Malformed ridge_run_record.json." };
  }

  if (!rec.model_version || typeof rec.model_version !== "string") {
    return { ok: false, error: "DEC-013 violation: missing model_version in run record." };
  }
  if (!rec.colab_session || !/colab/i.test(rec.colab_session)) {
    return { ok: false, error: "DEC-013 violation: run record must name a Google Colab session." };
  }
  if (!rec.git_commit_hash || !/^[0-9a-f]{7,40}$/i.test(rec.git_commit_hash)) {
    return { ok: false, error: "DEC-013 violation: missing valid git_commit_hash in run record." };
  }
  if (!rec.data_window?.start_date || !rec.data_window?.end_date) {
    return { ok: false, error: "DEC-013 violation: missing data_window in run record." };
  }
  if (rec.leakage_audit_status !== "PASS") {
    return { ok: false, error: "Stage 7 leakage audit status must be PASS." };
  }

  const actualSha = crypto.createHash("sha256").update(bundleBytes).digest("hex");
  if (!rec.model_artefact_sha256 || actualSha !== rec.model_artefact_sha256) {
    return {
      ok: false,
      error: `Model artefact SHA256 mismatch (expected ${rec.model_artefact_sha256}, got ${actualSha}).`,
    };
  }

  let bundle: LinearModelBundle;
  try {
    bundle = JSON.parse(bundleBytes.toString("utf8")) as LinearModelBundle;
  } catch {
    return { ok: false, error: "Malformed Ridge JSON model bundle." };
  }

  if (bundle.format !== "aquatrace_linear_json_v1") {
    return { ok: false, error: `Unsupported model format '${String(bundle.format)}'.` };
  }
  if (!Array.isArray(bundle.feature_names) || bundle.feature_names.length === 0) {
    return { ok: false, error: "feature_names must be a non-empty array." };
  }
  if (new Set(bundle.feature_names).size !== bundle.feature_names.length) {
    return { ok: false, error: "feature_names contains duplicates." };
  }
  if (!isFiniteNum(bundle.intercept) || !isFiniteNum(bundle.conformal_half_width) || bundle.conformal_half_width < 0) {
    return { ok: false, error: "Invalid intercept or conformal_half_width." };
  }
  const { p25, p50, p75 } = bundle.quartiles ?? ({} as LinearModelBundle["quartiles"]);
  if (!isFiniteNum(p25) || !isFiniteNum(p50) || !isFiniteNum(p75) || !(p25 <= p50 && p50 <= p75)) {
    return { ok: false, error: "Invalid quartiles ordering (expected p25 <= p50 <= p75)." };
  }
  for (const fname of bundle.feature_names) {
    if (!isFiniteNum(bundle.mean?.[fname])) return { ok: false, error: `Invalid mean.${fname}.` };
    if (!isFiniteNum(bundle.scale?.[fname]) || bundle.scale[fname] <= 0) {
      return { ok: false, error: `Invalid scale.${fname} (must be > 0).` };
    }
    if (!isFiniteNum(bundle.coef?.[fname])) return { ok: false, error: `Invalid coef.${fname}.` };
    const b = bundle.observed_bounds?.[fname];
    if (!Array.isArray(b) || b.length !== 2 || !isFiniteNum(b[0]) || !isFiniteNum(b[1]) || b[0] > b[1]) {
      return { ok: false, error: `Invalid observed_bounds.${fname}.` };
    }
  }

  return {
    ok: true,
    model: {
      modelVersion: rec.model_version,
      primaryModel: bundle.primary_model || "ridge",
      gitCommitHash: rec.git_commit_hash,
      colabSession: rec.colab_session,
      dataWindow: rec.data_window,
      artefactSha256: actualSha,
      targetLevel: bundle.target_level ?? 0,
      scoreScale: bundle.score_scale || "level_0_uncalibrated_b04_reflectance_v1",
      coverage: isFiniteNum(bundle.coverage) ? bundle.coverage : 0.9,
      bundle,
    },
  };
}

export function loadActiveVerifiedModel():
  | { ok: true; model: VerifiedLinearModel }
  | { ok: false; error: string } {
  const dir = path.join(process.cwd(), "lib", "model-bundle");
  const bundlePath = path.join(dir, "ridge_bundle.json");
  const recordPath = path.join(dir, "ridge_run_record.json");
  if (!fs.existsSync(bundlePath) || !fs.existsSync(recordPath)) {
    return {
      ok: false,
      error:
        "No verified Ridge JSON bundle synced yet (awaiting the 2021–2026 Colab export). No scenario score was generated.",
    };
  }
  return verifyLinearModelBuffers(fs.readFileSync(bundlePath), fs.readFileSync(recordPath));
}

function predictLinear(model: VerifiedLinearModel, features: Record<string, number>): number {
  let total = model.bundle.intercept;
  for (const name of model.bundle.feature_names) {
    const z = (features[name] - model.bundle.mean[name]) / model.bundle.scale[name];
    total += z * model.bundle.coef[name];
  }
  return Number(total.toFixed(8));
}

function classifyScore(
  model: VerifiedLinearModel,
  score: number,
): { category: string; margin: number } {
  const { p25, p50, p75 } = model.bundle.quartiles;
  const category =
    score < p25 ? "MODERATE" : score < p50 ? "HIGH" : score < p75 ? "VERY HIGH" : "CRITICAL";
  const margin = Number(
    Math.min(Math.abs(score - p25), Math.abs(score - p50), Math.abs(score - p75)).toFixed(6),
  );
  return { category, margin };
}

export function runScenarioCheck(
  model: VerifiedLinearModel,
  featureKey: string,
  newValue: number,
  baseOverrides?: Record<string, number>,
): { ok: true; result: ScenarioResult } | { ok: false; error: string } {
  if (!model.bundle.feature_names.includes(featureKey)) {
    return { ok: false, error: `Unknown feature '${featureKey}'.` };
  }
  if (!isFiniteNum(newValue)) {
    return { ok: false, error: `Value for '${featureKey}' must be finite.` };
  }

  const [lowBound, highBound] = model.bundle.observed_bounds[featureKey];
  if (newValue < lowBound || newValue > highBound) {
    return {
      ok: false,
      error: `Feature '${featureKey}' value ${newValue} is outside the observed range [${lowBound}, ${highBound}].`,
    };
  }

  // Baseline vector defaults to verified training-window feature means (never arbitrary constants).
  const baseFeatures: Record<string, number> = { ...model.bundle.mean };
  if (baseOverrides) {
    for (const [k, v] of Object.entries(baseOverrides)) {
      if (!model.bundle.feature_names.includes(k)) {
        return { ok: false, error: `Unexpected base feature '${k}'.` };
      }
      if (!isFiniteNum(v)) {
        return { ok: false, error: `Base feature '${k}' must be finite.` };
      }
      const [lo, hi] = model.bundle.observed_bounds[k];
      if (v < lo || v > hi) {
        return {
          ok: false,
          error: `Base feature '${k}' value ${v} is outside observed range [${lo}, ${hi}].`,
        };
      }
      baseFeatures[k] = v;
    }
  }

  const oldValue = baseFeatures[featureKey];
  const scenarioFeatures = { ...baseFeatures, [featureKey]: newValue };
  const baseScore = predictLinear(model, baseFeatures);
  const scenarioScore = predictLinear(model, scenarioFeatures);
  const delta = Number((scenarioScore - baseScore).toFixed(8));
  const half = model.bundle.conformal_half_width;
  const { category, margin } = classifyScore(model, scenarioScore);

  return {
    ok: true,
    result: {
      changed_feature: featureKey,
      old_value: oldValue,
      new_value: newValue,
      base_score: baseScore,
      scenario_score: scenarioScore,
      delta,
      interval_low: Number(Math.max(0, scenarioScore - half).toFixed(6)),
      interval_high: Number((scenarioScore + half).toFixed(6)),
      coverage: model.coverage,
      category,
      category_margin: margin,
      model_version: model.modelVersion,
      caution: CAUTION_NOTE,
    },
  };
}
