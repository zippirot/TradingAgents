"""The Portfolio Manager is told how wide "Fair" is before it gives its view of the stock.

Two-loop run, 2026-11-15. The caller sets the Fair band (the user's is 15 points); code reads the scenarios with
it; the manager was asked for "Attractive, Fair or Unattractive against the required return" and never told the
width. On the third list at a 15-point band the manager called 16 of 82 stocks Unattractive where its own accepted
scenarios read Fair, all rated Underweight; those stocks then beat the market by 1.6 points on average.

Boundary: one sentence stating the band and what it means. The view is still the manager's own and may differ with
a reason from outside the scenarios; code never changes it. With no band given the text is as before.
"""
from decimal import Decimal

from tests.test_required_return import RETURN, _three
from tradingagents.agents.scenario_decision import (
    priced_cases,
    render_cases_for_manager,
    with_value_today,
)

CASES = with_value_today(priced_cases(_three()), {"trade_date": "2026-11-10", "required_return": RETURN})


def test_the_band_is_stated_with_its_source():
    text = render_cases_for_manager(CASES, RETURN, band=(Decimal(15), "portfolio file"))
    assert ("Fair means the return your accepted cases give is within 15 points of the required return, above or "
            "below (the caller's setting, from the portfolio file)") in text
    assert "A missing figure or an unanswered question is not by itself evidence against the stock" in text
    default = render_cases_for_manager(CASES, RETURN, band=(Decimal(3), "app setting"))
    assert "within 3 points of the required return" in default and "(the app's default)" in default


def test_without_a_band_the_instruction_reads_as_before():
    assert "Fair means the return" not in render_cases_for_manager(CASES, RETURN)
    assert render_cases_for_manager([], band=(Decimal(15), "portfolio file")) == "No priced scenario case in this run; omit scenario_view."
