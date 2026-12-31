"""B4 unit tests on analytical reference values (FIXTURE, NOT DATA — DEC-018)."""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.satellite_indices import (
    composite_monthly_median,
    compute_spectral_indices,
    mask_scene_scl,
    scale_l2a_dn,
)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


config_schema = _load_module("config_schema_b4", REPO_ROOT / "config" / "schema.py")


def test_satellite_config_valid() -> None:
    doc = config_schema.validate_config_file(
        REPO_ROOT / "config" / "satellite.json",
        allow_pending=False,
    )
    assert doc["constants"]["max_cloud_fraction"]["value"] == 0.4
    assert doc["constants"]["cloud_sensitivity_thresholds"]["value"] == [0.2, 0.3, 0.4]


def test_scale_l2a_dn_applies_baseline_offset() -> None:
    # FIXTURE, NOT DATA: DN=2500 with baseline >= 04.00 offset -1000 -> 0.15
    assert math.isclose(scale_l2a_dn(2500.0, boa_add_offset=-1000.0), 0.15, abs_tol=1e-9)
    assert scale_l2a_dn(None, boa_add_offset=-1000.0) is None


def test_scl_mask_drops_clouds_and_preserves_valid_pixels() -> None:
    # FIXTURE, NOT DATA: 4 pixels, 1 cloud (class 9) -> cloud_fraction=0.25 (kept)
    kept_scene = mask_scene_scl(
        scene_id="FIXTURE_NOT_DATA_s1",
        site_id="FIXTURE_site",
        month="2025-01",
        bands={"B04": [0.1, 0.2, 0.9, 0.3]},
        scl=[6, 6, 9, 4],
        max_cloud_fraction=0.40,
    )
    assert kept_scene.kept is True
    assert kept_scene.dropped_reason is None
    assert math.isclose(kept_scene.cloud_fraction, 0.25, abs_tol=1e-9)
    assert math.isclose(kept_scene.valid_pixel_fraction, 0.75, abs_tol=1e-9)
    assert kept_scene.bands["B04"] == [0.1, 0.2, None, 0.3]

    # FIXTURE, NOT DATA: 3 of 5 pixels cloud/shadow -> 0.60 > 0.40 (dropped)
    dropped = mask_scene_scl(
        scene_id="FIXTURE_NOT_DATA_s2",
        site_id="FIXTURE_site",
        month="2025-07",
        bands={"B04": [0.1, 0.2, 0.3, 0.4, 0.5]},
        scl=[6, 3, 8, 9, 6],
        max_cloud_fraction=0.40,
    )
    assert dropped.kept is False
    assert dropped.dropped_reason == "cloud_fraction_exceeds_threshold"


def test_monthly_median_composite_and_empty_month_flag() -> None:
    # FIXTURE, NOT DATA
    s1 = mask_scene_scl(
        scene_id="FIXTURE_a",
        site_id="FIXTURE_site",
        month="2025-01",
        bands={"B03": [0.10, 0.20], "B04": [0.05, 0.15]},
        scl=[6, 6],
    )
    s2 = mask_scene_scl(
        scene_id="FIXTURE_b",
        site_id="FIXTURE_site",
        month="2025-01",
        bands={"B03": [0.30, 0.40], "B04": [0.25, 0.35]},
        scl=[6, 6],
    )
    comps = composite_monthly_median(
        [s1, s2],
        site_id="FIXTURE_site",
        months=["2025-01", "2025-07"],
        band_names=("B03", "B04"),
        source_stac_sha256="fixture-sha",
    )
    jan, jul = comps
    assert jan.scene_count == 2
    assert math.isclose(jan.bands["B03"], 0.25, abs_tol=1e-9)
    assert math.isclose(jan.bands["B04"], 0.20, abs_tol=1e-9)
    assert jan.missing_reason == ""

    assert jul.scene_count == 0
    assert jul.valid_pixel_fraction is None
    assert jul.bands["B03"] is None
    assert jul.missing_reason == "no_valid_scene_after_cloud_mask"


def test_spectral_indices_reference_values_and_edge_cases() -> None:
    # FIXTURE, NOT DATA: exact hand-calculated values
    res = compute_spectral_indices({"B03": 0.20, "B04": 0.10, "B05": 0.15, "B08": 0.30})
    assert math.isclose(res["ndvi"], 0.5, abs_tol=1e-6)  # (0.3-0.1)/(0.3+0.1)
    assert math.isclose(res["ndwi"], -0.2, abs_tol=1e-6)  # (0.2-0.3)/(0.2+0.3)
    assert math.isclose(res["ndci"], 0.2, abs_tol=1e-6)  # (0.15-0.1)/(0.15+0.1)
    assert math.isclose(res["turbidity_red"], 0.10, abs_tol=1e-6)
    assert math.isclose(res["turbidity_ratio_b04_b03"], 0.5, abs_tol=1e-6)
    assert res["flags"] == []

    # Zero denominator returns NaN (never 0)
    zero = compute_spectral_indices({"B03": 0.0, "B04": 0.0, "B05": 0.0, "B08": 0.0})
    assert math.isnan(zero["ndvi"])
    assert math.isnan(zero["ndwi"])
    assert math.isnan(zero["turbidity_ratio_b04_b03"])

    # Out-of-range flagged, never silently clipped
    bad = compute_spectral_indices({"B03": 0.2, "B04": -0.1, "B05": 0.1, "B08": 0.2})
    assert "ndvi_out_of_range" in bad["flags"]
    assert "turbidity_red_out_of_range" in bad["flags"]
