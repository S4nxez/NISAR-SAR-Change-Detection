package com.riverlifeline.pipeline.domain.model.job;

import com.riverlifeline.pipeline.domain.model.area.Area;
import com.riverlifeline.pipeline.domain.model.area.AreaGrid;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.pass.PassId;
import com.riverlifeline.pipeline.domain.model.pass.PassInfo;
import com.riverlifeline.pipeline.domain.model.raster.RasterRef;
import com.riverlifeline.pipeline.domain.model.result.CommunityClass;
import com.riverlifeline.pipeline.domain.model.result.CommunityRoute;
import com.riverlifeline.pipeline.domain.model.result.RouteStatus;
import com.riverlifeline.pipeline.domain.model.source.Drought;
import com.riverlifeline.pipeline.domain.model.source.DroughtModel;
import com.riverlifeline.pipeline.domain.model.source.GaugeDay;
import com.riverlifeline.pipeline.domain.model.source.WeatherDay;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** Everything a job carries (contract {@code Job.inputs}), one record per job type. */
public sealed interface JobInputs {
    JobType type();

    /** The rasters the worker downloads for this job. */
    List<RasterRef> rasters();

    /** The gauge days a pass job carries; null when the area has no gauge or no day is known. */
    record Gauge(String station, List<GaugeDay> days) {
        public Gauge {
            Objects.requireNonNull(station, "station");
            days = List.copyOf(days);
        }
    }

    /** The area's window of one granule: HH and, on dual-polarisation frames, HV (null otherwise). */
    record GranuleWindow(String id, int frame, RasterRef hh, RasterRef hv) {
        public GranuleWindow {
            Objects.requireNonNull(id, "id");
            Objects.requireNonNull(hh, "hh");
        }
    }

    /** The Sentinel-1 VV tiles of one date, in priority order. */
    record Sentinel1Date(LocalDate date, List<RasterRef> tiles) {
        public Sentinel1Date {
            Objects.requireNonNull(date, "date");
            tiles = List.copyOf(tiles);
            if (tiles.isEmpty()) {
                throw new IllegalArgumentException("A Sentinel-1 date has at least one tile");
            }
        }
    }

    /** The Sentinel-1 classes a pass used, as stored from its result. */
    record Sentinel1Classes(List<LocalDate> dates, RasterRef classes) {
        public Sentinel1Classes {
            dates = List.copyOf(dates);
            Objects.requireNonNull(classes, "classes");
        }
    }

    /** One evaluated pass of the whole record. */
    record PassRoutes(PassId passId, LocalDate date, String timeUtc, List<CommunityRoute> communities) {
        public PassRoutes {
            communities = List.copyOf(communities);
        }
    }

    record AssessPass(
            Area area,
            PassInfo pass,
            List<GranuleWindow> granules,
            Gauge gauge,
            RasterRef occurrence,
            List<Sentinel1Date> sentinel1Candidates)
            implements JobInputs {
        public AssessPass {
            Objects.requireNonNull(area, "area");
            Objects.requireNonNull(pass, "pass");
            granules = List.copyOf(granules);
            if (granules.isEmpty()) {
                throw new IllegalArgumentException("assess_pass needs at least one granule");
            }
            sentinel1Candidates = List.copyOf(sentinel1Candidates);
        }

        @Override
        public JobType type() {
            return JobType.ASSESS_PASS;
        }

        @Override
        public List<RasterRef> rasters() {
            List<RasterRef> all = new ArrayList<>();
            for (GranuleWindow g : granules) {
                all.add(g.hh());
                if (g.hv() != null) {
                    all.add(g.hv());
                }
            }
            if (occurrence != null) {
                all.add(occurrence);
            }
            sentinel1Candidates.forEach(d -> all.addAll(d.tiles()));
            return all;
        }
    }

    /** One Sentinel-1 date of the area's archive, judged on its own (an observation for the early warning). */
    record AssessScene(Area area, Sentinel1Date scene) implements JobInputs {
        public AssessScene {
            Objects.requireNonNull(area, "area");
            Objects.requireNonNull(scene, "scene");
        }

        @Override
        public JobType type() {
            return JobType.ASSESS_SCENE;
        }

        @Override
        public List<RasterRef> rasters() {
            return scene.tiles();
        }
    }

    record ReevaluatePass(
            Area area, PassInfo pass, RasterRef water, Sentinel1Classes sentinel1, Gauge gauge, RasterRef occurrence)
            implements JobInputs {
        public ReevaluatePass {
            Objects.requireNonNull(area, "area");
            Objects.requireNonNull(pass, "pass");
            Objects.requireNonNull(water, "water");
        }

        @Override
        public JobType type() {
            return JobType.REEVALUATE_PASS;
        }

        @Override
        public List<RasterRef> rasters() {
            List<RasterRef> all = new ArrayList<>(List.of(water));
            if (sentinel1 != null) {
                all.add(sentinel1.classes());
            }
            if (occurrence != null) {
                all.add(occurrence);
            }
            return all;
        }
    }

    record DetectChange(
            AreaId areaId, AreaGrid grid, PassId passId, PassId sincePassId, RasterRef previous, RasterRef current)
            implements JobInputs {
        public DetectChange {
            Objects.requireNonNull(areaId, "areaId");
            Objects.requireNonNull(grid, "grid");
            Objects.requireNonNull(passId, "passId");
            Objects.requireNonNull(sincePassId, "sincePassId");
            Objects.requireNonNull(previous, "previous");
            Objects.requireNonNull(current, "current");
        }

        @Override
        public JobType type() {
            return JobType.DETECT_CHANGE;
        }

        @Override
        public List<RasterRef> rasters() {
            return List.of(previous, current);
        }
    }

