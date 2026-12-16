"""Minimal delivery-delay prediction API with explicit service contracts."""

import hmac
import json
import logging
import math
import os
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

from modelrescue.monitoring import run_monitor_scenario
from modelrescue.predictor import ModelPredictor
from modelrescue.versioning import ModelManager

logger = logging.getLogger(__name__)
FEATURE_CONTRACT = "pre_dispatch_v1"

# Synthetic demo bounds, not operational limits for real delivery services.
class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    depot_id: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")
    service_level: str = Field(min_length=1, max_length=32, pattern=r"^[a-z][a-z0-9_-]*$")
    planned_distance_km: float = Field(gt=0, le=1000, strict=True, allow_inf_nan=False)
    parcel_weight_kg: float = Field(gt=0, le=100, strict=True, allow_inf_nan=False)
    promised_duration_min: int = Field(gt=0, le=2880, strict=True)
    dispatch_hour: int = Field(ge=0, le=23, strict=True)
    dispatch_weekday: int = Field(ge=0, le=6, strict=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    artifact_dir = Path(os.getenv("MODELRESCUE_ARTIFACT_DIR", "artifacts"))
    app.state.predictor = None
    app.state.manager = None
    try:
        if os.getenv("MODELRESCUE_APPROVED_MODELS"):
            app.state.manager = ModelManager(
                registry_path=os.environ["MODELRESCUE_APPROVED_MODELS"],
                versions_dir=os.getenv("MODELRESCUE_VERSIONS_DIR", "artifacts/versions"),
                active_pointer=os.getenv("MODELRESCUE_ACTIVE_POINTER", ".runtime/active_model.json"),
            )
        else:
            app.state.predictor = ModelPredictor(artifact_dir)
    except Exception:
        # Fail closed. No unverified model should ever serve predictions.
        logger.exception("Approved model failed to load")
    yield


app = FastAPI(lifespan=lifespan)


def _active_predictor():
    manager = getattr(app.state, "manager", None)
    if manager is not None:
        predictor = manager.snapshot()
    else:
        predictor = getattr(app.state, "predictor", None)
    if predictor is None:
        raise HTTPException(status_code=503, detail="Model unavailable")
    return predictor


def _categories_from_model(predictor, feature_name):
    """Read the fitted encoder's vocabulary; do not infer it from user input."""
    model = getattr(predictor, "model", None)
    steps = getattr(model, "named_steps", {})
    preprocess = steps.get("preprocess") if hasattr(steps, "get") else None
    if preprocess is None:
        return None
    for _, transformer, columns in getattr(preprocess, "transformers_", []):
        if not isinstance(columns, (list, tuple)) or feature_name not in columns:
            continue
        encoder = transformer
        if hasattr(transformer, "named_steps"):
            encoder = next(
                (step for step in transformer.named_steps.values() if hasattr(step, "categories_")),
                None,
            )
        if encoder is None or not hasattr(encoder, "categories_"):
            continue
        index = list(columns).index(feature_name)
        return {str(value) for value in encoder.categories_[index]}
    return None


@app.get("/health")
def health():
    """Process liveness is independent of model state."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    predictor = _active_predictor()
    return {"ready": True, "model_version": predictor.version}


def _predict_impl(request: PredictionRequest):
    predictor = _active_predictor()
    values = request.model_dump()

    # Reject service categories that were not fitted in the approved model.
    fitted_levels = _categories_from_model(predictor, "service_level")
    if fitted_levels is None:
        # This fixed demo policy also covers the intentionally simple Dummy fallback.
        fitted_levels = {"standard", "express"}
    if request.service_level not in fitted_levels:
        raise HTTPException(status_code=422, detail="Unsupported service_level")

    quality_flags = []
    fitted_depots = _categories_from_model(predictor, "depot_id")
    if fitted_depots is None:
        quality_flags.append("depot_vocabulary_unavailable")
    elif request.depot_id not in fitted_depots:
        quality_flags.append("unseen_depot")

    try:
        raw = predictor.predict(values)
        probability = float(raw["late_probability"])
        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("Invalid model probability")
    except Exception:
        # Do not reveal internal file paths, stack traces or request values.
        logger.exception("Verified model prediction failed")
        raise HTTPException(status_code=503, detail="Prediction unavailable")

    return {
        "delay_probability": probability,
        "late_probability": probability,  # compatibility with the historical /predict response
        "model_version": predictor.version,
        "feature_contract": FEATURE_CONTRACT,
        "quality_flags": quality_flags,
        "warnings": quality_flags,  # compatibility field
        "request_id": uuid4().hex,
    }


@app.post("/v1/predict-delay")
def predict_delay(request: PredictionRequest):
    return _predict_impl(request)


@app.post("/predict", deprecated=True)
def predict(request: PredictionRequest):
    result = _predict_impl(request)
    # Maintain the v1 legacy response shape while sharing the same validation.
    return {
        "late_probability": result["late_probability"],
        "model_version": result["model_version"],
        "warnings": result["warnings"],
    }


# Maps review finding codes to safe, public descriptions.
_AUDIT_DETAILS = {
    "AUD-TARGET-001": ("critical", "Post-outcome feature used before prediction"),
    "AUD-DUP-001": ("critical", "Duplicate parcel records"),
    "AUD-SPLIT-001": ("critical", "Parcel shared across random train/test splits"),
    "AUD-PREPROC-001": ("critical", "Transformer fitted on non-training parcels"),
}


def _read_audit_json(path):
    # Fixed, operator-controlled path. Do not serve arbitrary client-supplied files.
    if not path.is_file() or path.stat().st_size > 256_000:
        raise HTTPException(503, "Audit evidence unavailable")
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError):
        raise HTTPException(503, "Audit evidence unavailable")


@app.get("/v1/audit-findings")
def audit_findings():
    audit_dir = Path(os.getenv("MODELRESCUE_AUDIT_DIR", "reports"))
    legacy = _read_audit_json(audit_dir / "legacy_audit.json")
    repaired = _read_audit_json(audit_dir / "repaired_audit.json")
    if "findings" not in legacy or "checks" not in repaired:
        raise HTTPException(503, "Audit evidence invalid")

    findings = []
    for code, affected in sorted(legacy["findings"].items()):
        severity, description = _AUDIT_DETAILS.get(code, ("unknown", "Unknown audit finding"))
        affected_count = len(affected) if isinstance(affected, list) else int(affected)
        findings.append({
            "finding_id": code,
            "code": code,
            "severity": severity,
            "status": "DETECTED" if affected_count else "NOT_DETECTED",
            "description": description,
            "affected_count": affected_count,
            "evidence_source": "reports/legacy_audit.json",
        })

    return {
        "dataset": "synthetic_legacy_seed_2026",
        "legacy_status": legacy.get("status"),
        "legacy_findings": findings,
        "repaired_status": repaired.get("status"),
        "repaired_checks": repaired["checks"],
        "note": "Only synthetic aggregate findings are returned; no parcel IDs.",
    }


class RollbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_version: str = Field(min_length=1, max_length=40)


@app.get("/v1/models/current")
def current_model():
    manager = getattr(app.state, "manager", None)
    if manager is None:
        raise HTTPException(503, "Model unavailable")

    predictor = manager.snapshot()
    if predictor is None:
        raise HTTPException(503, "Model unavailable")

    version = predictor.version
    return {
        "active_version": version,
        "model_sha256": manager.approved[version]["model_sha256"],
        "feature_contract": FEATURE_CONTRACT,
    }


@app.post("/v1/models/rollback")
def rollback(request: RollbackRequest, authorization: str | None = Header(default=None)):
    token = os.getenv("MODELRESCUE_OPERATOR_TOKEN")
    if not token:
        raise HTTPException(503, "Rollback disabled")
    if not authorization or not hmac.compare_digest(authorization, f"Bearer {token}"):
        raise HTTPException(401, "Unauthorized")

    manager = getattr(app.state, "manager", None)
    if manager is None:
        raise HTTPException(503, "Version manager unavailable")
    if request.target_version not in manager.approved:
        raise HTTPException(422, "Unapproved model version")

    try:
        result = manager.activate(request.target_version)
    except Exception:
        logger.exception("Rollback activation failed")
        raise HTTPException(503, "Model activation failed")
    return result


class MonitorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: Literal["baseline", "shifted", "frequency_shift", "numeric_missing"]


@app.post("/v1/monitor/run")
def monitor(request: MonitorRequest):
    return run_monitor_scenario(request.scenario)
