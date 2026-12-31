"""B2 site-table schema validator (Python 3.12 stdlib only, zero external deps).

Validates data/reference/sites.csv against the approved Word blueprint v1.0
Section 5.1 strata and Blueprint v2.0 Section 9 / B2 spec required columns.
"""

from __future__ import annotations

import csv
from datetime import date
import math
from pathlib import Path

REQUIRED_COLUMNS: tuple[str, ...] = (
    "site_id",
    "name",
    "stratum",
    "latitude",
    "longitude",
    "buffer_km",
    "nearest_gauge_or_glofas_cell",
    "distance_to_cell_km",
    "selection_reason",
    "source",
    "selection_date",
    "verified_against_imagery",
)

# Word blueprint v1.0 Section 5.1 strata and target counts (total = 24, DEC-019).
VALID_STRATA_COUNTS: dict[str, int] = {
    "large_river_mouth": 6,
    "estuary_or_creek": 6,
    "mangrove_coast": 4,
    "urban_open_coast": 4,
    "rural_open_coast": 4,
}

# Screening bounding box for Indian east coast, Gulf of Mannar (Thoothukudi port),
# and Sundarbans (WGS84, EPSG:4326). Widened LON_MIN from 79.0 to 78.0 per DEC-025
# so Thoothukudi port (~78.18 E) is covered while still excluding Arabian Sea sites
# (e.g., prototype Mumbai at ~72.8 E and Kochi at ~76.27 E).
LAT_MIN = 5.0
LAT_MAX = 24.5
LON_MIN = 78.0
LON_MAX = 93.0


class SiteTableValidationError(ValueError):
    """Raised when a site table violates the B2 schema."""


def _parse_finite_float(raw: str) -> float | None:
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    return val if math.isfinite(val) else None


def _is_iso_date(raw: str) -> bool:
    try:
        date.fromisoformat(raw.strip())
        return True
    except ValueError:
        return False


def validate_site_rows(
    fieldnames: list[str] | None,
    rows: list[dict[str, str]],
    *,
    allow_empty: bool = False,
    check_strata_counts: bool = False,
    source_name: str = "<sites>",
) -> list[str]:
    """Validate site-table header and rows. Returns error list (empty when valid)."""
    errors: list[str] = []

    if fieldnames is None:
        return [f"{source_name}: missing CSV header row"]

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
    if missing_cols:
        errors.append(f"{source_name}: missing required column(s): {missing_cols}")
        return errors

    if not rows:
        if not allow_empty:
            errors.append(f"{source_name}: site table has 0 rows (expected 24 approved sites)")
        return errors

    seen_ids: set[str] = set()
    stratum_counts: dict[str, int] = {k: 0 for k in VALID_STRATA_COUNTS}

    for idx, row in enumerate(rows, start=2):  # line 1 is header
        prefix = f"{source_name}: row {idx}"

        site_id = (row.get("site_id") or "").strip()
        if not site_id:
            errors.append(f"{prefix}: missing required 'site_id'")
        elif site_id in seen_ids:
            errors.append(f"{prefix}: duplicate site_id '{site_id}'")
        else:
            seen_ids.add(site_id)

        for req in ("name", "nearest_gauge_or_glofas_cell", "selection_reason", "source"):
            if not (row.get(req) or "").strip():
                errors.append(f"{prefix}: missing or empty required field '{req}'")

        stratum = (row.get("stratum") or "").strip()
        if stratum not in VALID_STRATA_COUNTS:
            errors.append(
                f"{prefix}: invalid stratum '{stratum}' "
                f"(allowed: {sorted(VALID_STRATA_COUNTS)})"
            )
        else:
            stratum_counts[stratum] += 1

        lat = _parse_finite_float(row.get("latitude", ""))
        if lat is None or not (LAT_MIN <= lat <= LAT_MAX):
            errors.append(
                f"{prefix}: latitude '{row.get('latitude')}' out of Bay of Bengal / "
                f"Sundarbans bounds [{LAT_MIN}, {LAT_MAX}]"
            )

        lon = _parse_finite_float(row.get("longitude", ""))
        if lon is None or not (LON_MIN <= lon <= LON_MAX):
            errors.append(
                f"{prefix}: longitude '{row.get('longitude')}' out of Bay of Bengal / "
                f"Sundarbans bounds [{LON_MIN}, {LON_MAX}]"
            )

        buf = _parse_finite_float(row.get("buffer_km", ""))
        if buf is None or buf <= 0:
            errors.append(f"{prefix}: buffer_km '{row.get('buffer_km')}' must be > 0")

        raw_dist = (row.get("distance_to_cell_km") or "").strip()
        cell_ref = (row.get("nearest_gauge_or_glofas_cell") or "").strip()
        if raw_dist == "" and cell_ref == "pending_glofas_grid_match":
            # DEC-028: honest empty distance until GloFAS NetCDF grid is downloaded in B3.
            pass
        else:
            dist = _parse_finite_float(raw_dist)
            if dist is None or dist < 0:
                errors.append(
                    f"{prefix}: distance_to_cell_km '{row.get('distance_to_cell_km')}' must be >= 0"
                )

        sel_date = (row.get("selection_date") or "").strip()
        if not _is_iso_date(sel_date):
            errors.append(
                f"{prefix}: selection_date '{sel_date}' must be ISO date YYYY-MM-DD"
            )

        verified = (row.get("verified_against_imagery") or "").strip().lower()
        if verified not in ("true", "false"):
            errors.append(
                f"{prefix}: verified_against_imagery '{row.get('verified_against_imagery')}' "
                f"must be 'true' or 'false'"
            )

    if check_strata_counts and stratum_counts != VALID_STRATA_COUNTS:
        errors.append(
            f"{source_name}: stratum counts {stratum_counts} do not match "
            f"DEC-019 target {VALID_STRATA_COUNTS}"
        )

    return errors


def validate_sites_csv(
    path: Path,
    *,
    allow_empty: bool = False,
    check_strata_counts: bool = False,
) -> list[dict[str, str]]:
    """Read and validate a sites CSV file, raising SiteTableValidationError on failure.

    Skips comment lines beginning with '#' so test fixtures can carry a
    'FIXTURE, NOT DATA' header comment cleanly.
    """
    raw_lines = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    reader = csv.DictReader(raw_lines)
    rows = list(reader)
    errors = validate_site_rows(
        reader.fieldnames,
        rows,
        allow_empty=allow_empty,
        check_strata_counts=check_strata_counts,
        source_name=path.name,
    )
    if errors:
        raise SiteTableValidationError("\n".join(errors))
    return rows
