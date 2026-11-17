
"""Minimal delivery-delay prediction API."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from modelrescue.predictor import ModelPredictor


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

    try:
        app.state.predictor = ModelPredictor(
            artifact_dir
        )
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

