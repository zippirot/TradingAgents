"""The analyst is asked for an upside case as plainly as for a downside one.

Block 2 of the loop, 2026-11-14 (the same facts should give the same view). Across 221 priced runs on the second
list, 10 priced two cases, and in 9 of those the analyst had submitted a base and a downside and no upside: the
instruction asked for "an upside case when one is supportable". A base and a downside alone lean the weighted
value downward, and between two identical runs a dropped upside moved the return gap about 13 points against
about 3 otherwise.

Boundary: wording only. The analyst may still leave the upside out when none can be stated, and must then say
why. Nothing is added by code, the Portfolio Manager still accepts or rejects each case, and at most three cases
are taken, as before.
"""
from tradingagents.agents.analysts.fundamentals_analyst import SHARED_VALUATION_INPUTS


def test_the_three_cases_are_asked_for_together():
    assert "Submit three cases: a base case, a downside case and an upside case" in SHARED_VALUATION_INPUTS
    assert "an upside case when one is supportable" not in SHARED_VALUATION_INPUTS


def test_leaving_the_upside_out_needs_a_stated_reason_and_the_other_rules_stand():
    assert "leave the upside out only when" in SHARED_VALUATION_INPUTS and "say why in your narrative" in SHARED_VALUATION_INPUTS
    assert "the Portfolio Manager must accept or reject each one" in SHARED_VALUATION_INPUTS
    assert "at most three objects" in SHARED_VALUATION_INPUTS
    assert "An empty list is valid only when no case can be supported" in SHARED_VALUATION_INPUTS
