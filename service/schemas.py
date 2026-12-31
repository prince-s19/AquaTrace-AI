"""Strict Pydantic v2 request/response schemas for the B11 scoring service."""

from __future__ import annotations

import math
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _require_finite(value: float, field_name: str = "value") -> float:
    if not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number (NaN and Infinity are rejected).")
    return value


class ScoreRequest(BaseModel):
    """Single site-month predictor vector."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    features: dict[str, float] = Field(
        ...,
        description="Complete mapping of required hydro-meteorological predictors to finite numbers.",
    )
    evidence_grade: str = Field(
        default="B",
        description="Evidence grade for the requested site-month (A, B, or C).",
    )
    evidence_reason: str = Field(
        default="Satellite and GloFAS discharge only (no in-situ field calibration).",
        min_length=5,
        max_length=300,
    )

    @field_validator("features")
    @classmethod
    def check_finite_features(cls, value: dict[str, float]) -> dict[str, float]:
        if not value:
            raise ValueError("features must not be empty.")
        for key, num in value.items():
            if isinstance(num, bool) or not isinstance(num, (int, float)):
                raise ValueError(f"Feature '{key}' must be a numeric value.")
            _require_finite(float(num), f"features.{key}")
        return {k: float(v) for k, v in value.items()}

    @field_validator("evidence_grade")
    @classmethod
    def check_grade(cls, value: str) -> str:
        grade = value.upper()
        if grade not in {"A", "B", "C"}:
            raise ValueError("evidence_grade must be 'A', 'B', or 'C'.")
        return grade


class ScenarioChange(BaseModel):
    """Single-predictor perturbation for /scenario."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    feature: str = Field(..., min_length=1, max_length=120)
    new_value: float

    @field_validator("new_value")
    @classmethod
    def check_finite_value(cls, value: float) -> float:
        if isinstance(value, bool):
            raise ValueError("new_value must be a numeric value.")
        return _require_finite(float(value), "change.new_value")


class ScenarioRequest(BaseModel):
    """Base predictor vector plus exactly ONE changed predictor."""

    model_config = ConfigDict(extra="forbid")

    base_features: dict[str, float]
    change: ScenarioChange

    @field_validator("base_features")
    @classmethod
    def check_base_features(cls, value: dict[str, float]) -> dict[str, float]:
        if not value:
            raise ValueError("base_features must not be empty.")
        for key, num in value.items():
            if isinstance(num, bool) or not isinstance(num, (int, float)):
                raise ValueError(f"Feature '{key}' must be a numeric value.")
            _require_finite(float(num), f"base_features.{key}")
        return {k: float(v) for k, v in value.items()}


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service_version: str
    model_version: str
    primary_model: str
    git_commit_hash: str
    artefact_sha256: str
    target_level: int
    cold_start_notice: str
    claim_boundary_note: str


class ScoreResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score: float
    score_scale: str
    interval_low: float
    interval_high: float
    coverage: float
    category: str
    category_margin: float
    evidence_grade: str
    evidence_reason: str
    target_level: int
    model_version: str
    claim_boundary_note: str


class FeatureContribution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    feature: str
    contribution: float


class ExplainResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_version: str
    base_value: float
    predicted_score: float
    contributions: list[FeatureContribution]
    attribution_note: str


class ScenarioResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_version: str
    changed_feature: str
    old_value: float
    new_value: float
    base_score: float
    scenario_score: float
    delta: float
    interval_low: float
    interval_high: float
    coverage: float
    caution: str


def sanitize_error_detail(exc: Any) -> str:
    """Return a clean plain-English error string without internal stack traces."""
    return str(exc).strip()[:400]
