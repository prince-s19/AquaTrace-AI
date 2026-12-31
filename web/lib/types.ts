export type RiskCategory = "CRITICAL" | "VERY HIGH" | "HIGH" | "MODERATE" | "UNSCORED";
export type EvidenceGrade = "A" | "B" | "C";

export interface AttributionItem {
  feature: string;
  contribution: number;
}

export interface ResultRecord {
  site_id: string;
  date: string;
  score: number | null;
  score_scale: string;
  interval_low: number | null;
  interval_high: number | null;
  coverage: number;
  category: RiskCategory;
  category_margin: number | null;
  evidence_grade: EvidenceGrade;
  evidence_reason: string;
  target_level: number;
  scene_count: number;
  cloud_fraction: number | null;
  discharge_source: string;
  discharge_age_days: number | null;
  model_version: string;
  pipeline_version: string;
  attribution: AttributionItem[];
  attribution_note: string;
  data_card_url: string;
  source_checksums: Record<string, string>;
}

export interface ResultsDocument {
  release_version: string;
  generated_at_utc: string;
  git_commit_hash: string;
  data_freshness_label: string;
  category_cutpoints: { p25: number; p50: number; p75: number };
  category_note: string;
  claim_boundary_note: string;
  leakage_audit_status: string;
  records: ResultRecord[];
}

export interface SiteFeature {
  type: "Feature";
  geometry: { type: "Point"; coordinates: [number, number] };
  properties: {
    site_id: string;
    name: string;
    stratum: string;
    latest_date: string;
    score: number | null;
    interval_low: number | null;
    interval_high: number | null;
    category: RiskCategory;
    evidence_grade: EvidenceGrade;
    evidence_reason: string;
    target_level: number;
  };
}

export interface SitesGeoJson {
  type: "FeatureCollection";
  features: SiteFeature[];
}

export interface CurrentPointer {
  active_release_version: string;
  previous_release_version: string | null;
  results_path: string;
  results_sha256: string;
  geojson_path: string;
  geojson_sha256: string;
  promoted_at_utc: string;
}

export interface WebConfig {
  osm_tile_url: string;
  osm_attribution_text: string;
  tile_provider_swap_plan: string;
  stale_after_days: number;
  interpolated_surface_label: string;
  default_map_center: [number, number];
  default_map_zoom: number;
}
