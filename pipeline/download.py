"""B3 real-data download planner and fail-closed runner (Pipeline Stage 1).

Rules (DEC-018, DEC-027):
- Dry-run mode performs ZERO network calls and writes ZERO files.
- Real downloads run only when explicitly invoked with dry_run=False and valid
  provider credentials read solely from environment variables.
- Any failure deletes any partial file, writes a failure record JSON, and raises
  DownloadFailedError. Never writes zeros, defaults, or placeholder files.
- No random-number generator and no hardcoded satellite/discharge numeric values.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any, Callable

from pipeline.provenance import (
    compute_sha256,
    redact_params,
    write_failure_record,
    write_missing_record,
    write_provenance_record,
)

CDS_ERA5_URL = "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-monthly-means"
EWDS_GLOFAS_URL = "https://ewds.climate.copernicus.eu/datasets/cems-glofas-historical"
CDSE_STAC_URL = "https://catalogue.dataspace.copernicus.eu/stac"
GAUGE_PORTAL_URL = "https://indiawris.gov.in/"


class DownloadFailedError(RuntimeError):
    """Raised when a download fails and the pipeline must stop."""


@dataclass(frozen=True)
class DownloadRequest:
    request_id: str
    provider: str
    source_url: str
    product_name: str
    product_version: str
    licence_and_attribution: str
    target_rel_path: str
    parameters: dict[str, Any]
    missing_reason: str | None = None


def build_download_plan(
    sites: list[dict[str, str]],
    *,
    start_date: str,
    end_date: str,
    gauge_access_sites: set[str] | None = None,
) -> list[DownloadRequest]:
    """Construct the deterministic request plan for all supplied site rows."""
    granted = gauge_access_sites or set()
    plan: list[DownloadRequest] = []

    for row in sites:
        site_id = row["site_id"].strip()
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        buf_deg_note = f"{row['buffer_km']}km_buffer"

        plan.append(
            DownloadRequest(
                request_id=f"{site_id}_era5_{start_date}_{end_date}",
                provider="cds_era5",
                source_url=CDS_ERA5_URL,
                product_name="reanalysis-era5-single-levels-monthly-means",
                product_version="ERA5",
                licence_and_attribution="Copernicus Climate Change Service (CC BY 4.0 / C3S licence)",
                target_rel_path=f"era5/{site_id}_{start_date}_{end_date}.nc",
                parameters={
                    "site_id": site_id,
                    "latitude": lat,
                    "longitude": lon,
                    "start_date": start_date,
                    "end_date": end_date,
                    "spatial_extent": buf_deg_note,
                },
            )
        )

        plan.append(
            DownloadRequest(
                request_id=f"{site_id}_glofas_{start_date}_{end_date}",
                provider="ewds_glofas",
                source_url=EWDS_GLOFAS_URL,
                product_name="cems-glofas-historical",
                product_version="GloFAS v4",
                licence_and_attribution="Copernicus Emergency Management Service (CEMS-FLOODS licence)",
                target_rel_path=f"glofas/{site_id}_{start_date}_{end_date}.nc",
                parameters={
                    "site_id": site_id,
                    "latitude": lat,
                    "longitude": lon,
                    "start_date": start_date,
                    "end_date": end_date,
                },
            )
        )

        plan.append(
            DownloadRequest(
                request_id=f"{site_id}_s2l2a_{start_date}_{end_date}",
                provider="cdse_stac",
                source_url=CDSE_STAC_URL,
                product_name="SENTINEL-2_L2A_with_SCL",
                product_version="L2A",
                licence_and_attribution="Contains modified Copernicus Sentinel data (ESA)",
                target_rel_path=f"sentinel2/{site_id}_{start_date}_{end_date}.json",
                parameters={
                    "site_id": site_id,
                    "latitude": lat,
                    "longitude": lon,
                    "buffer_km": float(row["buffer_km"]),
                    "start_date": start_date,
                    "end_date": end_date,
                    "include_scl": True,
                },
            )
        )

        if site_id in granted:
            plan.append(
                DownloadRequest(
                    request_id=f"{site_id}_gauge_{start_date}_{end_date}",
                    provider="river_gauge",
                    source_url=GAUGE_PORTAL_URL,
                    product_name="india_wris_or_grdc_gauge",
                    product_version="verified_access",
                    licence_and_attribution="India-WRIS / GRDC (terms recorded per station)",
                    target_rel_path=f"gauges/{site_id}_{start_date}_{end_date}.csv",
                    parameters={
                        "site_id": site_id,
                        "start_date": start_date,
                        "end_date": end_date,
                    },
                )
            )
        else:
            plan.append(
                DownloadRequest(
                    request_id=f"{site_id}_gauge_{start_date}_{end_date}",
                    provider="river_gauge",
                    source_url=GAUGE_PORTAL_URL,
                    product_name="india_wris_or_grdc_gauge",
                    product_version="unavailable",
                    licence_and_attribution="N/A — no gauge access granted",
                    target_rel_path=f"gauges/{site_id}_{start_date}_{end_date}.csv",
                    parameters={
                        "site_id": site_id,
                        "start_date": start_date,
                        "end_date": end_date,
                    },
                    missing_reason="no_gauge_access",
                )
            )

    return plan


def _months_in_range(start_date: str, end_date: str) -> tuple[list[str], list[str]]:
    start_year, start_month = int(start_date[:4]), int(start_date[5:7])
    end_year, end_month = int(end_date[:4]), int(end_date[5:7])
    years = [str(y) for y in range(start_year, end_year + 1)]
    if start_year == end_year:
        months = [f"{m:02d}" for m in range(start_month, end_month + 1)]
    else:
        months = [f"{m:02d}" for m in range(1, 13)]
    return years, months


def _site_bbox_wsen(lat: float, lon: float, buffer_km: float) -> list[float]:
    import math

    dlat = buffer_km / 111.0
    dlon = buffer_km / max(111.0 * math.cos(math.radians(lat)), 1e-6)
    return [
        round(lon - dlon, 5),
        round(lat - dlat, 5),
        round(lon + dlon, 5),
        round(lat + dlat, 5),
    ]


def build_regional_download_plan(
    sites: list[dict[str, str]],
    *,
    start_date: str,
    end_date: str,
    regional_bbox_nwse: list[float],
    gauge_access_sites: set[str] | None = None,
) -> list[DownloadRequest]:
    """Construct compact B3 plan: 1 ERA5 box + 1 GloFAS box + 24 CDSE STAC searches.

    Avoids 48 separate CDS/EWDS queue jobs and keeps total storage small (MBs, not GBs):
    Sentinel-2 stores STAC item metadata + asset URLs JSON rather than full 800 MB .SAFE archives.
    """
    granted = gauge_access_sites or set()
    years, months = _months_in_range(start_date, end_date)
    days = [f"{d:02d}" for d in range(1, 32)]
    plan: list[DownloadRequest] = [
        DownloadRequest(
            request_id=f"bay_of_bengal_era5_{start_date}_{end_date}",
            provider="cds_era5",
            source_url=CDS_ERA5_URL,
            product_name="reanalysis-era5-single-levels-monthly-means",
            product_version="ERA5",
            licence_and_attribution="Copernicus Climate Change Service (CC BY 4.0 / C3S licence)",
            target_rel_path=f"era5/bay_of_bengal_{start_date}_{end_date}.nc",
            parameters={
                "product_type": ["monthly_averaged_reanalysis"],
                "variable": [
                    "2m_temperature",
                    "10m_u_component_of_wind",
                    "10m_v_component_of_wind",
                    "total_precipitation",
                ],
                "year": years,
                "month": months,
                "time": ["00:00"],
                "area": regional_bbox_nwse,
                "data_format": "netcdf",
                "download_format": "unarchived",
            },
        ),
        DownloadRequest(
            request_id=f"bay_of_bengal_glofas_{start_date}_{end_date}",
            provider="ewds_glofas",
            source_url=EWDS_GLOFAS_URL,
            product_name="cems-glofas-historical",
            product_version="GloFAS v4.0",
            licence_and_attribution="Copernicus Emergency Management Service (CEMS-FLOODS licence)",
            target_rel_path=f"glofas/bay_of_bengal_{start_date}_{end_date}.nc",
            parameters={
                "system_version": ["version_4_0"],
                "hydrological_model": ["lisflood"],
                "product_type": ["consolidated"],
                "timespan": ["time_mean"],
                "variable": ["average_river_discharge_in_the_last_24_hours"],
                "year": years,
                "month": months,
                "day": days,
                "area": regional_bbox_nwse,
                "data_format": "netcdf",
                "download_format": "unarchived",
            },
        ),
    ]

    for row in sites:
        site_id = row["site_id"].strip()
        lat = float(row["latitude"])
        lon = float(row["longitude"])
        buf_km = float(row["buffer_km"])
        plan.append(
            DownloadRequest(
                request_id=f"{site_id}_s2l2a_stac_{start_date}_{end_date}",
                provider="cdse_stac",
                source_url=CDSE_STAC_URL,
                product_name="sentinel-2-l2a",
                product_version="L2A_STAC_METADATA_WITH_SCL",
                licence_and_attribution="Contains modified Copernicus Sentinel data (ESA)",
                target_rel_path=f"sentinel2/{site_id}_{start_date}_{end_date}.stac.json",
                parameters={
                    "collections": ["sentinel-2-l2a"],
                    "bbox": _site_bbox_wsen(lat, lon, buf_km),
                    "datetime": f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
                    "site_id": site_id,
                    "include_scl": True,
                },
            )
        )
        if site_id not in granted:
            plan.append(
                DownloadRequest(
                    request_id=f"{site_id}_gauge_{start_date}_{end_date}",
                    provider="river_gauge",
                    source_url=GAUGE_PORTAL_URL,
                    product_name="india_wris_or_grdc_gauge",
                    product_version="unavailable",
                    licence_and_attribution="N/A — no gauge access granted",
                    target_rel_path=f"gauges/{site_id}_{start_date}_{end_date}.csv",
                    parameters={
                        "site_id": site_id,
                        "start_date": start_date,
                        "end_date": end_date,
                    },
                    missing_reason="no_gauge_access",
                )
            )

    return plan


_CDSE_TOKEN_CACHE: str | None = None


def _get_cdse_bearer_token() -> str | None:
    """Exchange CDSE_CLIENT_ID / CDSE_CLIENT_SECRET for an OAuth token once per run."""
    global _CDSE_TOKEN_CACHE
    if _CDSE_TOKEN_CACHE:
        return _CDSE_TOKEN_CACHE
    cid = os.environ.get("CDSE_CLIENT_ID", "").strip()
    secret = os.environ.get("CDSE_CLIENT_SECRET", "").strip()
    if not cid or not secret:
        return None
    import requests

    resp = requests.post(
        "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
        data={
            "client_id": cid,
            "client_secret": secret,
            "grant_type": "client_credentials",
        },
        timeout=30,
    )
    resp.raise_for_status()
    token = resp.json().get("access_token")
    if not token:
        raise RuntimeError("CDSE OAuth token endpoint returned no access_token.")
    _CDSE_TOKEN_CACHE = str(token)
    return _CDSE_TOKEN_CACHE


def _fetch_stac_pages_with_backoff(catalog: Any, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch STAC items using large pages (limit=100) and gentle 429 retry backoff."""
    import time
    from pystac_client.exceptions import APIError  # type: ignore[import-not-found]

    max_attempts = 4
    for attempt in range(1, max_attempts + 1):
        try:
            search = catalog.search(
                collections=params["collections"],
                bbox=params["bbox"],
                datetime=params["datetime"],
                limit=100,
            )
            items = [item.to_dict() for item in search.items()]
            time.sleep(1.5)
            return items
        except APIError as exc:
            is_rate_limited = "429" in str(exc) or "Rate limit" in str(exc)
            if not is_rate_limited or attempt == max_attempts:
                raise
            wait_s = 10 * attempt
            print(f"CDSE STAC 429 rate limit on attempt {attempt}/{max_attempts}; sleeping {wait_s}s...")
            time.sleep(wait_s)
    return []


