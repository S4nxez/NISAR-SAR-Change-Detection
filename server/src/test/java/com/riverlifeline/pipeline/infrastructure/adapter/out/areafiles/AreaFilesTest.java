package com.riverlifeline.pipeline.infrastructure.adapter.out.areafiles;

import static org.assertj.core.api.Assertions.assertThat;

import com.riverlifeline.pipeline.domain.model.area.Area;
import com.riverlifeline.pipeline.domain.model.area.AreaId;
import com.riverlifeline.pipeline.domain.model.area.LandLink;
import com.riverlifeline.pipeline.domain.model.raster.DataType;
import com.riverlifeline.pipeline.domain.model.raster.NoData;
import com.riverlifeline.pipeline.domain.model.raster.RasterId;
import com.riverlifeline.pipeline.domain.model.raster.RasterRef;
import com.riverlifeline.pipeline.domain.model.raster.RasterUnit;
import com.riverlifeline.pipeline.infrastructure.CapturingSink;
import com.riverlifeline.pipeline.infrastructure.json.ContractJson;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

/** The area files shipped in server/src/main/resources/areas/. */
class AreaFilesTest {
    @Test
    void tefeLoadsWithItsGridCommunitiesMethodAndGauge() throws Exception {
        AreaFiles files = AreaFiles.fromClasspath(ContractJson.mapper());

        Area tefe = files.find(new AreaId("tefe")).orElseThrow();

        assertThat(tefe.grid().width()).isEqualTo(5499);
        assertThat(tefe.grid().height()).isEqualTo(5527);
        // Built by tools/area-data from the 2022 census, satellite buildings and OpenStreetMap
        assertThat(tefe.communities()).hasSize(209);
        assertThat(tefe.communities()).allMatch(c -> c.id().matches("geo-[0-9b-hjkmnp-z]{8}(-\\d+)?"));
        assertThat(tefe.communities()).extracting(c -> c.id()).doesNotHaveDuplicates();
        // What OpenStreetMap's paths and waterways add (tools/area-data, docs/community-classes.md)
        assertThat(tefe.communities())
                .anyMatch(c -> c.landLinks().stream().anyMatch(link -> link.to().equals(LandLink.HUB)));
        assertThat(tefe.communities()).anyMatch(c -> c.mappedWaterM() != null);
        assertThat(tefe.hub().name()).isEqualTo("Tefé");
        assertThat(tefe.gauge().code()).isEqualTo("12900001");
        // Fonte Boa, Santo Antônio do Içá and Tabatinga, up the Solimões: the early warning's forecast reads them
        assertThat(tefe.upstreamGauges()).extracting(g -> g.code()).containsExactly("12351000", "11500000", "10100000");
        assertThat(tefe.gaugeStations()).extracting(g -> g.code()).startsWith("12900001");
        assertThat(tefe.method().safeWidthM()).isEqualTo(60);
        assertThat(tefe.method().speckle().filter()).isEqualTo("refined_lee");
        assertThat(tefe.method().speckle().windowM()).isEqualTo(60);
        assertThat(tefe.method().waterDbAdaptive()).isNull();
        assertThat(tefe.method().sentinel1().maxDays()).isEqualTo(4);
        assertThat(tefe.method().sentinel1().pixelM()).isEqualTo(10);
        assertThat(tefe.method().sentinel1().channels().minFraction()).isEqualTo(0.5);
        assertThat(tefe.method().lowWater().seasonalPctHigh()).isEqualTo(90);
        assertThat(tefe.digest()).matches("[0-9a-f]{64}");
        assertThat(files.occurrencePng(tefe.id())).isPresent();
    }

    @Test
    void theOccurrencePngBecomesAPercentRasterOnTheAreaGrid() throws Exception {
        AreaFiles files = AreaFiles.fromClasspath(ContractJson.mapper());
        Area tefe = files.find(new AreaId("tefe")).orElseThrow();
        CapturingSink sink = new CapturingSink();

        RasterRef ref = new PngOccurrenceSource(files)
                .write(tefe, new RasterId("occ-tefe"), sink)
                .orElseThrow();

        assertThat(ref.meta()).isEqualTo(tefe.grid().meta(DataType.UINT8, NoData.value(255), RasterUnit.PERCENT));
        byte[] body = sink.bodies.get(ref.id());
        assertThat(body).hasSize(5499 * 5527);
        boolean percentsOrNoData = true;
        for (byte b : body) {
            int v = b & 0xff;
            percentsOrNoData &= v <= 100 || v == 255;
        }
        assertThat(percentsOrNoData).isTrue();
    }

