"""Tests for --scope ewds, ARCO-ERA5 backup fetcher metadata, and 2021-2026 master notebook (DEC-065)."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

from models.colab_fetch_arco_era5 import (
    ARCO_VARS,
    build_arco_request_metadata,
    date_window_for_year,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_b3_ewds_scope_dry_run_plans_only_glofas() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "ci/run_b3_download.py",
            "--dry-run",
            "--scope",
            "ewds",
            "--year",
            "2022",
            "--end-month",
            "12",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "window: 2022-01-01..2022-12-31" in proc.stdout
    assert "Planned items: 1" in proc.stdout
    assert "glofas" in proc.stdout.lower()


def test_arco_era5_metadata_and_dry_run() -> None:
    start_d, end_d = date_window_for_year(2026, 11)
    assert start_d == "2026-01-01"
    assert end_d == "2026-11-30"

    meta = build_arco_request_metadata(
        year=2024,
        end_month=12,
        bbox_nwse=[23.0, 77.5, 8.0, 89.5],
    )
    assert meta["request_id"] == "bay_of_bengal_era5_2024-01-01_2024-12-31"
    assert meta["relative_file_path"] == "era5/bay_of_bengal_2024-01-01_2024-12-31.nc"
    assert set(ARCO_VARS.values()) == {"t2m", "u10", "v10", "tp"}
    assert "* 24.0" in meta["parameters"]["tp_conversion"]

    proc = subprocess.run(
        [sys.executable, "models/colab_fetch_arco_era5.py", "--dry-run", "--year", "2022", "--end-month", "12"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    parsed = json.loads(proc.stdout)
    assert parsed["request_id"] == "bay_of_bengal_era5_2022-01-01_2022-12-31"


def test_master_notebook_valid_json_and_python_cells() -> None:
    nb_path = REPO_ROOT / "models" / "AquaTrace_2021_2026_Run.ipynb"
    assert nb_path.is_file()
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) >= 6
    for cell in code_cells:
        src = "".join(cell["source"])
        ast.parse(src, filename=cell["id"])


def test_export_ridge_bundle_includes_all_required_library_versions() -> None:
    src = (REPO_ROOT / "models" / "colab_export_ridge_bundle.py").read_text(encoding="utf-8")
    for lib in ('"python"', '"numpy"', '"pandas"', '"scikit-learn"', '"xgboost"'):
        assert lib in src, f"Missing {lib} in colab_export_ridge_bundle.py library_versions"