def default_provider_fetch(req: DownloadRequest, temp_path: Path) -> None:
    """Lazy real-provider adapter. Never called in dry-run mode or unit tests.

    Reads credentials strictly from environment variables (never printed or logged).
    """
    if req.provider in ("cds_era5", "ewds_glofas"):
        api_key = os.environ.get("CDSAPI_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Missing CDSAPI_KEY environment variable (H3).")
        try:
            import cdsapi  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "cdsapi is not installed; install from requirements.lock."
            ) from exc
        if req.provider == "ewds_glofas":
            url = "https://ewds.climate.copernicus.eu/api"
        else:
            url = "https://cds.climate.copernicus.eu/api"
        client = cdsapi.Client(url=url, key=api_key)
        client.retrieve(req.product_name, req.parameters, str(temp_path))
        return

    if req.provider == "cdse_stac":
        import json

        try:
            from pystac_client import Client  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "pystac-client is not installed; install from requirements.lock."
            ) from exc
        token = _get_cdse_bearer_token()
        headers = {"Authorization": f"Bearer {token}"} if token else None
        catalog = Client.open(req.source_url, headers=headers)
        items = _fetch_stac_pages_with_backoff(catalog, req.parameters)
        payload = {
            "site_id": req.parameters["site_id"],
            "query": {
                "collections": req.parameters["collections"],
                "bbox": req.parameters["bbox"],
                "datetime": req.parameters["datetime"],
                "limit": 100,
            },
            "item_count": len(items),
            "items": items,
        }
        temp_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return

    raise RuntimeError(f"Unsupported or unconfigured provider: {req.provider}")


