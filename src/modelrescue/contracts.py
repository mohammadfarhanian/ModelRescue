"""Shared pre-dispatch inference contract."""

from pydantic import BaseModel, ConfigDict, Field

FEATURE_CONTRACT = "pre_dispatch_v1"


# Synthetic demo bounds, not operational limits for real delivery services.
class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    depot_id: str = Field(
        min_length=1, max_length=32, pattern=r"^[A-Za-z][A-Za-z0-9_-]*$"
    )
    service_level: str = Field(
        min_length=1, max_length=32, pattern=r"^[a-z][a-z0-9_-]*$"
    )
    planned_distance_km: float = Field(gt=0, le=1000, strict=True, allow_inf_nan=False)
    parcel_weight_kg: float = Field(gt=0, le=100, strict=True, allow_inf_nan=False)
    promised_duration_min: int = Field(gt=0, le=2880, strict=True)
    dispatch_hour: int = Field(ge=0, le=23, strict=True)
    dispatch_weekday: int = Field(ge=0, le=6, strict=True)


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
                (
                    step
                    for step in transformer.named_steps.values()
                    if hasattr(step, "categories_")
                ),
                None,
            )
        if encoder is None or not hasattr(encoder, "categories_"):
            continue
        index = list(columns).index(feature_name)
        return {str(value) for value in encoder.categories_[index]}
    return None


class UnsupportedServiceLevel(ValueError):
    """The service level is outside the fitted model contract."""


def prediction_quality_flags(predictor, values: dict) -> list[str]:
    """Apply the existing categorical inference policy."""

    fitted_levels = _categories_from_model(predictor, "service_level")

    if fitted_levels is None:
        # Fixed demonstration policy for the dummy fallback.
        fitted_levels = {"standard", "express"}

    if values["service_level"] not in fitted_levels:
        raise UnsupportedServiceLevel("Unsupported service_level")

    flags = []

    fitted_depots = _categories_from_model(predictor, "depot_id")

    if fitted_depots is None:
        flags.append("depot_vocabulary_unavailable")
    elif values["depot_id"] not in fitted_depots:
        flags.append("unseen_depot")

    return flags
