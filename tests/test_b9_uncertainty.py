"""B9 unit tests: conformal quantile, coverage, RQ4, grades, and attributions (FIXTURE, NOT DATA)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.uncertainty import (
    NON_CAUSAL_ATTRIBUTION_NOTE,
    compute_evidence_grade,
    conformal_quantile,
    empirical_quartiles,
    evaluate_conformal_coverage,
    evaluate_rq4_direction,
    validate_attribution_record,
)


def test_conformal_quantile_exact_finite_sample() -> None:
    # FIXTURE, NOT DATA: n=9, alpha=0.10 -> ceil(10 * 0.9) = 9 -> 9th value (0.9)
    resids = [0.1 * i for i in range(1, 10)]
    assert conformal_quantile(resids, alpha=0.10) == pytest.approx(0.9)
    with pytest.raises(ValueError):
        conformal_quantile([], alpha=0.10)


def test_coverage_evaluator_flags_outside_band_honestly() -> None:
    # FIXTURE, NOT DATA: 3/4 = 75% < 85% -> outside_band
    rep = evaluate_conformal_coverage(
        y_true=[1.0, 2.0, 3.0, 4.0],
        lows=[0.5, 1.5, 2.5, 5.0],
        highs=[1.5, 2.5, 3.5, 6.0],
    )
    assert rep["empirical_coverage_pct"] == 75.0
    assert rep["status"] == "outside_band"


def test_rq4_direction_check_flags_below_reference() -> None:
    # FIXTURE, NOT DATA: 4/5 = 80% < 90%
    rep = evaluate_rq4_direction(
        base_preds=[0.1, 0.2, 0.3, 0.4, 0.5],
        perturbed_preds=[0.12, 0.25, 0.31, 0.44, 0.49],
    )
    assert rep["direction_match_pct"] == 80.0
    assert rep["status"] == "below_reference"


def test_evidence_grade_downgrades_b_to_c_with_plain_reason() -> None:
    g, r = compute_evidence_grade(target_level=0, cloud_loss_pct=20.0, distance_to_cell_km=8.0)
    assert g == "B" and "no in-situ" in r.lower()

    g2, r2 = compute_evidence_grade(target_level=0, cloud_loss_pct=60.0, distance_to_cell_km=20.0)
    assert g2 == "C" and "cloud loss" in r2.lower() and "20.0 km" in r2

    g3, r3 = compute_evidence_grade(target_level=1, is_extrapolated=False)
    assert g3 == "A" and "in-situ" in r3.lower()


def test_attribution_validator_enforces_non_causal_note_and_linear_sum() -> None:
    # FIXTURE, NOT DATA
    attrs = [{"feature": "f1", "contribution": 0.02}, {"feature": "f2", "contribution": -0.01}]
    assert (
        validate_attribution_record(
            attrs,
            attribution_note=NON_CAUSAL_ATTRIBUTION_NOTE,
            prediction=0.11,
            intercept=0.10,
        )
        == []
    )
    errs = validate_attribution_record(
        attrs, attribution_note="Causes pollution directly", prediction=0.20, intercept=0.10
    )
    assert len(errs) == 2


def test_empirical_quartiles_and_notebook_valid() -> None:
    # FIXTURE, NOT DATA
    q = empirical_quartiles([1.0, 2.0, 3.0, 4.0, 5.0])
    assert q == {"p25": 2.0, "p50": 3.0, "p75": 4.0}
    nb = json.loads((REPO_ROOT / "models" / "AquaTrace_B9_Uncertainty.ipynb").read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
