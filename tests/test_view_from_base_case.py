"""The valuation is read from the base case; the other accepted cases are the range. No weights.

Found 2026-11-16 (ledger): the manager gave one third each in 192 of 192 saved runs, and every one of twelve
scored reports was marked down for a return resting on weights nobody argued for. The upside and downside sit
evenly round the base, so equal weights and the base case gave nearly the same figure (3 of 94 views differ at
50/25/25, 6 on the base alone). The user's decision: read the view from the base case.

Boundary: only what the valuation is read from changes. The manager still accepts or rejects each case and
sets the view and the rating; code changes neither. With no accepted base case the plain average of the
accepted cases is used, as equal weights gave before.
"""
from decimal import Decimal

from tests.test_required_return import RETURN, _three
from tests.test_scenario_decision import _reject, _state
from tradingagents.agents.scenario_decision import (
    priced_cases,
    render,
    render_cases_for_manager,
    retry_feedback,
    summarize,
    view_problems,
    with_value_today,
)
from tradingagents.agents.schemas import RequiredHorizonPortfolioDecision


def _take(case_id, **extra):
    return {"case_id": case_id, "version": 1, "disposition": "accepted", "reason": "r", **extra}


ALL = [_take("base"), _take("down"), _take("up")]


def _summary(view, rating="Hold"):
    return summarize({**_state(view, rating=rating), "trade_date": "2026-11-10", "required_return": RETURN}, _three())


def _q(value, places="0.01"):
    return Decimal(value).quantize(Decimal(places))


def test_an_accepted_case_needs_no_weight():
    assert view_problems(priced_cases(_three()), ALL) == []


def test_the_valuation_is_the_base_case_and_the_other_cases_are_the_range():
    summary = _summary(ALL)
    assert summary["basis"] == "base_case"
    assert _q(summary["weighted_value"]) == Decimal("77.22")
    assert _q(summary["weighted_annual_return"], "0.001") == Decimal("-0.012")     # 77.22 against a 78.30 close
    assert (summary["range"]["low"], summary["range"]["high"]) == ("42.93", "103.25")
    assert _q(summary["range_today"]["low"]) == Decimal("38.57") and _q(summary["range_today"]["high"]) == Decimal("92.76")
    assert summary["sturdiness"] is None and summary["weights_decide"] is False and summary["weights_unequal"] is False


def test_a_weight_the_manager_gives_anyway_changes_nothing():
    tilted = [_take("base", weight=0.2), _take("down", weight=0.05), _take("up", weight=0.75)]
    for key in ("weighted_value", "weighted_value_today", "weighted_annual_return", "return_gap_points", "basis"):
        assert _summary(tilted)[key] == _summary(ALL)[key]


def test_without_an_accepted_base_case_the_plain_average_is_used_as_before():
    summary = _summary([_reject("base"), _take("down"), _take("up")])
    assert summary["basis"] == "average"
    assert _q(summary["weighted_value"]) == Decimal("73.09")                       # (42.93 + 103.25) / 2
    assert summary["sturdiness"] is not None


def test_the_report_says_what_the_view_rests_on_and_what_each_other_case_alone_would_read():
    text = "\n".join(render(_summary(ALL)))
    assert "read from the base case" in text
    assert "base-case value 77.22 USD/shares" in text and "base-case value today" in text
    assert "the base case returns" in text
    assert "weight" not in text.lower().replace("standard weight", "")
    # Down case alone -40.9% a year, up case alone +27.4%: against a required 9.86% and the 3-point default band.
    assert "on the downside case alone the gap is -50.8 points (Unattractive)" in text
    assert "on the upside case alone +17.5 points (Attractive)" in text
    average = "\n".join(render(_summary([_reject("base"), _take("down"), _take("up")])))
    assert "average of the accepted cases" in average and "base-case value" not in average


def test_the_manager_is_not_asked_for_weights():
    cases = with_value_today(priced_cases(_three()), {"trade_date": "2026-11-10", "required_return": RETURN})
    text = render_cases_for_manager(cases, RETURN)
    assert "Do not give weights" in text and "read from the base case" in text
    assert "weight_basis" not in text and "Start from equal weights" not in text
    assert "weight_basis" not in RequiredHorizonPortfolioDecision.model_fields
    schema = RequiredHorizonPortfolioDecision.model_json_schema()["properties"]["scenario_view"]
    assert "weight" not in schema["anyOf"][0]["items"]["properties"]
    assert "weight" not in retry_feedback({**_state(ALL, rating="Hold"), "trade_date": "2026-11-10",
                                           "required_return": RETURN}, _three()).lower()
