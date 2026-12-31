"""B4 Sentinel-2 L2A cloud masking, monthly compositing, and spectral indices.

Pure, deterministic Python 3.12 stdlib implementation (DEC-018, DEC-031):
- Zero random-number generators and zero hardcoded site data.
- Never replaces masked/missing pixels or zero denominators with 0 (uses NaN/None).
- Never clips out-of-range indices silently; records explicit quality flags.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import statistics
from typing import Any

DEFAULT_EXCLUDED_SCL = frozenset({0, 1, 3, 8, 9, 10, 11})
CLOUD_SCL_CLASSES = frozenset({3, 8, 9, 10, 11})
REQUIRED_INDEX_BANDS = ("B03", "B04", "B05", "B08")


@dataclass(frozen=True)
class MaskedScene:
    scene_id: str
    site_id: str
    month: str  # YYYY-MM
    bands: dict[str, list[float | None]]
    valid_pixel_fraction: float
    cloud_fraction: float
    kept: bool
    dropped_reason: str | None


@dataclass(frozen=True)
class MonthlyComposite:
    site_id: str
    month: str  # YYYY-MM
    scene_count: int
    valid_pixel_fraction: float | None
    cloud_threshold_used: float
    bands: dict[str, float | None]
    missing_reason: str
    source_stac_sha256: str


def scale_l2a_dn(
    dn: float | None,
    *,
    boa_add_offset: float,
    scale_factor: float = 10000.0,
) -> float | None:
    """Convert Sentinel-2 L2A digital number to surface reflectance using metadata offset."""
    if dn is None or not math.isfinite(dn):
        return None
    if scale_factor <= 0:
        raise ValueError("scale_factor must be > 0")
    return (dn + boa_add_offset) / scale_factor


def mask_scene_scl(
    *,
    scene_id: str,
    site_id: str,
    month: str,
    bands: dict[str, list[float | None]],
    scl: list[int],
    excluded_classes: set[int] | frozenset[int] = DEFAULT_EXCLUDED_SCL,
    max_cloud_fraction: float = 0.40,
) -> MaskedScene:
    """Apply ESA Sentinel-2 L2A SCL mask to aligned pixel arrays for one scene."""
    n = len(scl)
    if n == 0:
        raise ValueError(f"Scene {scene_id} has empty SCL pixel array")
    for bname, vals in bands.items():
        if len(vals) != n:
            raise ValueError(f"Band {bname} length {len(vals)} != SCL length {n}")

    valid_mask = [cls not in excluded_classes for cls in scl]
    cloud_count = sum(1 for cls in scl if cls in CLOUD_SCL_CLASSES)
    valid_count = sum(1 for ok in valid_mask if ok)

    valid_frac = valid_count / n
    cloud_frac = cloud_count / n

    masked_bands: dict[str, list[float | None]] = {}
    for bname, vals in bands.items():
        masked_bands[bname] = [
            v if (ok and v is not None and math.isfinite(v)) else None
            for v, ok in zip(vals, valid_mask)
        ]

    kept = cloud_frac <= max_cloud_fraction and valid_count > 0
    if cloud_frac > max_cloud_fraction:
        reason: str | None = "cloud_fraction_exceeds_threshold"
    elif valid_count == 0:
        reason = "no_valid_pixels_after_scl_mask"
    else:
        reason = None

    return MaskedScene(
        scene_id=scene_id,
        site_id=site_id,
        month=month,
        bands=masked_bands,
        valid_pixel_fraction=valid_frac,
        cloud_fraction=cloud_frac,
        kept=kept,
        dropped_reason=reason,
    )


def composite_monthly_median(
    scenes: list[MaskedScene],
    *,
    site_id: str,
    months: list[str],
    band_names: tuple[str, ...] = ("B02", "B03", "B04", "B05", "B08", "B8A", "B11"),
    cloud_threshold: float = 0.40,
    source_stac_sha256: str = "",
) -> list[MonthlyComposite]:
    """Build deterministic monthly median composites without filling empty months."""
    composites: list[MonthlyComposite] = []
    for month in months:
        kept_scenes = [
            s for s in scenes if s.site_id == site_id and s.month == month and s.kept
        ]
        if not kept_scenes:
            composites.append(
                MonthlyComposite(
                    site_id=site_id,
                    month=month,
                    scene_count=0,
                    valid_pixel_fraction=None,
                    cloud_threshold_used=cloud_threshold,
                    bands={b: None for b in band_names},
                    missing_reason="no_valid_scene_after_cloud_mask",
                    source_stac_sha256=source_stac_sha256,
                )
            )
            continue

        band_medians: dict[str, float | None] = {}
        for b in band_names:
            valid_vals = [
                v
                for s in kept_scenes
                for v in s.bands.get(b, [])
                if v is not None and math.isfinite(v)
            ]
            band_medians[b] = float(statistics.median(valid_vals)) if valid_vals else None

        mean_valid_frac = sum(s.valid_pixel_fraction for s in kept_scenes) / len(kept_scenes)
        composites.append(
            MonthlyComposite(
                site_id=site_id,
                month=month,
                scene_count=len(kept_scenes),
                valid_pixel_fraction=mean_valid_frac,
                cloud_threshold_used=cloud_threshold,
                bands=band_medians,
                missing_reason="",
                source_stac_sha256=source_stac_sha256,
            )
        )
    return composites


def _safe_nd(a: float | None, b: float | None) -> float:
    if a is None or b is None or not math.isfinite(a) or not math.isfinite(b):
        return math.nan
    denom = a + b
    if denom == 0.0:
        return math.nan
    return (a - b) / denom


def _safe_ratio(num: float | None, den: float | None) -> float:
    if num is None or den is None or not math.isfinite(num) or not math.isfinite(den):
        return math.nan
    if den == 0.0:
        return math.nan
    return num / den


def compute_spectral_indices(bands: dict[str, float | None]) -> dict[str, Any]:
    """Compute NDVI, NDWI, raw turbidity proxies (B04, B04/B03), and NDCI.

    Zero denominators return NaN (never 0). Out-of-range values are flagged in
    'flags' rather than silently clipped.
    """
    b03 = bands.get("B03")
    b04 = bands.get("B04")
    b05 = bands.get("B05")
    b08 = bands.get("B08")

    ndvi = _safe_nd(b08, b04)
    ndwi = _safe_nd(b03, b08)
    ndci = _safe_nd(b05, b04)
    turb_red = float(b04) if (b04 is not None and math.isfinite(b04)) else math.nan
    turb_ratio = _safe_ratio(b04, b03)

    flags: list[str] = []
    for name, val in (("ndvi", ndvi), ("ndwi", ndwi), ("ndci", ndci)):
        if math.isfinite(val) and not (-1.0 <= val <= 1.0):
            flags.append(f"{name}_out_of_range")
    if math.isfinite(turb_red) and not (0.0 <= turb_red <= 1.0):
        flags.append("turbidity_red_out_of_range")
    if math.isfinite(turb_ratio) and turb_ratio < 0.0:
        flags.append("turbidity_ratio_negative")

    return {
        "ndvi": ndvi,
        "ndwi": ndwi,
        "turbidity_red": turb_red,
        "turbidity_ratio_b04_b03": turb_ratio,
        "ndci": ndci,
        "flags": flags,
    }
