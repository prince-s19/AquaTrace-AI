"""Read-only JSON model loader enforcing DEC-013 run-record and SHA256 checks.

Option A (DEC-041): loads a pure JSON parameter bundle for the Ridge primary model
(mean, scale, coef, intercept, conformal_half_width, quartiles, observed_bounds).
Zero pickle/joblib deserialization, zero training calls.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from ci.check_model_run_record import validate_run_record


class ModelVerificationError(RuntimeError):
    """Raised when the model artefact or its DEC-013 run record fails verification."""


@dataclass(frozen=True)
class LoadedLinearModel:
    model_version: str
    primary_model: str
    git_commit_hash: str
    artefact_sha256: str
    target_level: int
    score_scale: str
    coverage: float
    feature_names: tuple[str, ...]
    means: dict[str, float]
    scales: dict[str, float]
    coefs: dict[str, float]
    intercept: float
    conformal_half_width: float
    quartiles: dict[str, float]
    observed_bounds: dict[str, tuple[float, float]]

    def validate_features(self, features: dict[str, float]) -> list[str]:
        """Validate completeness, unknown keys, finiteness, and observed [min, max] bounds."""
        errors: list[str] = []
        expected = set(self.feature_names)
        provided = set(features.keys())

        missing = sorted(expected - provided)
        if missing:
            errors.append(f"Missing required feature(s): {', '.join(missing)}.")
        extra = sorted(provided - expected)
        if extra:
            errors.append(f"Unexpected feature(s) rejected: {', '.join(extra)}.")

        for name in self.feature_names:
            if name not in features:
                continue
            val = float(features[name])
            if not math.isfinite(val):
                errors.append(f"Feature '{name}' must be finite.")
                continue
            low, high = self.observed_bounds[name]
            if val < low or val > high:
                errors.append(
                    f"Feature '{name}' value {val} is outside the observed range [{low}, {high}]."
                )
        return errors

    def predict_and_explain(self, features: dict[str, float]) -> tuple[float, list[tuple[str, float]]]:
        """Compute deterministic linear Ridge score and exact per-feature contributions."""
        contributions: list[tuple[str, float]] = []
        total = self.intercept
        for name in self.feature_names:
            val = float(features[name])
            z = (val - self.means[name]) / self.scales[name]
            contrib = z * self.coefs[name]
            contributions.append((name, round(contrib, 8)))
            total += contrib
        return round(total, 8), contributions

    def classify(self, score: float) -> tuple[str, float]:
        """Classify score against empirical p25/p50/p75 quartiles."""
        p25 = self.quartiles["p25"]
        p50 = self.quartiles["p50"]
        p75 = self.quartiles["p75"]
        if score < p25:
            category = "MODERATE"
        elif score < p50:
            category = "HIGH"
        elif score < p75:
            category = "VERY HIGH"
        else:
            category = "CRITICAL"
        margin = round(min(abs(score - p25), abs(score - p50), abs(score - p75)), 6)
        return category, margin


def _require_finite_num(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ModelVerificationError(f"{label} must be numeric.")
    fval = float(value)
    if not math.isfinite(fval):
        raise ModelVerificationError(f"{label} must be finite.")
    return fval


def load_verified_model(model_path: Path, run_record_path: Path) -> LoadedLinearModel:
    """Verify DEC-013 run record + SHA256 checksum before loading JSON Ridge parameters."""
    if not run_record_path.is_file():
        raise ModelVerificationError(f"Missing DEC-013 run record: {run_record_path}")
    if not model_path.is_file():
        raise ModelVerificationError(f"Missing model artefact file: {model_path}")

    try:
        run_record = json.loads(run_record_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ModelVerificationError(f"Malformed run_record.json: {exc}") from exc

    record_errors = validate_run_record(run_record, source_name=str(run_record_path))
    if record_errors:
        raise ModelVerificationError(
            "DEC-013 run_record.json validation failed: " + "; ".join(record_errors)
        )

    raw_bytes = model_path.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    expected_sha = run_record.get("model_artefact_sha256")
    if not isinstance(expected_sha, str) or actual_sha != expected_sha:
        raise ModelVerificationError(
            f"Model artefact SHA256 mismatch: expected {expected_sha}, got {actual_sha}."
        )

    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ModelVerificationError(f"Malformed JSON model artefact: {exc}") from exc

    if payload.get("format") != "aquatrace_linear_json_v1":
        raise ModelVerificationError(
            f"Unsupported model artefact format '{payload.get('format')}'. Expected 'aquatrace_linear_json_v1'."
        )

    features = payload.get("feature_names")
    if not isinstance(features, list) or not features or not all(isinstance(f, str) and f for f in features):
        raise ModelVerificationError("feature_names must be a non-empty list of strings.")
    if len(set(features)) != len(features):
        raise ModelVerificationError("feature_names contains duplicates.")

    means: dict[str, float] = {}
    scales: dict[str, float] = {}
    coefs: dict[str, float] = {}
    bounds: dict[str, tuple[float, float]] = {}

    for name in features:
        means[name] = _require_finite_num(payload["mean"].get(name), f"mean.{name}")
        scale = _require_finite_num(payload["scale"].get(name), f"scale.{name}")
        if scale <= 0.0:
            raise ModelVerificationError(f"scale.{name} must be strictly positive.")
        scales[name] = scale
        coefs[name] = _require_finite_num(payload["coef"].get(name), f"coef.{name}")

        raw_bound = payload["observed_bounds"].get(name)
        if not isinstance(raw_bound, list) or len(raw_bound) != 2:
            raise ModelVerificationError(f"observed_bounds.{name} must be [min, max].")
        low = _require_finite_num(raw_bound[0], f"observed_bounds.{name}[0]")
        high = _require_finite_num(raw_bound[1], f"observed_bounds.{name}[1]")
        if low > high:
            raise ModelVerificationError(f"observed_bounds.{name} has min > max.")
        bounds[name] = (low, high)

    intercept = _require_finite_num(payload.get("intercept"), "intercept")
    half_width = _require_finite_num(payload.get("conformal_half_width"), "conformal_half_width")
    if half_width < 0.0:
        raise ModelVerificationError("conformal_half_width must be non-negative.")

    raw_q = payload.get("quartiles", {})
    p25 = _require_finite_num(raw_q.get("p25"), "quartiles.p25")
    p50 = _require_finite_num(raw_q.get("p50"), "quartiles.p50")
    p75 = _require_finite_num(raw_q.get("p75"), "quartiles.p75")
    if not (p25 <= p50 <= p75):
        raise ModelVerificationError("quartiles must satisfy p25 <= p50 <= p75.")

    target_level = int(payload.get("target_level", 0))
    if target_level not in {0, 1, 2}:
        raise ModelVerificationError("target_level must be 0, 1, or 2.")

    coverage = _require_finite_num(payload.get("coverage", 0.90), "coverage")
    if not (0.5 <= coverage < 1.0):
        raise ModelVerificationError("coverage must be in [0.5, 1.0).")

    return LoadedLinearModel(
        model_version=str(run_record["model_version"]),
        primary_model=str(payload.get("primary_model", "ridge")),
        git_commit_hash=str(run_record["git_commit_hash"]),
        artefact_sha256=actual_sha,
        target_level=target_level,
        score_scale=str(payload.get("score_scale", "level_0_uncalibrated_b04_reflectance_v1")),
        coverage=coverage,
        feature_names=tuple(features),
        means=means,
        scales=scales,
        coefs=coefs,
        intercept=intercept,
        conformal_half_width=half_width,
        quartiles={"p25": p25, "p50": p50, "p75": p75},
        observed_bounds=bounds,
    )