    record ClassifyCommunities(AreaId areaId, double accessRadiusM, List<String> communityIds, List<PassRoutes> passes)
            implements JobInputs {
        public ClassifyCommunities {
            Objects.requireNonNull(areaId, "areaId");
            communityIds = List.copyOf(communityIds);
            passes = List.copyOf(passes);
        }

        @Override
        public JobType type() {
            return JobType.CLASSIFY_COMMUNITIES;
        }

        @Override
        public List<RasterRef> rasters() {
            return List.of();
        }
    }

    record TrainDroughtModel(String region, List<WeatherDay> observations, List<Drought> droughts)
            implements JobInputs {
        public TrainDroughtModel {
            Objects.requireNonNull(region, "region");
            observations = List.copyOf(observations);
            if (observations.isEmpty()) {
                throw new IllegalArgumentException("Training needs observations");
            }
            droughts = List.copyOf(droughts);
        }

        @Override
        public JobType type() {
            return JobType.TRAIN_DROUGHT_MODEL;
        }

        @Override
        public List<RasterRef> rasters() {
            return List.of();
        }
    }

    /**
     * A gauge's long daily history (ANA's published series, moved onto the current datum) and the days of its telemetry
     * the backend keeps: the worker carries the history on with the telemetry.
     *
     * @param datumNote how the history was put on the current datum; null when it says nothing
     */
    record GaugeRecord(String station, String datumNote, List<GaugeDay> history, List<GaugeDay> telemetry) {
        public GaugeRecord {
            Objects.requireNonNull(station, "station");
            history = List.copyOf(history);
            telemetry = List.copyOf(telemetry);
        }
    }

    /**
     * The statuses one NISAR pass or Sentinel-1 scene judged (never {@code no_data}).
     *
     * @param sensor {@code nisar} or {@code sentinel1}
     */
    record ObservedStatuses(String id, String sensor, LocalDate date, Map<String, RouteStatus> statuses) {
        public ObservedStatuses {
            Objects.requireNonNull(id, "id");
            Objects.requireNonNull(sensor, "sensor");
            Objects.requireNonNull(date, "date");
            statuses = Map.copyOf(statuses);
        }
    }

    /**
     * The experimental early warning of an area issued on {@code issuedAt} (docs/early-warning.md).
     *
     * @param hindcastIssues past issue dates of the radar hindcast
     * @param recordFirst first day of the gauge years the occurrence covers
     * @param recordLast last day of them
     * @param forecastDays days of the level forecast
     * @param levelHindcastFirst first issue of the long hindcast of the level forecast; null leaves it out
     * @param levelHindcastLast last issue of it; null when it is left out
     */
    record BuildEarlyWarning(
            Area area,
            RasterRef occurrence,
            LocalDate issuedAt,
            List<LocalDate> hindcastIssues,
            LocalDate recordFirst,
            LocalDate recordLast,
            int forecastDays,
            LocalDate levelHindcastFirst,
            LocalDate levelHindcastLast,
            GaugeRecord gauge,
            List<GaugeRecord> upstream,
            Map<String, CommunityClass> classes,
            List<ObservedStatuses> observations)
            implements JobInputs {
        public BuildEarlyWarning {
            Objects.requireNonNull(area, "area");
            Objects.requireNonNull(occurrence, "occurrence");
            Objects.requireNonNull(issuedAt, "issuedAt");
            hindcastIssues = List.copyOf(hindcastIssues);
            Objects.requireNonNull(recordFirst, "recordFirst");
            Objects.requireNonNull(recordLast, "recordLast");
            if (recordLast.isBefore(recordFirst)) {
                throw new IllegalArgumentException("the record ends before it starts");
            }
            if (forecastDays < 1) {
                throw new IllegalArgumentException("forecastDays must be positive");
            }
            if ((levelHindcastFirst == null) != (levelHindcastLast == null)) {
                throw new IllegalArgumentException("the long hindcast has both ends or none");
            }
            Objects.requireNonNull(gauge, "gauge");
            if (gauge.history().isEmpty()) {
                throw new IllegalArgumentException("the early warning needs the gauge's history");
            }
            upstream = List.copyOf(upstream);
            classes = Map.copyOf(classes);
            observations = List.copyOf(observations);
        }

        @Override
        public JobType type() {
            return JobType.BUILD_EARLY_WARNING;
        }

        @Override
        public List<RasterRef> rasters() {
            return List.of(occurrence);
        }
    }

    record ForecastDrought(String region, int horizonDays, LocalDate asOf, DroughtModel model, List<WeatherDay> recent)
            implements JobInputs {
        public ForecastDrought {
            Objects.requireNonNull(region, "region");
            if (horizonDays < 1) {
                throw new IllegalArgumentException("horizonDays must be positive");
            }
            Objects.requireNonNull(asOf, "asOf");
            Objects.requireNonNull(model, "model");
            recent = List.copyOf(recent);
        }

        @Override
        public JobType type() {
            return JobType.FORECAST_DROUGHT;
        }

        @Override
        public List<RasterRef> rasters() {
            return List.of();
        }
    }
}
