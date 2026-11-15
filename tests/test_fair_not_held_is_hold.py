"""A Fair stock that is not held is a Hold unless a portfolio reason is named.

Two-loop run, 2026-11-15, at the user's 15-point Fair band: on the second list 32 of 51 Fair stocks that the
portfolio does not hold were rated Underweight, and 21 of 33 on the third. The reasons restated the valuation
("the return falls below the required return") or said "Underweight means no purchase". With nothing held there
is nothing to trim, and on the caller's scale Hold already opens no position. So the reports read Underweight
for most stocks whose own valuation said Fair.

Boundary: only this case (view Fair, nothing held, a rating below Hold). The manager is told the rule before
deciding and is asked once; code says what follows from the scale and never changes the rating. A stock that is
held, any other view, and a run with no sizing inputs are read as before.
"""
from tests.test_fair_at_standard_is_hold import _with
from tests.test_required_return import RETURN, _three
from tradingagents.agents.scenario_decision import (
    priced_cases,
    render,
    render_cases_for_manager,
    retry_feedback,
    summarize,
    with_value_today,
)


def test_an_underweight_on_a_fair_stock_that_is_not_held_is_named_for_what_it_is():
    summary = summarize(_with("Underweight", 0), _three())
    assert summary["contrary_basis"] == "fair_not_held"
    card = "\n".join(render(summary))
    assert "nothing is held and the stock view is Fair, so the action that follows from the scale is Hold" in card
    held = summarize(_with("Hold", 0), _three())
    assert held["contrary_basis"] is None and "follows from the scale is Hold" not in "\n".join(render(held))


def test_other_combinations_are_not_touched():
    assert summarize(_with("Underweight", 0, stock_view="Unattractive"), _three())["contrary_basis"] != "fair_not_held"
    assert summarize(_with("Overweight", 0), _three())["contrary_basis"] == "action_against_view"     # an addition is a real action
    assert summarize(_with("Underweight", 400), _three())["contrary_basis"] == "action_against_view"  # held large: as before
    assert summarize(_with("Underweight", 50), _three())["contrary_basis"] == "fair_at_standard"      # held at standard: as before
    no_inputs = _with("Underweight", 0)
    no_inputs.pop("portfolio_inputs")
    assert summarize(no_inputs, _three())["contrary_basis"] == "action_against_view"


def test_the_manager_is_told_the_rule_and_asked_once_whatever_reason_it_gave():
    cases = with_value_today(priced_cases(_three()), {"trade_date": "2026-11-10", "required_return": RETURN})
    assert "So is a Fair stock that is not held" in render_cases_for_manager(cases, RETURN)
    given = _with("Underweight", 0, reason="The return falls below the required return, so no purchase.")
    text = retry_feedback(given, _three())
    assert "a Fair stock that is not held is a Hold" in text and "Restating the valuation is not a portfolio reason" in text
    assert "not held is a Hold" not in retry_feedback(_with("Hold", 0), _three())
    assert "not held is a Hold" not in retry_feedback(_with("Underweight", 0, stock_view="Unattractive"), _three())
