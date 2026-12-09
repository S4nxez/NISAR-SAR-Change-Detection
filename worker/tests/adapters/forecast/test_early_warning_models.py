from datetime import date

import numpy as np
import pytest
from fakes import GRID, meta

from worker.adapters.forecast.anomaly_persistence import AnomalyPersistence
from worker.adapters.forecast.early_warning_models import EarlyWarningModelFactory
from worker.adapters.forecast.recession_forecast import RecessionAwareForecaster
from worker.domain.errors import InvalidJob
from worker.domain.rasters import DType, Raster, Unit

FACTORY = EarlyWarningModelFactory()


def test_the_occurrence_is_read_on_the_area_grid():
    array = FACTORY.occurrence(Raster(meta(unit=Unit.PERCENT), bytes(range(12))), GRID)

    assert isinstance(array, np.ndarray)
    assert array.shape == (GRID.height, GRID.width)
    assert array[2, 3] == 11


def test_an_occurrence_off_the_grid_or_not_uint8_is_an_invalid_job():
    with pytest.raises(InvalidJob):
        FACTORY.occurrence(Raster(meta(dtype=DType.FLOAT32, unit=Unit.PERCENT), bytes(48)), GRID)


def test_the_forecasts_are_the_published_one_and_its_baseline():
    levels = {date(2020, 1, 1 + i): 1000.0 - i for i in range(20)}

    assert isinstance(FACTORY.forecaster(levels, {}, 30), RecessionAwareForecaster)
    assert list(FACTORY.baselines(levels)) == [AnomalyPersistence.name]
    assert isinstance(FACTORY.baselines(levels)[AnomalyPersistence.name], AnomalyPersistence)