def run_downloads(
    plan: list[DownloadRequest],
    *,
    raw_dir: Path,
    provenance_dir: Path,
    downloader_commit_hash: str,
    dry_run: bool = True,
    fetch_fn: Callable[[DownloadRequest, Path], None] | None = None,
) -> dict[str, list[str]]:
    """Execute or dry-run a download plan with strict fail-closed provenance.

    Returns summary dict with keys: planned, downloaded, skipped_verified, missing.
    """
    summary: dict[str, list[str]] = {
        "planned": [],
        "downloaded": [],
        "skipped_verified": [],
        "missing": [],
    }

    if dry_run:
        for req in plan:
            safe_params = redact_params(req.parameters)
            tag = f"MISSING({req.missing_reason})" if req.missing_reason else req.provider
            summary["planned"].append(f"[{tag}] {req.request_id} -> {req.target_rel_path} {safe_params}")
        return summary

    fetcher = fetch_fn or default_provider_fetch

    for req in plan:
        if req.missing_reason:
            write_missing_record(
                provenance_dir,
                request_id=req.request_id,
                product_name=req.product_name,
                request_parameters=req.parameters,
                reason=req.missing_reason,
                downloader_commit_hash=downloader_commit_hash,
            )
            summary["missing"].append(req.request_id)
            continue

        final_path = raw_dir / req.target_rel_path
        temp_path = final_path.with_name(final_path.name + ".part")

        # Never overwrite an existing verified raw file; skip cleanly if identical record exists.
        if final_path.exists():
            rec_path = provenance_dir / f"{req.request_id}.provenance.json"
            if rec_path.exists():
                import json

                rec = json.loads(rec_path.read_text(encoding="utf-8"))
                if rec.get("sha256") == compute_sha256(final_path):
                    summary["skipped_verified"].append(req.request_id)
                    continue
            reason = f"Existing raw file found without matching provenance record: {req.target_rel_path}"
            write_failure_record(
                provenance_dir,
                request_id=req.request_id,
                source_url=req.source_url,
                product_name=req.product_name,
                request_parameters=req.parameters,
                reason=reason,
                deleted_partial_file=False,
                downloader_commit_hash=downloader_commit_hash,
            )
            raise DownloadFailedError(reason)

        final_path.parent.mkdir(parents=True, exist_ok=True)
        deleted_partial = False
        try:
            fetcher(req, temp_path)
            if not temp_path.exists() or temp_path.stat().st_size <= 0:
                raise RuntimeError("Provider returned an empty or missing file.")
            temp_path.replace(final_path)
            write_provenance_record(
                provenance_dir,
                request_id=req.request_id,
                source_url=req.source_url,
                product_name=req.product_name,
                product_version=req.product_version,
                request_parameters=req.parameters,
                licence_and_attribution=req.licence_and_attribution,
                raw_file=final_path,
                relative_file_path=req.target_rel_path,
                downloader_commit_hash=downloader_commit_hash,
            )
            summary["downloaded"].append(req.request_id)
        except Exception as exc:
            if temp_path.exists():
                temp_path.unlink()
                deleted_partial = True
            write_failure_record(
                provenance_dir,
                request_id=req.request_id,
                source_url=req.source_url,
                product_name=req.product_name,
                request_parameters=req.parameters,
                reason=f"{type(exc).__name__}: {exc}",
                deleted_partial_file=deleted_partial,
                downloader_commit_hash=downloader_commit_hash,
            )
            raise DownloadFailedError(
                f"Download failed for {req.request_id}: {type(exc).__name__}: {exc}"
            ) from exc

    return summary
