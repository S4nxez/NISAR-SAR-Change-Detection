"""One Sentinel-1 date of the archive over an area, judged on its own: what an assess_scene job brings and what it
returns. Its statuses are observations for the early warning's thresholds (domain/observed_thresholds.py); they never
enter the main record, which only NISAR passes make."""

from dataclasses import dataclass
from datetime import date

from worker.domain.area import AreaSpec
from worker.domain.passes import CommunityRoute, RouteResult, Sentinel1Date


@dataclass(frozen=True)
class AssessSceneInputs:
    area: AreaSpec
    # The VV tiles of the date, linear power, in priority order (where several have data, the first wins)
    scene: Sentinel1Date


@dataclass(frozen=True)
class SceneAssessment:
    """The route of every community (and of the main river) to the hub on one Sentinel-1 date."""

    date: date
    # Share of the area the scene saw
    coverage: float
    water_km2: float
    # None when the scene saw nothing of the area
    hub_link: RouteResult | None
    communities: tuple[CommunityRoute, ...]
    seconds: float | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.coverage <= 1:
            raise ValueError(f"coverage must be between 0 and 1, got {self.coverage}")
