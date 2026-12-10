"""The models of the early warning as the offline CLI builds them: the river twin, the recession-aware level forecast
and anomaly persistence as its baseline (docs/early-warning.md)."""

from datetime import date

import numpy as np

from worker.adapters.forecast.anomaly_persistence import AnomalyPersistence
from worker.adapters.forecast.recession_forecast import RecessionAwareForecaster
from worker.adapters.imaging.arrays import to_array
from worker.adapters.imaging.river_twin import RiverTwin
from worker.domain.area import AreaGrid, AreaSpec
from worker.domain.errors import InvalidJob
from worker.domain.rasters import DType, Raster


class EarlyWarningModelFactory:
    """EarlyWarningModels with the method's own models."""

    def occurrence(self, raster: Raster, grid: AreaGrid) -> np.ndarray:
        if raster.meta.dtype != DType.UINT8 or not grid.holds(raster.meta):
            raise InvalidJob("the water occurrence is not a uint8 raster on the area grid")
        return to_array(raster)

    def river(self, area: AreaSpec, occurrence: np.ndarray, record_cm: list[float]) -> RiverTwin:
        return RiverTwin(area, occurrence, record_cm)

    def forecaster(
        self, levels: dict[date, float], upstream: dict[str, dict[date, float]], max_horizon_days: int
    ) -> RecessionAwareForecaster:
        return RecessionAwareForecaster(levels, upstream, max_horizon_days=max_horizon_days)

    def baselines(self, levels: dict[date, float]) -> dict[str, AnomalyPersistence]:
        return {AnomalyPersistence.name: AnomalyPersistence(levels)}
