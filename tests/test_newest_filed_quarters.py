"""The decision card sets each earnings forecast against the newest filed quarters, not only the last full year.

Found 2026-11-15 and again 2026-12-13 (ledger): 7 of 12 scored reports were marked down because a forecast
for a later year was measured only against the last full year while newer quarters were filed. Lockheed
Martin, 2026-08-03: filed 2025 was 21.49 (a charge year); the last four filed quarters come to 27.12; the base
forecast of 31.41 read as 46% growth and is 16% over the last four quarters.

Boundary: the figure is built only from single filed values (the year, plus the months filed since, less the
same months a year earlier) and is printed on the decision card only, after the manager has decided. The
lines the agents read are unchanged. Where the filed figures do not allow it, nothing is printed.
"""
from tests.test_earnings_anchor import _fact
from tradingagents.agents.earnings_anchor import earnings_anchor, since_last_year
from tradingagents.agents.scenario_decision import render_filed_since

LMT = [_fact("fy25", "2025-01-01", "2025-12-31", "21.49"), _fact("h1-25", "2025-01-01", "2025-06-29", "8.75"),
       _fact("q1-26", "2026-01-01", "2026-03-29", "6.44"), _fact("h1-26", "2026-01-01", "2026-06-28", "14.38")]
LMT_CASE = {"method": "earnings_case", "eps_fact_id": "fy25",
            "forecast": {"value": "31.41", "period_start": "2027-01-01", "period_end": "2027-12-31"}}
SINCE = {"start": "2026-01-01", "through": "2026-06-28", "filed": "14.38", "year_earlier": "8.75", "trailing": "27.12"}


def test_the_last_four_filed_quarters_are_worked_out_from_single_filed_values_only():
    assert since_last_year(LMT, LMT[0]) == SINCE                          # 21.49 + 14.38 - 8.75 = 27.12
    assert since_last_year(LMT[:2], LMT[0]) is None                       # nothing filed after the year
    assert since_last_year([*LMT, _fact("h1-26b", "2026-01-01", "2026-06-28", "14.30")], LMT[0])["through"] == "2026-03-29"
    alone = since_last_year([LMT[0], LMT[3]], LMT[0])                     # no same months a year earlier
    assert alone["trailing"] is None and alone["year_earlier"] is None


def test_the_record_is_kept_and_the_lines_the_agents_read_are_unchanged():
    anchor = earnings_anchor(LMT_CASE, LMT, "2026-08-03", None)
    assert anchor["since_year"] == SINCE
    assert len(anchor["lines"]) == 1 and "27.12" not in anchor["lines"][0]
    current = {**LMT_CASE, "forecast": {"value": "29.00", "period_start": "2026-01-01", "period_end": "2026-12-31"}}
    assert earnings_anchor(current, LMT, "2026-08-03", None)["since_year"] is None   # that year has its own fuller line


def _case(role, eps, since=SINCE):
    return {"role": role, "forecast_eps": eps, "filed_since": since, "disposition": "accepted"}


def test_the_card_states_the_newer_months_and_each_forecast_against_the_last_four_quarters():
    text = " ".join(render_filed_since([_case("base", "31.41"), _case("downside", "26.00"), _case("upside", "35.00")]))
    assert "14.38 for 2026-01-01 to 2026-06-28, 64.3% above the 8.75 of the same months a year earlier" in text
    assert "The last four filed quarters come to 27.12" in text and "do not add exactly" in text
    assert "base 31.41 is 15.8% above" in text and "downside 26.00 is 4.1% below" in text and "upside 35.00 is 29.1% above" in text
    assert "The agents measured their forecasts against the filed year" in text


def test_nothing_is_printed_where_the_filed_figures_do_not_allow_it():
    assert render_filed_since([_case("base", "31.41", None)]) == []
    assert render_filed_since([]) == []
    partial = {**SINCE, "year_earlier": None, "trailing": None}
    text = " ".join(render_filed_since([_case("base", "31.41", partial)]))
    assert "14.38 for 2026-01-01 to 2026-06-28" in text and "four filed quarters" not in text and "base 31.41" not in text
