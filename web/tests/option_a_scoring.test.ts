import crypto from "node:crypto";
import { describe, expect, it } from "vitest";
import {
  loadActiveVerifiedModel,
  runScenarioCheck,
  verifyLinearModelBuffers,
  type LinearModelBundle,
} from "../lib/scoring/linear-model";

// FIXTURE, NOT DATA — synthetic unit-test constants solely to verify math & fail-closed guards.
function makeFixtureBundle(): LinearModelBundle {
  return {
    format: "aquatrace_linear_json_v1",
    primary_model: "ridge",
    selected_alpha: 100.0,
    target_level: 0,
    score_scale: "level_0_uncalibrated_b04_reflectance_v1",
    coverage: 0.9,
    feature_names: ["glofas_discharge_mean_lag0", "era5_precipitation_lag0"],
    mean: { glofas_discharge_mean_lag0: 1000.0, era5_precipitation_lag0: 0.01 },
    scale: { glofas_discharge_mean_lag0: 500.0, era5_precipitation_lag0: 0.005 },
    coef: { glofas_discharge_mean_lag0: 0.01, era5_precipitation_lag0: 0.005 },
    intercept: 0.07,
    conformal_half_width: 0.05,
    quartiles: { p25: 0.06, p50: 0.07, p75: 0.08 },
    observed_bounds: {
      glofas_discharge_mean_lag0: [0, 5000],
      era5_precipitation_lag0: [0, 0.04],
    },
  };
}

function makeFixtureBuffers(overrides: Record<string, unknown> = {}) {
  const bundleBuf = Buffer.from(JSON.stringify(makeFixtureBundle()), "utf8");
  const sha = crypto.createHash("sha256").update(bundleBuf).digest("hex");
  const rec = {
    model_version: "fixture-v0.0.0",
    colab_session: "colab-fixture-test",
    git_commit_hash: "85c478c000000000000000000000000000000000",
    data_window: { start_date: "2021-01-01", end_date: "2026-12-31" },
    model_artefact_sha256: sha,
    leakage_audit_status: "PASS",
    ...overrides,
  };
  return { bundleBuf, recBuf: Buffer.from(JSON.stringify(rec), "utf8") };
}

describe("Option A same-origin Ridge scoring (FIXTURE, NOT DATA)", () => {
  it("fails closed honestly when no Colab Ridge bundle is synced yet", () => {
    const res = loadActiveVerifiedModel();
    expect(res.ok).toBe(false);
  });

  it("rejects tampered SHA256, non-Colab run record, and failing leakage audit", () => {
    const badSha = makeFixtureBuffers({ model_artefact_sha256: "deadbeef" });
    expect(verifyLinearModelBuffers(badSha.bundleBuf, badSha.recBuf).ok).toBe(false);

    const localFit = makeFixtureBuffers({ colab_session: "local-laptop-run" });
    expect(verifyLinearModelBuffers(localFit.bundleBuf, localFit.recBuf).ok).toBe(false);

    const failedAudit = makeFixtureBuffers({ leakage_audit_status: "FAIL" });
    expect(verifyLinearModelBuffers(failedAudit.bundleBuf, failedAudit.recBuf).ok).toBe(false);
  });

  it("computes exact linear Ridge prediction, delta, interval, and rejects out-of-bounds input", () => {
    const { bundleBuf, recBuf } = makeFixtureBuffers();
    const verified = verifyLinearModelBuffers(bundleBuf, recBuf);
    expect(verified.ok).toBe(true);
    if (!verified.ok) return;

    // z = (1500 - 1000) / 500 = 1.0 -> delta = +0.01 -> score = 0.08
    const out = runScenarioCheck(verified.model, "glofas_discharge_mean_lag0", 1500);
    expect(out.ok).toBe(true);
    if (!out.ok) return;
    expect(out.result.base_score).toBeCloseTo(0.07, 8);
    expect(out.result.scenario_score).toBeCloseTo(0.08, 8);
    expect(out.result.delta).toBeCloseTo(0.01, 8);
    expect(out.result.interval_low).toBeCloseTo(0.03, 6);
    expect(out.result.interval_high).toBeCloseTo(0.13, 6);
    expect(out.result.category).toBe("CRITICAL");

    // Out-of-bounds rejected cleanly
    expect(runScenarioCheck(verified.model, "glofas_discharge_mean_lag0", 99999).ok).toBe(false);
    // Unknown feature rejected cleanly
    expect(runScenarioCheck(verified.model, "unknown_col", 1).ok).toBe(false);
  });
});
