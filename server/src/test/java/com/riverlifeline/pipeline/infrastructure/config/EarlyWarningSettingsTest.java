package com.riverlifeline.pipeline.infrastructure.config;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.riverlifeline.pipeline.application.service.EarlyWarningService;
import java.time.Duration;
import java.time.LocalDate;
import org.junit.jupiter.api.Test;

class EarlyWarningSettingsTest {
    private static PipelineProperties properties(PipelineProperties.EarlyWarning earlyWarning) {
        return new PipelineProperties(
                true,
                "token",
                "./rasters",
                "",
                Duration.ofMinutes(15),
                3,
                2,
                Duration.ofHours(24),
                30,
                Duration.ofMinutes(15),
                "agent",
                new PipelineProperties.SceneArchive("", 1),
                earlyWarning,
                new PipelineProperties.Sources("a", "b", "c", "d", "e"));
    }

    @Test
    void theSettingsAreReadFromTheProperties() {
        EarlyWarningService.Settings settings =
                PipelineConfiguration.earlyWarningSettings(properties(new PipelineProperties.EarlyWarning(
                        "/data", Duration.ofDays(3), " 2026-08-01, ,2026-09-01 ", "1984-01-01,2021-12-31", 90, "")));

        assertThat(settings.everyDays()).isEqualTo(3);
        assertThat(settings.hindcastIssues())
                .containsExactly(LocalDate.parse("2026-08-01"), LocalDate.parse("2026-09-01"));
        assertThat(settings.recordFirst()).isEqualTo(LocalDate.parse("1984-01-01"));
        assertThat(settings.recordLast()).isEqualTo(LocalDate.parse("2021-12-31"));
        assertThat(settings.forecastDays()).isEqualTo(90);
        assertThat(settings.levelHindcastFrom()).isNull();
    }

    @Test
    void lessThanADayBetweenIssuesIsADay() {
        EarlyWarningService.Settings settings =
                PipelineConfiguration.earlyWarningSettings(properties(new PipelineProperties.EarlyWarning(
                        "", Duration.ofHours(6), "", "1984-01-01,2021-12-31", 120, "1990-01-01")));

        assertThat(settings.everyDays()).isEqualTo(1);
        assertThat(settings.hindcastIssues()).isEmpty();
        assertThat(settings.levelHindcastFrom()).isEqualTo(LocalDate.parse("1990-01-01"));
    }

    @Test
    void aRecordWithoutBothEndsIsRefused() {
        assertThatThrownBy(
                        () -> PipelineConfiguration.earlyWarningSettings(properties(new PipelineProperties.EarlyWarning(
                                "", Duration.ofDays(1), "", "1984-01-01", 120, "1990-01-01"))))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("record");
        assertThat(PipelineConfiguration.dates(null)).isEmpty();
    }
}
