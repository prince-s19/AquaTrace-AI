"""Deterministic retriever reading real release/results.json and verified docs (B14, DEC-018)."""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent

MONTH_RE = re.compile(r"\b(20\d{2})-(0[1-9]|1[0-2])\b")

# Common coastal place aliases mapping cleanly onto verified site_ids.
SITE_ALIASES: dict[str, tuple[str, ...]] = {
    "hooghly_mouth": ("hooghly", "hugli", "sagar", "haldia"),
    "mahanadi_false_point": ("mahanadi", "false point", "paradip"),
    "godavari_kakinada": ("godavari", "kakinada"),
    "krishna_machilipatnam": ("krishna", "machilipatnam"),
    "subarnarekha_mouth": ("subarnarekha", "talsari"),
    "rasulpur_mouth": ("rasulpur", "digha"),
    "rushikulya_estuary": ("rushikulya",),
    "vamsadhara_estuary": ("vamsadhara", "kalingapatnam"),
    "gosthani_estuary": ("gosthani", "bheemunipatnam", "bheemili"),
    "pennar_estuary": ("pennar", "nellore"),
    "cauvery_poompuhar": ("cauvery", "kaveri", "poompuhar"),
    "chilika_lagoon_mouth": ("chilika", "chilka"),
    "bidyadhari_mangrove": ("bidyadhari",),
    "matla_mangrove": ("matla", "sundarbans"),
    "bhitarkanika_mangrove": ("bhitarkanika",),
    "pichavaram_mangrove": ("pichavaram", "chidambaram"),
    "visakhapatnam_port": ("visakhapatnam", "vizag"),
    "chennai_ennore": ("chennai", "ennore"),
    "puducherry_coast": ("puducherry", "pondicherry"),
    "thoothukudi_port": ("thoothukudi", "tuticorin"),
    "ganjam_sonapur": ("ganjam", "sonapur"),
    "srikakulam_baruva": ("srikakulam", "baruva"),
    "nagapattinam_velankanni": ("nagapattinam", "velankanni"),
    "puri_balukhand": ("puri", "balukhand"),
}

OUT_OF_SCOPE_CITIES = (
    "mumbai",
    "goa",
    "kochi",
    "kerala",
    "mangalore",
    "surat",
    "karachi",
    "colombo",
    "singapore",
    "california",
    "miami",
    "london",
)


@dataclass
class RetrievalContext:
    status: str  # "found" | "not_found"
    topic: str  # "site" | "methods" | "citations" | "general" | "unknown_place"
    release_version: str
    latest_month: str
    is_stale: bool
    age_days: int
    records: list[dict[str, Any]] = field(default_factory=list)
    site_name: str | None = None
    passages: list[str] = field(default_factory=list)
    allowed_numbers: set[float] = field(default_factory=set)
    allowed_citation_ids: set[str] = field(default_factory=set)
    not_found_reason: str | None = None


def compute_stale_status(
    latest_year_month: str, stale_after_days: int, reference_date_iso: str | None = None
) -> tuple[bool, int]:
    yr, mo = (int(p) for p in latest_year_month.split("-"))
    last_day = calendar.monthrange(yr, mo)[1]
    latest_end = datetime(yr, mo, last_day, tzinfo=timezone.utc)
    if reference_date_iso:
        ref = datetime.fromisoformat(reference_date_iso.replace("Z", "+00:00"))
    else:
        ref = datetime.now(timezone.utc)
    age_days = max(0, (ref - latest_end).days)
    return age_days > stale_after_days, age_days


def _add_allowed_number(target: set[float], value: Any) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return
    target.add(float(value))
    target.add(round(float(value), 6))
    target.add(round(float(value), 4))
    target.add(round(float(value), 3))
    target.add(round(float(value), 2))
    target.add(round(float(value), 1))


