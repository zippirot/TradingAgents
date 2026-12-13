"""The decision card says how its horizon relates to a valuation dated at the cases' period end.

Found 2026-12-02 (ledger): 10 of 12 scored reports were marked down because a six-month decision rested on a
value dated about 17 months out and the report never said how the two relate. The user's decision
(2026-12-13): the horizon is the date the decision is due for review, not a holding or forecast period.

Boundary: one sentence on the card, built from the recorded horizon and the accepted cases' period ends. It
appears only when a yearly return was computed; no figure, view or rating changes; nothing is forecast.
"""
from tests.test_required_return import RETURN, _three
from tests.test_scenario_decision import _reject, _state
from tradingagents.agents.decision_context import horizon_basis
from tradingagents.agents.scenario_decision import summarize

HORIZON = {"text": "6 months (configured default)", "value": "6 months", "status": "explicit"}
ALL = [{"case_id": name, "version": 1, "disposition": "accepted", "reason": "r", "weight": weight}
       for name, weight in (("base", 0.34), ("down", 0.33), ("up", 0.33))]


def _summary(view):
    return summarize({**_state(view, rating="Hold"), "trade_date": "2026-11-10", "required_return": RETURN}, _three())


def test_the_card_says_the_horizon_is_a_review_date_and_the_valuation_a_yearly_rate_to_the_period_end():
    summary = _summary(ALL)
    end = next(case["period_end"] for case in summary["cases"] if case.get("disposition") == "accepted")
    text = horizon_basis(HORIZON, summary)
    assert "6 months is when this decision is due for review" in text
    assert "not a period the valuation forecasts" in text
    assert f"yearly rate of return from the close to the accepted cases' period end ({end})" in text
    assert "No price is forecast for the review date" in text


def test_a_horizon_the_manager_stated_is_quoted_as_given():
    assert "3 months is when" in horizon_basis({"text": "3 months", "status": "explicit"}, _summary(ALL))


def test_nothing_is_said_without_a_yearly_return_or_without_a_horizon():
    assert horizon_basis(HORIZON, None) == ""
    assert horizon_basis(HORIZON, _summary([_reject(name) for name in ("base", "down", "up")])) == ""
    assert horizon_basis({"text": "not stated", "status": "missing"}, _summary(ALL)) == ""


def test_the_sentence_sits_on_the_rendered_card_after_the_horizon():
    import inspect

    from tradingagents.agents import decision_context
    source = inspect.getsource(decision_context.render_decision_context)
    assert source.index("**Horizon**") < source.index("horizon_basis(")
