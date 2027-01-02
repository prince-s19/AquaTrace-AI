import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const WEB_ROOT = path.resolve(__dirname, "..");
const REPO_ROOT = path.resolve(WEB_ROOT, "..");
const RELEASE_DIR = path.join(REPO_ROOT, "release");
const OUT_DIR = path.join(WEB_ROOT, "public", "release");

function sha256(buf) {
  return crypto.createHash("sha256").update(buf).digest("hex");
}

function escapeCsvCell(val) {
  if (val === null || val === undefined) return "";
  const str = String(val);
  if (str.includes(",") || str.includes('"') || str.includes("\n")) {
    return `"${str.replaceAll('"', '""')}"`;
  }
  return str;
}

export function buildCsvFromResults(resultsDoc) {
  const headers = [
    "site_id",
    "date",
    "score",
    "score_scale",
    "interval_low",
    "interval_high",
    "coverage",
    "category",
    "category_margin",
    "evidence_grade",
    "evidence_reason",
    "target_level",
    "scene_count",
    "cloud_fraction",
    "discharge_source",
    "discharge_age_days",
    "model_version",
    "pipeline_version",
  ];
  const lines = [headers.join(",")];
  for (const rec of resultsDoc.records) {
    lines.push(headers.map((h) => escapeCsvCell(rec[h])).join(","));
  }
  return lines.join("\n") + "\n";
}

function main() {
  const currentPath = path.join(RELEASE_DIR, "current.json");
  const resultsPath = path.join(RELEASE_DIR, "results.json");
  const geojsonPath = path.join(RELEASE_DIR, "sites.geojson");

  const current = JSON.parse(fs.readFileSync(currentPath, "utf8"));
  const resultsBytes = fs.readFileSync(resultsPath);
  const geojsonBytes = fs.readFileSync(geojsonPath);

  const resultsSha = sha256(resultsBytes);
  const geojsonSha = sha256(geojsonBytes);

  if (resultsSha !== current.results_sha256) {
    throw new Error(
      `SHA256 mismatch for release/results.json: expected ${current.results_sha256}, got ${resultsSha}`,
    );
  }
  if (geojsonSha !== current.geojson_sha256) {
    throw new Error(
      `SHA256 mismatch for release/sites.geojson: expected ${current.geojson_sha256}, got ${geojsonSha}`,
    );
  }

  fs.mkdirSync(OUT_DIR, { recursive: true });
  fs.writeFileSync(path.join(OUT_DIR, "current.json"), fs.readFileSync(currentPath));
  fs.writeFileSync(path.join(OUT_DIR, "results.json"), resultsBytes);
  fs.writeFileSync(path.join(OUT_DIR, "sites.geojson"), geojsonBytes);

  const resultsDoc = JSON.parse(resultsBytes.toString("utf8"));
  const csv = buildCsvFromResults(resultsDoc);
  fs.writeFileSync(path.join(OUT_DIR, "aquatrace-results.csv"), csv, "utf8");

  for (const docName of ["data-card.md", "model-card.md"]) {
    const src = path.join(REPO_ROOT, "docs", docName);
    if (fs.existsSync(src)) {
      fs.copyFileSync(src, path.join(OUT_DIR, docName));
    }
  }

  // Sync server-side grounding snapshots for the /api/chat route handler (Vercel-safe).
  const groundingDir = path.join(WEB_ROOT, "lib", "chat-grounding");
  fs.mkdirSync(groundingDir, { recursive: true });
  const groundingCopies = [
    [path.join(REPO_ROOT, "config", "chat.json"), "chat-config.json"],
    [path.join(REPO_ROOT, "config", "web.json"), "web-config.json"],
    [path.join(REPO_ROOT, "models", "run_record.json"), "run_record.json"],
    [path.join(REPO_ROOT, "models", "uncertainty_report.json"), "uncertainty_report.json"],
  ];
  for (const [src, destName] of groundingCopies) {
    if (fs.existsSync(src)) {
      fs.copyFileSync(src, path.join(groundingDir, destName));
    }
  }

  // Sync optional Colab-exported pure-JSON Ridge bundle for Option A /api/scenario/ + /api/health/.
  const modelBundleDir = path.join(WEB_ROOT, "lib", "model-bundle");
  fs.mkdirSync(modelBundleDir, { recursive: true });
  const modelCandidates = [
    [path.join(REPO_ROOT, "models", "ridge_bundle.json"), "ridge_bundle.json"],
    [path.join(REPO_ROOT, "models", "ridge_run_record.json"), "ridge_run_record.json"],
  ];
  let syncedBundleCount = 0;
  for (const [src, destName] of modelCandidates) {
    if (fs.existsSync(src)) {
      fs.copyFileSync(src, path.join(modelBundleDir, destName));
      syncedBundleCount += 1;
    }
  }
  if (syncedBundleCount === 2) {
    console.log("Synced verified Ridge JSON bundle to web/lib/model-bundle/.");
  }

  console.log(
    `Synced verified release ${current.active_release_version} to web/public/release/ ` +
      `(${resultsDoc.records.length} records, SHA256 verified).`,
  );
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main();
}
