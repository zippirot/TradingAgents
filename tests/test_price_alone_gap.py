"""The decision card states the gap on the price alone, then the gap with the dividend: two different figures.

Flagged by the evaluator on 10 of 12 loop reports scored 2026-11-15. Lockheed Martin as of 2026-08-03: the
card read "returns +4.7% a year against a required 9.75%, a gap of -2.8 points. Those figures are the price
alone. Adding the dividend ... the gap is -2.8 points". On the price alone the gap is -5.0.
"""
from tradingagents.agents.scenario_decision import render_today_basis

LMT = {"direction_basis": "value_today", "weighted_value_today": "548.68", "weighted_today_vs_close_percent": "-6.4", "unit": "USD/shares",
       "range_today": {"low": "338.73", "high": "756.40"}, "range_today_vs_close_percent": {"low": "-42.2", "high": "29.0"},
       "weighted_annual_return": "0.0471", "required_return": {"rate": "0.0975"}, "direction": "below",
       "return_gap_points": "-2.76", "return_gap_before_dividend": "-5.04",
       "dividend": {"per_share": "13.35", "period_end": "2025-12-31", "yield_percent": "2.28"}, "cases": []}


def test_the_price_alone_gap_and_the_gap_with_the_dividend_are_each_printed_as_what_they_are():
    text = " ".join(render_today_basis(LMT))
    assert "against a required 9.75%, a gap of -5.0 points. Those figures are the price alone." in text
    assert "held at that rate, the gap is -2.8 points" in text


def test_with_no_dividend_the_one_gap_is_printed_as_before():
    plain = {key: value for key, value in LMT.items() if key not in ("dividend", "return_gap_before_dividend")}
    text = " ".join(render_today_basis(plain))
    assert "a gap of -2.8 points." in text and "price alone" not in text
