"""The note under a Conditional Hold gives the distance from the required return, not the word "close".

Flagged by the evaluator on 6 of 12 loop reports scored 2026-11-15: with the Fair band at 15 points, a
return 12.6 points under the required return (Merck) and one 13.1 points over it (Eli Lilly) were both
described as "close to the required return".
"""
from tradingagents.agents.output_validation import _conditional_note


def _card(gap, band="15.0", conditional=True):
    return {"scenario_decision": {"conditional_hold": conditional, "return_gap_points": gap, "hold_band": {"points": band}}}


def test_the_note_states_how_far_the_return_is_from_the_required_return_and_the_band():
    under = _conditional_note(_card("-12.6"))
    assert "12.6 points below the required return" in under and "inside the 15.0-point band" in under
    assert "13.1 points above the required return" in _conditional_note(_card("13.08"))
    assert "close to" not in under


def test_without_a_measured_gap_the_note_claims_no_distance_and_other_ratings_get_no_note():
    note = _conditional_note(_card(None))
    assert note.startswith("**Rating note**: Conditional Hold.") and "close to" not in note and "points" not in note
    assert _conditional_note(_card("-12.6", conditional=False)) == ""
