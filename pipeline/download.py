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


def default_provider_fetch(req: DownloadRequest, temp_path: Path) -> None:
    """Lazy real-provider adapter. Never called in dry-run mode or unit tests.

    Requires H3 credentials in environment variables and optional provider
    libraries (cdsapi / pystac-client) hash-locked before real downloads run.
    """
    if req.provider in ("cds_era5", "ewds_glofas"):
        if not os.environ.get("CDSAPI_KEY"):
            raise RuntimeError("Missing CDSAPI_KEY environment variable (H3).")
        try:
            import cdsapi  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "cdsapi is not installed; add and lock it in requirements.lock before real downloads."
            ) from exc
        if req.provider == "ewds_glofas":
            url = os.environ.get("EWDSAPI_URL", "https://ewds.climate.copernicus.eu/api")
        else:
            url = os.environ.get("CDSAPI_URL", "https://cds.climate.copernicus.eu/api")
        client = cdsapi.Client(url=url, key=os.environ["CDSAPI_KEY"])
        client.retrieve(req.product_name, req.parameters, str(temp_path))
        return

    if req.provider == "cdse_stac":
        try:
            import pystac_client  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "pystac-client is not installed; add and lock it in requirements.lock before real downloads."
            ) from exc
        _ = pystac_client
        raise RuntimeError(
            "CDSE authenticated asset download adapter awaits H3 credentials and explicit 'run the download' approval."
        )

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
