package com.riverlifeline.pipeline.application.port.out;

import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.raster.RasterId;
import com.riverlifeline.pipeline.domain.model.result.ChangeResult;
import com.riverlifeline.pipeline.domain.model.result.Classification;
import com.riverlifeline.pipeline.domain.model.result.CommunityClass;
import com.riverlifeline.pipeline.domain.model.result.DroughtForecast;
import com.riverlifeline.pipeline.domain.model.result.EarlyWarning;
import com.riverlifeline.pipeline.domain.model.result.TrainedDroughtModel;
import com.riverlifeline.pipeline.domain.model.source.DroughtModel;
import java.time.Instant;
import java.time.LocalDate;
import java.util.Map;
import java.util.Optional;

/** The results that are not a pass assessment. */
public interface ResultRepository {
    /** Stores the change of a pass; it replaces the pass's change since any other pass. */
    void saveChange(AreaId area, ChangeResult change, RasterId changeRaster, Instant now);

    /** Replaces the area's whole-record classes and per-pass counts. */
    void saveClassification(Classification classification, Instant now);

    /** The area's whole-record classes by community id; empty before the first classification. */
    Map<String, CommunityClass> classes(AreaId area);

    void saveDroughtModel(TrainedDroughtModel trained, Instant now);

    Optional<DroughtModel> latestDroughtModel(String region);

    void saveForecast(DroughtForecast forecast, Instant now);

    /** Stores an area's early warning; it replaces the one of the same issue day. */
    void saveEarlyWarning(EarlyWarning warning, Instant now);

    /** The issue day of the area's latest stored early warning; empty before the first one. */
    Optional<LocalDate> latestEarlyWarningIssue(AreaId area);
}