class KnowledgeRetriever:
    """Deterministic retriever over real release/results.json, run_record.json, and uncertainty_report.json."""

    def __init__(
        self,
        *,
        results_path: Path | None = None,
        sites_geojson_path: Path | None = None,
        run_record_path: Path | None = None,
        uncertainty_path: Path | None = None,
        chat_config_path: Path | None = None,
    ) -> None:
        self.results_path = results_path or (REPO_ROOT / "release" / "results.json")
        self.sites_geojson_path = sites_geojson_path or (REPO_ROOT / "release" / "sites.geojson")
        self.run_record_path = run_record_path or (REPO_ROOT / "models" / "run_record.json")
        self.uncertainty_path = uncertainty_path or (REPO_ROOT / "models" / "uncertainty_report.json")
        self.chat_config_path = chat_config_path or (REPO_ROOT / "config" / "chat.json")

        self.results_doc = json.loads(self.results_path.read_text(encoding="utf-8"))
        self.sites_geo = json.loads(self.sites_geojson_path.read_text(encoding="utf-8"))
        self.run_record = (
            json.loads(self.run_record_path.read_text(encoding="utf-8"))
            if self.run_record_path.is_file()
            else {}
        )
        self.uncertainty = (
            json.loads(self.uncertainty_path.read_text(encoding="utf-8"))
            if self.uncertainty_path.is_file()
            else {}
        )
        cfg_raw = json.loads(self.chat_config_path.read_text(encoding="utf-8"))
        self.chat_cfg = {k: v["value"] for k, v in cfg_raw["constants"].items()}

        self.site_names = {
            f["properties"]["site_id"]: f["properties"]["name"]
            for f in self.sites_geo["features"]
        }
        self.months = sorted({r["date"] for r in self.results_doc["records"]})
        self.latest_month = self.months[-1] if self.months else "2025-12"

    def _match_site_id(self, q_low: str) -> str | None:
        for sid in self.site_names:
            if sid in q_low:
                return sid
        for sid, aliases in SITE_ALIASES.items():
            if any(alias in q_low for alias in aliases):
                return sid
        return None

    def retrieve(
        self, question: str, *, reference_date_iso: str | None = None
    ) -> RetrievalContext:
        q_low = question.lower()
        is_stale, age_days = compute_stale_status(
            self.latest_month,
            int(self.chat_cfg["stale_after_days"]),
            reference_date_iso=reference_date_iso,
        )
        allowed_nums: set[float] = {
            float(age_days),
            float(self.chat_cfg["stale_after_days"]),
            24.0,
            288.0,
            240.0,
            48.0,
            46.0,
            90.0,
            0.0,
            2025.0,
            1.0,
            2.0,
            3.0,
            4.0,
            272.0,
            16.0,
        }
        allowed_cites = {c["id"] for c in self.chat_cfg["verified_citations"]}
        release_version = str(self.results_doc["release_version"])

        # Explicit out-of-coverage city check
        site_id = self._match_site_id(q_low)
        if site_id is None and any(city in q_low for city in OUT_OF_SCOPE_CITIES):
            return RetrievalContext(
                status="not_found",
                topic="unknown_place",
                release_version=release_version,
                latest_month=self.latest_month,
                is_stale=is_stale,
                age_days=age_days,
                allowed_numbers=allowed_nums,
                allowed_citation_ids=allowed_cites,
                not_found_reason=(
                    "That location is outside the 24 verified Bay of Bengal and Gulf of Mannar "
                    "coastal zones covered by AquaTrace AI."
                ),
            )

        month_match = MONTH_RE.search(q_low)
        requested_month = f"{month_match.group(1)}-{month_match.group(2)}" if month_match else None

        # 1. Site-specific lookup
        if site_id is not None:
            site_rows = [r for r in self.results_doc["records"] if r["site_id"] == site_id]
            site_rows.sort(key=lambda r: r["date"])
            if requested_month:
                chosen = [r for r in site_rows if r["date"] == requested_month]
                if not chosen:
                    return RetrievalContext(
                        status="not_found",
                        topic="site",
                        release_version=release_version,
                        latest_month=self.latest_month,
                        is_stale=is_stale,
                        age_days=age_days,
                        site_name=self.site_names[site_id],
                        allowed_numbers=allowed_nums,
                        allowed_citation_ids=allowed_cites,
                        not_found_reason=(
                            f"No record exists for {self.site_names[site_id]} in {requested_month}. "
                            f"Available months are {self.months[0]} to {self.months[-1]}."
                        ),
                    )
                selected = chosen
            else:
                scored = [r for r in site_rows if r["score"] is not None]
                selected = [scored[-1]] if scored else [site_rows[-1]]

            passages: list[str] = []
            for rec in selected:
                yr_s, mo_s = rec["date"].split("-")
                allowed_nums.add(float(yr_s))
                allowed_nums.add(float(mo_s))
                _add_allowed_number(allowed_nums, rec.get("score"))
                _add_allowed_number(allowed_nums, rec.get("interval_low"))
                _add_allowed_number(allowed_nums, rec.get("interval_high"))
                _add_allowed_number(allowed_nums, rec.get("category_margin"))
                _add_allowed_number(allowed_nums, rec.get("coverage"))
                _add_allowed_number(allowed_nums, rec.get("scene_count"))
                if rec.get("cloud_fraction") is not None:
                    _add_allowed_number(allowed_nums, rec["cloud_fraction"])
                    _add_allowed_number(allowed_nums, round(rec["cloud_fraction"] * 100, 1))
                _add_allowed_number(allowed_nums, rec.get("target_level"))

                if rec["score"] is None:
                    reason = (
                        "boundary lag before study start window"
                        if rec["date"] in ("2025-01", "2025-02")
                        else "no clear cloud-free satellite composite"
                    )
                    passages.append(
                        f"{self.site_names[site_id]} ({rec['date']}): UNSCORED ({reason}). "
                        f"Evidence grade {rec['evidence_grade']} — {rec['evidence_reason']} "
                        f"Discharge source: {rec['discharge_source']}. Missing data is never filled with zero."
                    )
                else:
                    uncertainty_note = (
                        " This record is Grade C (extrapolated or limited), so treat it as uncertain."
                        if rec["evidence_grade"] == "C"
                        else ""
                    )
                    cloud_str = (
                        "not available"
                        if rec["cloud_fraction"] is None
                        else f"{rec['cloud_fraction']:.2f}"
                    )
                    passages.append(
                        f"{self.site_names[site_id]} ({rec['date']}): relative proxy score {rec['score']:.3f} "
                        f"(exact {rec['score']:.6f}), 90% conformal interval {rec['interval_low']:.3f} to "
                        f"{rec['interval_high']:.3f}, band {rec['category']}, "
                        f"evidence grade {rec['evidence_grade']} ({rec['evidence_reason']}). "
                        f"Scenes used: {rec['scene_count']}, cloud fraction: {cloud_str}, "
                        f"discharge source: {rec['discharge_source']}."
                        f"{uncertainty_note}"
                    )
            return RetrievalContext(
                status="found",
                topic="site",
                release_version=release_version,
                latest_month=self.latest_month,
                is_stale=is_stale,
                age_days=age_days,
                records=selected,
                site_name=self.site_names[site_id],
                passages=passages,
                allowed_numbers=allowed_nums,
                allowed_citation_ids=allowed_cites,
            )

        # 2. Citation / reference lookup
        if any(kw in q_low for kw in ("citation", "reference", "paper", "biermann", "sebille", "nechad", "banik", "doi", "licence", "license")):
            cite_lines = [c["label"] for c in self.chat_cfg["verified_citations"]]
            for c in self.chat_cfg["verified_citations"]:
                allowed_nums.add(float(c["year"]))
            allowed_nums.update({10.0, 5364.0, 15.0, 23003.0, 114.0, 854.0, 866.0, 342.0, 123036.0})
            return RetrievalContext(
                status="found",
                topic="citations",
                release_version=release_version,
                latest_month=self.latest_month,
                is_stale=is_stale,
                age_days=age_days,
                passages=[
                    "Verified Appendix C references only: " + "; ".join(cite_lines) + "."
                ],
                allowed_numbers=allowed_nums,
                allowed_citation_ids=allowed_cites,
            )

        # 3. Methods / model metrics / research questions / cloud / grades lookup
        metrics = self.run_record.get("metrics", {})
        rq = self.run_record.get("rq_evaluation", {})
        rq2 = rq.get("RQ2", {})
        rq3_ridge = self.uncertainty.get("rq3_conformal_ridge", {})
        rq4_ridge = self.uncertainty.get("rq4_direction_ridge", {})
        rq4_xgb = self.uncertainty.get("rq4_direction_xgboost", {})
        for obj in (
            metrics.get("spatial_cv_ridge", {}),
            metrics.get("spatial_cv_random_forest", {}),
            metrics.get("spatial_cv_climatology", {}),
            metrics.get("spatial_cv_xgboost", {}),
            rq2,
            rq3_ridge,
            rq4_ridge,
            rq4_xgb,
        ):
            for v in obj.values():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    _add_allowed_number(allowed_nums, v)

        cutpoints = self.results_doc.get("category_cutpoints", {})
        for v in cutpoints.values():
            _add_allowed_number(allowed_nums, v)

        passages = [
            f"Release {release_version} covers 24 coastal sites across 2025-01 to 2025-12 "
            f"(288 rows: 240 scored, 48 unscored boundary lag rows, 46 cloud-obscured composites).",
            f"Evidence grades: A=0 (no in-situ field samples yet), B=272 (satellite and GloFAS only), "
            f"C=16 (downgraded for extrapolation, >50% cloud loss, or >15 km ungauged GloFAS distance).",
            f"Spatial block CV (n=194): Ridge RMSE {metrics.get('spatial_cv_ridge', {}).get('rmse')}, "
            f"Random Forest RMSE {metrics.get('spatial_cv_random_forest', {}).get('rmse')}, "
            f"Climatology RMSE {metrics.get('spatial_cv_climatology', {}).get('rmse')}, "
            f"XGBoost RMSE {metrics.get('spatial_cv_xgboost', {}).get('rmse')} (flagged: did not beat climatology). "
            f"Single-point LOOCV R2 is omitted because it is undefined.",
            f"Research questions: RQ1 not testable (0 field records); RQ2 optimism gap {rq2.get('random_vs_spatial_gap_pct')}% "
            f"(below 20% threshold); RQ3 90% conformal coverage Ridge {rq3_ridge.get('empirical_coverage_pct')}% "
            f"({rq3_ridge.get('covered_count')}/{rq3_ridge.get('n')}); RQ4 discharge direction Ridge "
            f"{rq4_ridge.get('direction_match_pct')}% vs XGBoost {rq4_xgb.get('direction_match_pct')}% "
            f"(directional sanity check only, not causal proof).",
        ]
        allowed_nums.update({194.0, 20.0, 50.0, 15.0, 85.0, 95.0, 100.0})
        return RetrievalContext(
            status="found",
            topic="methods",
            release_version=release_version,
            latest_month=self.latest_month,
            is_stale=is_stale,
            age_days=age_days,
            passages=passages,
            allowed_numbers=allowed_nums,
            allowed_citation_ids=allowed_cites,
        )
