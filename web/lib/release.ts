import fs from "node:fs";
import path from "node:path";
import type { CurrentPointer, ResultsDocument, SitesGeoJson, WebConfig } from "./types";

const REPO_ROOT = path.resolve(process.cwd(), "..");

function readJson<T>(absPath: string): T {
  return JSON.parse(fs.readFileSync(absPath, "utf8")) as T;
}

export function loadWebConfig(): WebConfig {
  const raw = readJson<{ constants: Record<string, { value: unknown }> }>(
    path.join(REPO_ROOT, "config", "web.json"),
  );
  const c = raw.constants;
  return {
    osm_tile_url: String(c.osm_tile_url.value),
    osm_attribution_text: String(c.osm_attribution_text.value),
    tile_provider_swap_plan: String(c.tile_provider_swap_plan.value),
    stale_after_days: Number(c.stale_after_days.value),
    interpolated_surface_label: String(c.interpolated_surface_label.value),
    default_map_center: c.default_map_center.value as [number, number],
    default_map_zoom: Number(c.default_map_zoom.value),
  };
}

export function loadCurrentPointer(): CurrentPointer {
  return readJson<CurrentPointer>(path.join(REPO_ROOT, "release", "current.json"));
}

export function loadResultsDocument(): ResultsDocument {
  return readJson<ResultsDocument>(path.join(REPO_ROOT, "release", "results.json"));
}

export function loadSitesGeoJson(): SitesGeoJson {
  return readJson<SitesGeoJson>(path.join(REPO_ROOT, "release", "sites.geojson"));
}

export function loadRunRecord(): Record<string, unknown> {
  return readJson<Record<string, unknown>>(path.join(REPO_ROOT, "models", "run_record.json"));
}

export function loadUncertaintyReport(): Record<string, unknown> {
  return readJson<Record<string, unknown>>(
    path.join(REPO_ROOT, "models", "uncertainty_report.json"),
  );
}

export function getSortedMonths(results: ResultsDocument): string[] {
  return Array.from(new Set(results.records.map((r) => r.date))).sort();
}

export function getLatestDatasetMonth(results: ResultsDocument): string | null {
  const months = getSortedMonths(results);
  return months.length > 0 ? months[months.length - 1] : null;
}
