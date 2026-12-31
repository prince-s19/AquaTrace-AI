import type { ResultRecord, RiskCategory } from "./types";

export interface CategoryStyle {
  label: string;
  symbol: string;
  color: string;
  bgTint: string;
  shape: "circle" | "diamond" | "triangle" | "square" | "hollow";
}

export const CATEGORY_STYLES: Record<RiskCategory, CategoryStyle> = {
  CRITICAL: {
    label: "Critical (top band)",
    symbol: "■",
    color: "#8F1D2C",
    bgTint: "#F9ECEE",
    shape: "square",
  },
  "VERY HIGH": {
    label: "Very high",
    symbol: "▲",
    color: "#B5400B",
    bgTint: "#FDF0EA",
    shape: "triangle",
  },
  HIGH: {
    label: "High",
    symbol: "◆",
    color: "#8A5B00",
    bgTint: "#FBF5E6",
    shape: "diamond",
  },
  MODERATE: {
    label: "Moderate (lowest band)",
    symbol: "●",
    color: "#1B6E8C",
    bgTint: "#EAF4F8",
    shape: "circle",
  },
  UNSCORED: {
    label: "Unscored",
    symbol: "○",
    color: "#526470",
    bgTint: "#EFF3F5",
    shape: "hollow",
  },
};

export const STRATUM_LABELS: Record<string, string> = {
  large_river_mouth: "Large river mouth",
  estuary: "Estuary / lagoon",
  mangrove: "Mangrove channel",
  urban_open_coast: "Urban open coast",
  rural_open_coast: "Rural open coast",
};

export const FEATURE_LABELS: Record<string, string> = {
  glofas_discharge_mean_lag0: "River discharge (same month mean)",
  glofas_discharge_mean_lag1: "River discharge (1 month earlier)",
  glofas_discharge_mean_lag2: "River discharge (2 months earlier)",
  glofas_discharge_max_lag0: "River discharge (monthly peak)",
  glofas_discharge_p90_lag0: "River discharge (90th percentile)",
  era5_precipitation_lag0: "Rainfall (same month)",
  era5_precipitation_lag1: "Rainfall (1 month earlier)",
  era5_precipitation_lag2: "Rainfall (2 months earlier)",
  era5_wind_speed_10m_lag0: "10 m wind speed",
  era5_temperature_2m_lag0: "2 m air temperature",
};

export function formatScore(value: number | null | undefined, digits = 3): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return "—";
  return value.toFixed(digits);
}

export function formatInterval(low: number | null, high: number | null): string {
  if (low === null || high === null || !Number.isFinite(low) || !Number.isFinite(high)) {
    return "Not available";
  }
  return `${low.toFixed(3)} to ${high.toFixed(3)}`;
}

export function intervalWidth(low: number | null, high: number | null): number | null {
  if (low === null || high === null || !Number.isFinite(low) || !Number.isFinite(high)) return null;
  return Math.max(0, high - low);
}

export function formatCloudPct(fraction: number | null): string {
  if (fraction === null || !Number.isFinite(fraction)) return "No clear scene";
  return `${Math.round(fraction * 100)}%`;
}

export function isDatasetStale(
  latestYearMonth: string,
  staleAfterDays: number,
  referenceDateIso?: string,
): { stale: boolean; ageDays: number } {
  const [yr, mo] = latestYearMonth.split("-").map(Number);
  // End of the latest composite month (UTC)
  const latestEndMs = Date.UTC(yr, mo, 0);
  const refMs = referenceDateIso ? Date.parse(referenceDateIso) : Date.now();
  const ageDays = Math.max(0, Math.floor((refMs - latestEndMs) / (1000 * 60 * 60 * 24)));
  return { stale: ageDays > staleAfterDays, ageDays };
}

export function buildCsvRows(records: ResultRecord[]): string {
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
  ] as const;
  const esc = (v: unknown): string => {
    if (v === null || v === undefined) return "";
    const s = String(v);
    if (s.includes(",") || s.includes('"') || s.includes("\n")) {
      return `"${s.replaceAll('"', '""')}"`;
    }
    return s;
  };
  const lines = [headers.join(",")];
  for (const rec of records) {
    lines.push(headers.map((h) => esc(rec[h])).join(","));
  }
  return lines.join("\n") + "\n";
}

export const FORBIDDEN_PUBLIC_PHRASES = [
  "live map",
  "detects microplastic particles",
  "microplastic particle detected",
  "safe beach",
  "unsafe beach",
  "safe to swim",
  "unsafe to swim",
  "particles per cubic metre",
] as const;

export function findForbiddenPhrases(text: string): string[] {
  const low = text.toLowerCase();
  return FORBIDDEN_PUBLIC_PHRASES.filter((phrase) => low.includes(phrase));
}

export function markerSvgData(category: RiskCategory, grade: string): string {
  const st = CATEGORY_STYLES[category];
  if (st.shape === "square") {
    return `<svg width="28" height="28" viewBox="0 0 28 28" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><rect x="3" y="3" width="22" height="22" rx="2" fill="${st.color}" stroke="#ffffff" stroke-width="2"/><text x="14" y="18.5" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="700" font-family="system-ui,sans-serif">${grade}</text></svg>`;
  }
  if (st.shape === "triangle") {
    return `<svg width="30" height="28" viewBox="0 0 30 28" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><polygon points="15,2 28,25 2,25" fill="${st.color}" stroke="#ffffff" stroke-width="2"/><text x="15" y="21.5" text-anchor="middle" fill="#ffffff" font-size="10.5" font-weight="700" font-family="system-ui,sans-serif">${grade}</text></svg>`;
  }
  if (st.shape === "diamond") {
    return `<svg width="28" height="28" viewBox="0 0 28 28" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><polygon points="14,2 26,14 14,26 2,14" fill="${st.color}" stroke="#ffffff" stroke-width="2"/><text x="14" y="18" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="700" font-family="system-ui,sans-serif">${grade}</text></svg>`;
  }
  if (st.shape === "hollow") {
    return `<svg width="26" height="26" viewBox="0 0 26 26" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><circle cx="13" cy="13" r="10" fill="#ffffff" stroke="${st.color}" stroke-width="2.5" stroke-dasharray="3 2"/><text x="13" y="17" text-anchor="middle" fill="${st.color}" font-size="10.5" font-weight="700" font-family="system-ui,sans-serif">${grade}</text></svg>`;
  }
  return `<svg width="26" height="26" viewBox="0 0 26 26" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><circle cx="13" cy="13" r="10.5" fill="${st.color}" stroke="#ffffff" stroke-width="2"/><text x="13" y="17" text-anchor="middle" fill="#ffffff" font-size="11" font-weight="700" font-family="system-ui,sans-serif">${grade}</text></svg>`;
}
