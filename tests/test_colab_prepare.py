"""Unit tests for models/colab_prepare_dataset.py helpers (zero network, FIXTURE, NOT DATA)."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from models.colab_prepare_dataset import (
    build_scl_masked_evalscript,
    get_cdse_token,
    verify_b3_checksum,
)


def test_evalscript_excludes_all_config_scl_classes() -> None:
    sat_cfg = json.loads((REPO_ROOT / "config" / "satellite.json").read_text(encoding="utf-8"))
    excluded = sat_cfg["constants"]["excluded_scl_classes"]["value"]
    script = build_scl_masked_evalscript(excluded)
    assert "REFLECTANCE" in script
    assert "dataMask" in script
    assert '"B05"' in script
    assert "bands: 5" in script
    for cls in excluded:
        assert f"samples.SCL !== {int(cls)}" in script


def test_compute_spectral_indices_contract_matches_extractor() -> None:
    # FIXTURE, NOT DATA: guards against key mismatches between B4 and Colab extractor
    from pipeline.satellite_indices import compute_spectral_indices

    out = compute_spectral_indices({"B02": 0.05, "B03": 0.08, "B04": 0.12, "B05": 0.16, "B08": 0.04})
    for key in ("ndvi", "ndwi", "turbidity_red", "turbidity_ratio_b04_b03", "ndci", "flags"):
        assert key in out


def test_verify_b3_checksum_passes_and_rejects_mismatch(tmp_path: Path) -> None:
    # FIXTURE, NOT DATA
    data_file = tmp_path / "FIXTURE_file.bin"
    data_file.write_bytes(b"FIXTURE_NOT_DATA_BYTES")
    good_sha = hashlib.sha256(b"FIXTURE_NOT_DATA_BYTES").hexdigest()
    receipt = tmp_path / "FIXTURE_file.provenance.json"
    receipt.write_text(json.dumps({"sha256": good_sha}), encoding="utf-8")
    assert verify_b3_checksum(data_file, receipt) == good_sha

    bad_receipt = tmp_path / "FIXTURE_bad.provenance.json"
    bad_receipt.write_text(json.dumps({"sha256": "0" * 64}), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA256 mismatch"):
        verify_b3_checksum(data_file, bad_receipt)


def test_get_cdse_token_refuses_missing_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CDSE_CLIENT_ID", raising=False)
    monkeypatch.delenv("CDSE_CLIENT_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="CDSE_CLIENT_ID"):
        get_cdse_token()


def test_prepare_notebook_is_valid_nbformat_4() -> None:
    nb = json.loads((REPO_ROOT / "models" / "AquaTrace_B6_B7_Prepare.ipynb").read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
