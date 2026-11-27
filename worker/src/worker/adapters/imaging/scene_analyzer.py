"""A Sentinel-1 date of the archive judged on its own, as an observation for the early warning's thresholds.

The same steps as the Sentinel-1 view of a NISAR pass (sentinel1.py) and the same routes as a pass (water.py): the
date's VV tiles averaged onto the area grid, filtered with refined Lee, water below the area's Sentinel-1 water
threshold (and below the weak one where it touches it), the band along the edge of the data dropped, then the route of
every community and of the main river to the hub by channel width. No low-water rule: at 5.6 cm a drained bed is rough
and already reads as land. No vegetated water either: C band sees little under trees, so a route through flooded forest
is missed; at the low water the thresholds are about, the forest is dry.

A scene is judged wherever it has data, whatever share of the area it covers: a community without coverage around it,
or whose route could run through the part the scene missed, is no data.
"""

import time
from collections.abc import Callable

import numpy as np

from worker.adapters.imaging import sentinel1
from worker.adapters.imaging.backscatter import trim_swath_edge
from worker.adapters.imaging.grid import area_mask, to_pixel
from worker.adapters.imaging.pass_analyzer import TransformFactory, hub_of, pyproj_transform, water_access
from worker.adapters.imaging.refined_lee import refined_lee
from worker.adapters.imaging.water import connectivity, water_mask
from worker.application.ports import RasterSource
from worker.domain.errors import InvalidJob
from worker.domain.passes import CommunityRoute, RouteResult, RouteStatus
from worker.domain.scenes import AssessSceneInputs, SceneAssessment


class Sentinel1SceneAnalyzer:
    def __init__(
        self, transform_factory: TransformFactory = pyproj_transform, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._transform_factory = transform_factory
        self._clock = clock

    def assess(self, inputs: AssessSceneInputs, rasters: RasterSource) -> SceneAssessment:
        started = self._clock()
        area, grid = inputs.area, inputs.area.grid
        method = area.method
        if method.sentinel1 is None:
            raise InvalidJob("assess_scene needs the area's Sentinel-1 method (sentinel1 in the area file)")
        vv = sentinel1.mosaic_date(inputs.scene, rasters, grid, self._transform_factory)
        vv = refined_lee(vv, sentinel1.LOOKS)
        in_area = area_mask(grid)
        vv[~in_area] = np.nan
        trim_swath_edge(vv, in_area, method.edge_margin_m, grid.pixel_m)
        water, valid = water_mask(vv, method.sentinel1.water_db, method.sentinel1.weak_db, grid.pixel_m)
        coverage = float(valid[in_area].mean()) if in_area.any() else 0.0

        hub_link, communities = None, ()
        if coverage > 0:
            hub = hub_of(area)

            def routes(points: list[tuple[int, int]], access_m: float):
                return connectivity(
                    water, valid, grid.pixel_m, hub, points, method.widths_m, access_m, method.safe_width_m, in_area
                )

            targets = [to_pixel(grid, *water_access(c.lon, c.lat, c.access)) for c in area.communities]
            results = routes(targets, method.access_radius_m)
            communities = tuple(CommunityRoute(c.id, r) for c, r in zip(area.communities, results, strict=True))
            hub_link = routes([to_pixel(grid, area.river.lon, area.river.lat)], area.river.radius_m)[0]
        else:
            nothing = RouteResult(RouteStatus.NO_DATA, None, None)
            communities = tuple(CommunityRoute(c.id, nothing) for c in area.communities)
        return SceneAssessment(
            date=inputs.scene.date,
            coverage=round(coverage, 4),
            water_km2=round(float((water & valid).sum()) * grid.pixel_km2, 2),
            hub_link=hub_link,
            communities=communities,
            seconds=round(self._clock() - started, 1),
        )
