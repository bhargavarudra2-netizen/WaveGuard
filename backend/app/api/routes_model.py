from fastapi import APIRouter
from ..models.schemas import ModelMetrics

router = APIRouter(prefix="/model", tags=["Model"])


@router.get("/metrics", response_model=ModelMetrics)
async def get_model_metrics():
    """
    Return model status and evaluation metrics.
    No metrics are manufactured: real evaluation metrics are only reported
    when validated on physical hardware ground-truth datasets.
    """
    return ModelMetrics(
        model_name="WaveGuard-CSI-Heuristic-Engine-v0.1",
        status="heuristic_temporal_variance",
        evaluation_data_available=False,
        metrics=None,
        note=(
            "Hardware pending: Evaluation metrics (accuracy, precision, recall, F1) "
            "are strictly omitted until physical ESP32-S3 testbed recordings are calibrated."
        )
    )