    @Test
    void aBrokenFileIsLeftOutAndTheOthersLoad() {
        Map<String, String> folder = Map.of(
                "good.json", """
                        {"id": "good", "name": "Good", "bbox": [10, 20, 10.1, 20.1], "step_deg": 0.01,
                         "hub": {"name": "H", "lon": 10.05, "lat": 20.05, "radius_m": 500, "access": [10.06, 20.06]},
                         "river": {"name": "R", "lon": 10.02, "lat": 20.02, "radius_m": 500},
                         "access_radius_m": 1000, "min_coverage": 0.8, "min_coverage_shown": 0.05, "water_db": -16,
                         "widths_m": [40], "safe_width_m": 60}""",
                "bad.json", "{\"id\": \"bad\"}",
                "badgauge.json", """
                        {"id": "badgauge", "name": "B", "bbox": [10, 20, 10.1, 20.1], "step_deg": 0.01,
                         "hub": {"name": "H", "lon": 10.05, "lat": 20.05, "radius_m": 500},
                         "river": {"name": "R", "lon": 10.02, "lat": 20.02, "radius_m": 500},
                         "access_radius_m": 1000, "min_coverage": 0.8, "water_db": -16,
                         "widths_m": [40], "safe_width_m": 60, "upstream_gauges": [{"name": "U"}]}""",
                "renamed.json", "{\"id\": \"other\"}");
        AreaFiles files = new AreaFiles(
                ContractJson.mapper(),
                List.of("bad.json", "badgauge.json", "good.json", "renamed.json"),
                name -> folder.get(name).getBytes(StandardCharsets.UTF_8));

        assertThat(files.all()).extracting(a -> a.id().value()).containsExactly("good");
        Area good = files.all().get(0);
        assertThat(good.gauge()).isNull();
        assertThat(good.upstreamGauges()).isEmpty();
        assertThat(good.gaugeStations()).isEmpty();
        assertThat(good.communities()).isEmpty();
        assertThat(good.hub().access().lon()).isEqualTo(10.06);
        assertThat(good.method().validFloorDb()).isEqualTo(-40);
        assertThat(good.method().sentinel1()).isNull();
        assertThat(good.method().gaugeDays()).isEqualTo(1);
        assertThat(files.occurrencePng(good.id())).isEmpty();
    }

    @Test
    void aCommunityCarriesItsMappedWaterwayAndLandLinksWhenItsFileHasThem() {
        Map<String, String> folder = Map.of(
                "mapped.json", """
                        {"id": "mapped", "name": "Mapped", "bbox": [10, 20, 10.1, 20.1], "step_deg": 0.01,
                         "hub": {"name": "H", "lon": 10.05, "lat": 20.05, "radius_m": 500},
                         "river": {"name": "R", "lon": 10.02, "lat": 20.02, "radius_m": 500},
                         "access_radius_m": 1000, "min_coverage": 0.8, "min_coverage_shown": 0.05, "water_db": -16,
                         "widths_m": [40], "safe_width_m": 60, "communities": "mapped_communities.geojson"}""",
                "mapped_communities.geojson", """
                        {"type": "FeatureCollection", "features": [
                          {"type": "Feature", "geometry": {"type": "Point", "coordinates": [10.01, 20.01]},
                           "properties": {"id": "geo-a", "name": "A", "place": "hamlet", "mapped_water_m": 120,
                                          "land_links": [{"to": "hub", "km": 3.5}, {"to": "geo-b", "km": 7.25}]}},
                          {"type": "Feature", "geometry": {"type": "Point", "coordinates": [10.02, 20.02]},
                           "properties": {"id": "geo-b", "name": "B", "place": "hamlet"}}]}""");
        AreaFiles files = new AreaFiles(
                ContractJson.mapper(),
                List.of("mapped.json"),
                name -> folder.get(name).getBytes(StandardCharsets.UTF_8));

        assertThat(files.find(new AreaId("mapped")).orElseThrow().communities())
                .extracting(c -> c.mappedWaterM(), c -> c.landLinks())
                .containsExactly(
                        org.assertj.core.groups.Tuple.tuple(
                                120.0, List.of(new LandLink("hub", 3.5), new LandLink("geo-b", 7.25))),
                        org.assertj.core.groups.Tuple.tuple(null, List.of()));
    }

    @Test
    void theSentinel1ChannelsRuleIsRead() {
        Map<String, String> folder = Map.of("s1.json", """
                {"id": "s1", "name": "S1", "bbox": [10, 20, 10.1, 20.1], "step_deg": 0.01,
                 "hub": {"name": "H", "lon": 10.05, "lat": 20.05, "radius_m": 500},
                 "river": {"name": "R", "lon": 10.02, "lat": 20.02, "radius_m": 500},
                 "access_radius_m": 1000, "min_coverage": 0.8, "min_coverage_shown": 0.05, "water_db": -16,
                 "widths_m": [40], "safe_width_m": 60,
                 "sentinel1": {"max_days": 4, "water_db": -18, "land_db": -16, "pixel_m": 10,
                   "channels": {"max_dates": 2, "looks": 4.4, "water_db": -18, "weak_db": -16, "min_fraction": 0.5,
                                "min_patch_m2": 2000, "max_gap_m": 20,
                                "water_db_adaptive": {"range_db": [-22, -15], "tile_m": 2000, "min_tiles": 5}}}}""");
        AreaFiles files = new AreaFiles(
                ContractJson.mapper(),
                List.of("s1.json"),
                name -> folder.get(name).getBytes(StandardCharsets.UTF_8));

        var s1 = files.all().get(0).method().sentinel1();

        assertThat(s1.pixelM()).isEqualTo(10);
        assertThat(s1.stagingPixelM(1000)).isEqualTo(10);
        assertThat(s1.channels().maxDates()).isEqualTo(2);
        assertThat(s1.channels().speckleFilter()).isEqualTo("none");
        assertThat(s1.channels().weakDb()).isEqualTo(-16);
        assertThat(s1.channels().waterDbAdaptive().rangeDbLow()).isEqualTo(-22);
        assertThat(s1.channels().minFraction()).isEqualTo(0.5);
        assertThat(s1.channels().maxGapM()).isEqualTo(20);
    }
}
