from datetime import date, timedelta

import pytest

from worker.application.use_cases.assess_level_forecasts import AssessLevelForecasts, LevelHindcastRequest
from worker.domain.early_warning import LevelQuantiles


def observed() -> dict[date, float]:
    """1000 cm until 2020-06-30, then 10 cm a day lower for 30 days, 700 cm until October, 1000 cm again."""
    out, day = {}, date(2020, 1, 1)
    while day <= date(2020, 12, 31):
        if day <= date(2020, 6, 30):
            level = 1000.0
        elif day <= date(2020, 7, 30):
            level = 1000.0 - 10.0 * (day - date(2020, 6, 30)).days
        elif day <= date(2020, 10, 31):
            level = 700.0
        else:
            level = 1000.0
        out[day] = level
        day += timedelta(days=1)
    return out


class Perfect:
    """Knows the future: a narrow band around the level that will be read."""

    def __init__(self, levels):
        self.levels = levels

    def forecast(self, issued, horizon_days):
        out = []
        for h in range(1, horizon_days + 1):
            day = issued + timedelta(days=h)
            v = self.levels.get(day, self.levels[issued])
            out.append(LevelQuantiles(day, v - 1, v, v + 1, p05_cm=v - 2, p95_cm=v + 2))
        return out


class Blind(Perfect):
    """Today's level for ever: never sees a fall coming."""

    def forecast(self, issued, horizon_days):
        v = self.levels[issued]
        return [LevelQuantiles(issued + timedelta(days=h), v - 1, v, v + 1) for h in range(1, horizon_days + 1)]


class Broken(Perfect):
    def forecast(self, issued, horizon_days):
        raise ValueError("too short a record")


REQUEST = LevelHindcastRequest(
    date(2020, 2, 1), date(2020, 10, 1), (905.0, 955.0), horizons=(7, 14), probabilities=(0.2, 0.5)
)


def assess(**models):
    levels = observed()
    return AssessLevelForecasts({name: kind(levels) for name, kind in models.items()}, levels).execute(REQUEST)


def test_the_document_describes_the_issues_and_scores_every_model():
    doc = assess(perfect=Perfect, blind=Blind)

    assert doc["issues"] == {"first": "2020-02-01", "last": "2020-10-01", "every_days": 5, "count": 49}
    assert doc["levels_cm"] == [905.0, 955.0] and doc["horizons_days"] == [7, 14] and doc["lead_days"] == 30
    assert set(doc["models"]) == {"perfect", "blind"}
    assert doc["models"]["perfect"]["issues"] == 49


def test_a_forecast_that_sees_the_fall_warns_of_every_one_a_month_ahead():
    falls = assess(perfect=Perfect)["models"]["perfect"]["falls"]

    assert falls["count"] == 2  # below 955 cm on 2020-07-05, below 905 cm on 2020-07-10
    at = {row["p"]: row for row in falls["by_probability"]}
    assert at[0.5]["pod"] == 1.0 and at[0.5]["warned"] == 2
    assert at[0.5]["median_lead_days"] == 30.0  # the earliest issue within 30 days of each fall
    assert at[0.5]["warned_7_days_ahead"] == 1.0


def test_a_forecast_that_never_sees_a_fall_warns_of_none():
    model = assess(blind=Blind)["models"]["blind"]

    assert model["falls"]["by_probability"][0]["pod"] == 0.0
    assert model["falls"]["by_probability"][0]["median_lead_days"] is None
    events = model["events"]["14"]
    assert events["by_probability"][0]["hits"] == 0 and events["by_probability"][0]["misses"] > 0


def test_events_by_horizon_count_hits_misses_and_false_alarms():
    events = assess(perfect=Perfect)["models"]["perfect"]["events"]["7"]

    row = events["by_probability"][0]
    assert row["misses"] == 0 and row["false_alarms"] == 0 and row["hits"] > 0
    assert row["pod"] == 1.0 and row["far"] == 0.0
    assert events["brier"] == pytest.approx(0.0)
    assert 0 < events["base_rate"] < 1
    assert sum(b["n"] for b in events["reliability"]) == events["n"]


def test_the_coverage_counts_how_often_the_river_fell_outside_the_band():
    perfect = assess(perfect=Perfect)["models"]["perfect"]["quantile_coverage"]["7"]
    blind = assess(blind=Blind)["models"]["blind"]["quantile_coverage"]["7"]

    assert perfect["all"]["below_p10"] == 0.0 and perfect["all"]["below_p05"] == 0.0
    assert blind["falling"]["below_p10"] > 0.7  # 5 of the 7 issues of the fall: the river ended below the band
    assert blind["all"]["below_p05"] is None  # no 5 % quantile to check


def test_an_issue_the_forecaster_cannot_forecast_is_left_out():
    model = assess(broken=Broken)["models"]["broken"]

    assert model["issues"] == 0 and model["falls"]["by_probability"][0]["warned"] == 0
