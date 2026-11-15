"""A figure the filing does not establish is named on the decision card, beside the valuation it was left out of.

Deferred finding from the second-list build (2026-11-14): when a run continues without net debt or cash spending,
the note saying so was printed only in the Evidence section, far below the rating.

Boundary: one line on the card, only when the evidence carries one of those advisory notes. It repeats what the
Evidence section says; it changes no figure, no reading and no rating. A run without such a note is unchanged.
"""
from tests.test_fair_at_standard_is_hold import _with
from tests.test_required_return import _three
from tradingagents.agents.scenario_decision import render, summarize

NOTES = ["Cash spending is not established and no figure in this decision uses it: Lease/equipment principal "
         "cash-flow coverage unavailable; closing balances do not establish payments during the period",
         "Net debt is not established and is not used for a financial company: unrestricted cash is not established",
         "Software capital spending not separately available"]


def test_the_card_names_what_was_left_out_of_the_valuation():
    state = _with("Hold", 50)
    state["evidence_quality"] = {"status": "limited", "warnings": NOTES}
    summary = summarize(state, _three())
    assert summary["not_established"] == ["Cash spending is not established and no figure in this decision uses it",
                                          "Net debt is not established and is not used for a financial company"]
    card = "\n".join(render(summary))
    assert "Left out of this valuation: Cash spending is not established and no figure in this decision uses it; " \
           "Net debt is not established and is not used for a financial company. The filing's own gap is in the " \
           "Evidence section." in card


def test_a_run_with_no_such_note_reads_as_before():
    plain = _with("Hold", 50)
    before = render(summarize(plain, _three()))
    noted = _with("Hold", 50)
    noted["evidence_quality"] = {"status": "limited", "warnings": NOTES[2:]}
    assert render(summarize(noted, _three())) == before and "Left out of this valuation" not in "\n".join(before)
