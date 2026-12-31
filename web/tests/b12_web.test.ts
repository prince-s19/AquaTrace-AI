import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { MESSAGES } from "../lib/i18n";
import {
  CATEGORY_STYLES,
  buildCsvRows,
  findForbiddenPhrases,
  formatCloudPct,
  formatInterval,
  formatScore,
  isDatasetStale,
} from "../lib/format";
import type { ResultRecord } from "../lib/types";

const WEB_ROOT = path.resolve(__dirname, "..");
const REPO_ROOT = path.resolve(WEB_ROOT, "..");

describe("B12 web helpers & release integrity", () => {
  it("gives every category a distinct shape symbol so colour is never sole cue", () => {
    const symbols = Object.values(CATEGORY_STYLES).map((s) => s.symbol);
    expect(new Set(symbols).size).toBe(symbols.length);
  });

  it("formats null scores and cloud fractions honestly without zero substitution", () => {
    expect(formatScore(null)).toBe("—");
    expect(formatScore(0.061618)).toBe("0.062");
    expect(formatInterval(null, null)).toBe("Not available");
    expect(formatCloudPct(null)).toBe("No clear scene");
  });

  it("detects stale scheduled snapshots accurately", () => {
    const fresh = isDatasetStale("2025-12", 45, "2026-01-15T00:00:00Z");
    expect(fresh.stale).toBe(false);
    const stale = isDatasetStale("2025-12", 45, "2026-12-31T00:00:00Z");
    expect(stale.stale).toBe(true);
    expect(stale.ageDays).toBeGreaterThan(300);
  });

  it("exports CSV with null values blank (FIXTURE, NOT DATA)", () => {
    const fixtureRow: ResultRecord = {
      site_id: "FIXTURE_NOT_DATA_site",
      date: "2025-01",
      score: null,
      score_scale: "level_0_uncalibrated_b04_reflectance_v1",
      interval_low: null,
      interval_high: null,
      coverage: 0.9,
      category: "UNSCORED",
      category_margin: null,
      evidence_grade: "B",
      evidence_reason: "FIXTURE, NOT DATA reason",
      target_level: 0,
      scene_count: 1,
      cloud_fraction: 0.0,
      discharge_source: "glofas_ewds_v4_0",
      discharge_age_days: null,
      model_version: "fixture",
      pipeline_version: "0.2.0",
      attribution: [],
      attribution_note: "non-causal",
      data_card_url: "https://example.invalid",
      source_checksums: {},
    };
    const csv = buildCsvRows([fixtureRow]);
    const lines = csv.trim().split("\n");
    expect(lines).toHaveLength(2);
    const cols = lines[1].split(",");
    // score column index 2 must be empty string, never "0"
    expect(cols[2]).toBe("");
    expect(cols[4]).toBe("");
    expect(cols[5]).toBe("");
  });

  it("keeps zero forbidden public wording phrases across web/app and web/components", () => {
    const dirs = [path.join(WEB_ROOT, "app"), path.join(WEB_ROOT, "components")];
    const hits: string[] = [];
    for (const dir of dirs) {
      const stack = [dir];
      while (stack.length > 0) {
        const cur = stack.pop()!;
        for (const entry of fs.readdirSync(cur, { withFileTypes: true })) {
          const full = path.join(cur, entry.name);
          if (entry.isDirectory()) {
            stack.push(full);
          } else if (/\.(ts|tsx|mjs)$/.test(entry.name)) {
            const text = fs.readFileSync(full, "utf8");
            for (const phrase of findForbiddenPhrases(text)) {
              hits.push(`${path.relative(WEB_ROOT, full)}: '${phrase}'`);
            }
          }
        }
      }
    }
    expect(hits).toEqual([]);
  });

  it("matches release/current.json SHA256 hashes for real results and sites files", () => {
    const current = JSON.parse(
      fs.readFileSync(path.join(REPO_ROOT, "release", "current.json"), "utf8"),
    );
    const resultsSha = crypto
      .createHash("sha256")
      .update(fs.readFileSync(path.join(REPO_ROOT, "release", "results.json")))
      .digest("hex");
    const geoSha = crypto
      .createHash("sha256")
      .update(fs.readFileSync(path.join(REPO_ROOT, "release", "sites.geojson")))
      .digest("hex");
    expect(resultsSha).toBe(current.results_sha256);
    expect(geoSha).toBe(current.geojson_sha256);
  });

  it("keeps 100% key parity and zero forbidden claims across English and Tamil dictionaries", () => {
    const enKeys = Object.keys(MESSAGES.en).sort();
    const taKeys = Object.keys(MESSAGES.ta).sort();
    expect(taKeys).toEqual(enKeys);

    const taText = Object.values(MESSAGES.ta).join(" ");
    expect(taText).not.toContain("நேரடி வரைபடம்");
    expect(taText).not.toContain("பாதுகாப்பான கடற்கரை");
    expect(findForbiddenPhrases(Object.values(MESSAGES.en).join(" "))).toEqual([]);
  });
});
