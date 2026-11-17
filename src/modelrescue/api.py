
"""Minimal delivery-delay prediction API."""

import os
import hmac
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, ConfigDict, Field

from modelrescue.predictor import ModelPredictor
from modelrescue.versioning import ModelManager


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    depot_id: str = Field(min_length=1)
    service_level: str = Field(min_length=1)
    planned_distance_km: float = Field(
        gt=0,
        strict=True,
        allow_inf_nan=False,
    )

    parcel_weight_kg: float = Field(
        gt=0,
        strict=True,
        allow_inf_nan=False,
    )
    promised_duration_min: int = Field(gt=0)
    dispatch_hour: int = Field(ge=0, le=23)
    dispatch_weekday: int = Field(ge=0, le=6)


@asynccontextmanager
async def lifespan(app: FastAPI):
    artifact_dir = Path(
        os.getenv(
            "MODELRESCUE_ARTIFACT_DIR", "artifacts"
        )
    )

    app.state.predictor = None
    app.state.manager = None

    try:
        if os.getenv("MODELRESCUE_APPROVED_MODELS"):
            app.state.manager = ModelManager(
                registry_path=os.environ["MODELRESCUE_APPROVED_MODELS"],
                versions_dir=os.getenv(
                    "MODELRESCUE_VERSIONS_DIR", "artifacts/versions"
                ),
                active_pointer=os.getenv(
                    "MODELRESCUE_ACTIVE_POINTER",
                    ".runtime/active_model.json",
                ),
            )
            app.state.predictor = app.state.manager.predictor
        else:
            app.state.predictor = ModelPredictor(artifact_dir)
    except Exception:
        # Failed or corrupted artifact: never serve predictions.
        import logging
        logging.exception("Model failed to load")

    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    if app.state.predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Model unavailable",
        )

    return {"ready": True}


@app.post("/predict")
def predict(request: PredictionRequest):
    if app.state.predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Model unavailable",
        )

    return app.state.predictor.predict(
        request.model_dump()
    )




class RollbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_version: str = Field(min_length=1, max_length=40)


@app.get("/v1/models/current")
def current_model():
    manager = getattr(app.state, "manager", None)

    if manager is None or manager.predictor is None:
        raise HTTPException(503, "Model unavailable")

    return {
        "active_version": manager.version,
        "model_sha256": manager.approved[manager.version][
            "model_sha256"
        ],
    }


@app.post("/v1/models/rollback")
def rollback(
    request: RollbackRequest,
    authorization: str | None = Header(default=None),
):
    token = os.getenv("MODELRESCUE_OPERATOR_TOKEN")

    if not token:
        raise HTTPException(503, "Rollback disabled")

    if not authorization or not hmac.compare_digest(
        authorization, f"Bearer {token}"
    ):
        raise HTTPException(401, "Unauthorized")

    manager = getattr(app.state, "manager", None)

    if manager is None:
        raise HTTPException(503, "Version manager unavailable")

    if request.target_version not in manager.approved:
        raise HTTPException(422, "Unapproved model version")

    try:
        result = manager.activate(request.target_version)
    except Exception:
        logging.exception("Rollback activation failed")
        raise HTTPException(503, "Model activation failed")

    app.state.predictor = manager.predictor
    return result


from typing import Literal
from modelrescue.monitoring import run_monitor_scenario


class MonitorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: Literal["baseline", "shifted"]


@app.post("/v1/monitor/run")
def monitor(request: MonitorRequest):
    return run_monitor_scenario(request.scenario)
