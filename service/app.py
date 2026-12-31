"""FastAPI scoring service for AquaTrace AI: Ocean Edition (B11, DEC-013, DEC-041).

Routes:
- GET  /health    -> service & model integrity status (503 if unverified)
- POST /score     -> validated score, 90% conformal interval, category, evidence grade
- POST /explain   -> per-predictor contributions + mandatory non-causal note
- POST /scenario  -> single-feature sensitivity check within observed bounds (rate-limited)

Never trains or refits a model (DEC-013). Never logs secrets or personal data.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from service.model_loader import LoadedLinearModel, ModelVerificationError, load_verified_model
from service.rate_limit import SlidingWindowRateLimiter
from service.schemas import (
    ExplainResponse,
    FeatureContribution,
    HealthResponse,
    ScenarioRequest,
    ScenarioResponse,
    ScoreRequest,
    ScoreResponse,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_service_config(config_path: Path | None = None) -> dict[str, Any]:
    path = config_path or (REPO_ROOT / "config" / "service.json")
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {k: v["value"] for k, v in raw["constants"].items()}


def _resolve_allowed_origins(defaults: list[str]) -> list[str]:
    env_val = os.environ.get("AQUATRACE_ALLOWED_ORIGINS", "").strip()
    if not env_val:
        return list(defaults)
    origins = [item.strip() for item in env_val.split(",") if item.strip()]
    # Never allow wildcard '*' in production scoring service (Blueprint Section 15).
    return [o for o in origins if o != "*"] or list(defaults)


def create_app(
    *,
    model: LoadedLinearModel | None = None,
    model_path: Path | None = None,
    run_record_path: Path | None = None,
    config_path: Path | None = None,
    rate_limit_per_min: int | None = None,
) -> FastAPI:
    """Create a FastAPI app instance with verified read-only model state."""
    cfg = load_service_config(config_path)
    max_body_bytes = int(cfg["max_request_bytes"])
    limit_rpm = int(
        rate_limit_per_min
        if rate_limit_per_min is not None
        else os.environ.get("AQUATRACE_RATE_LIMIT_PER_MIN", cfg["rate_limit_requests_per_min"])
    )
    limiter = SlidingWindowRateLimiter(max_requests_per_min=limit_rpm)

    loaded_model: LoadedLinearModel | None = model
    verification_error: str | None = None

    if loaded_model is None:
        m_path = model_path or (
            Path(os.environ["AQUATRACE_MODEL_PATH"])
            if os.environ.get("AQUATRACE_MODEL_PATH")
            else None
        )
        r_path = run_record_path or (
            Path(os.environ["AQUATRACE_RUN_RECORD_PATH"])
            if os.environ.get("AQUATRACE_RUN_RECORD_PATH")
            else None
        )
        if m_path is not None and r_path is not None:
            try:
                loaded_model = load_verified_model(m_path, r_path)
            except ModelVerificationError as exc:
                verification_error = str(exc)
        else:
            verification_error = (
                "Model paths not configured. Set AQUATRACE_MODEL_PATH and AQUATRACE_RUN_RECORD_PATH."
            )

    app = FastAPI(
        title="AquaTrace AI Scoring Service",
        version=str(cfg["service_version"]),
        description="Read-only relative proxy screening service (DEC-013, DEC-041). Never trains.",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_resolve_allowed_origins(list(cfg["default_allowed_origins"])),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Never echo raw invalid input values (prevents NaN JSON serialization 500s).
        messages: list[str] = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = str(err.get("msg", "Invalid input."))
            messages.append(f"{loc}: {msg}" if loc else msg)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": " ".join(messages)[:500]},
        )

    @app.middleware("http")
    async def enforce_max_body_size(request: Request, call_next: Any) -> Any:
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > max_body_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": f"Request body exceeds limit of {max_body_bytes} bytes."},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Invalid Content-Length header."},
                )
        return await call_next(request)

    def _require_model() -> LoadedLinearModel:
        if loaded_model is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=verification_error or "Verified model artefact is unavailable.",
            )
        return loaded_model

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        m = _require_model()
        return HealthResponse(
            status="ok",
            service_version=str(cfg["service_version"]),
            model_version=m.model_version,
            primary_model=m.primary_model,
            git_commit_hash=m.git_commit_hash,
            artefact_sha256=m.artefact_sha256,
            target_level=m.target_level,
            cold_start_notice=str(cfg["cold_start_notice"]),
            claim_boundary_note=str(cfg["claim_boundary_note"]),
        )

    @app.post("/score", response_model=ScoreResponse)
    def score(req: ScoreRequest) -> ScoreResponse:
        m = _require_model()
        errors = m.validate_features(req.features)
        if errors:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=" ".join(errors),
            )
        pred, _ = m.predict_and_explain(req.features)
        category, margin = m.classify(pred)
        low = round(max(0.0, pred - m.conformal_half_width), 6)
        high = round(pred + m.conformal_half_width, 6)
        return ScoreResponse(
            score=round(pred, 6),
            score_scale=m.score_scale,
            interval_low=low,
            interval_high=high,
            coverage=m.coverage,
            category=category,
            category_margin=margin,
            evidence_grade=req.evidence_grade,
            evidence_reason=req.evidence_reason,
            target_level=m.target_level,
            model_version=m.model_version,
            claim_boundary_note=str(cfg["claim_boundary_note"]),
        )

    @app.post("/explain", response_model=ExplainResponse)
    def explain(req: ScoreRequest) -> ExplainResponse:
        m = _require_model()
        errors = m.validate_features(req.features)
        if errors:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=" ".join(errors),
            )
        pred, contribs = m.predict_and_explain(req.features)
        return ExplainResponse(
            model_version=m.model_version,
            base_value=round(m.intercept, 6),
            predicted_score=round(pred, 6),
            contributions=[
                FeatureContribution(feature=name, contribution=round(val, 6))
                for name, val in contribs
            ],
            attribution_note=str(cfg["non_causal_attribution_note"]),
        )

    @app.post("/scenario", response_model=ScenarioResponse)
    def scenario(req: ScenarioRequest, request: Request) -> ScenarioResponse:
        client_host = request.client.host if request.client else "unknown"
        allowed, retry_after = limiter.allow(client_host)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Scenario rate limit exceeded. Please wait before trying again.",
                headers={"Retry-After": str(retry_after)},
            )

        m = _require_model()
        base_errors = m.validate_features(req.base_features)
        if base_errors:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=" ".join(base_errors),
            )

        feat = req.change.feature
        if feat not in m.feature_names:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Unknown scenario feature '{feat}'.",
            )
        low_b, high_b = m.observed_bounds[feat]
        if req.change.new_value < low_b or req.change.new_value > high_b:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=(
                    f"Scenario value {req.change.new_value} for '{feat}' is outside "
                    f"the observed range [{low_b}, {high_b}]."
                ),
            )

        old_val = float(req.base_features[feat])
        perturbed = dict(req.base_features)
        perturbed[feat] = float(req.change.new_value)

        base_pred, _ = m.predict_and_explain(req.base_features)
        new_pred, _ = m.predict_and_explain(perturbed)
        low = round(max(0.0, new_pred - m.conformal_half_width), 6)
        high = round(new_pred + m.conformal_half_width, 6)

        return ScenarioResponse(
            model_version=m.model_version,
            changed_feature=feat,
            old_value=round(old_val, 6),
            new_value=round(float(req.change.new_value), 6),
            base_score=round(base_pred, 6),
            scenario_score=round(new_pred, 6),
            delta=round(new_pred - base_pred, 6),
            interval_low=low,
            interval_high=high,
            coverage=m.coverage,
            caution=str(cfg["scenario_caution_text"]),
        )

    return app


app = create_app()
