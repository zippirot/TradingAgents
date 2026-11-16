"""The manager's earlier case weights are the reference for the next decision; a flag means the case's own inputs."""

from tradingagents.agents.decision_brief import _case_weights, attach_weights, render


def _case(role, weight, disposition="accepted", name=None):
    return {"role": role, "name": name or role.title(), "disposition": disposition, "weight": weight}


THEN = {"decision_context": {"scenario_decision": {"status": "addressed", "cases": [
    _case("base", "0.45"), _case("downside", "0.45"), _case("upside", "0.10")]}}}


def _brief(filings=None):
    return {"version": 1, "status": "available", "parts_unavailable": [],
            "prior": {"decision_id": "b9dde628-x", "published_at": "2026-11-10 20:47 UTC", "rating": "Underweight",
                      "as_of": "2026-11-10", "label": "x"},
            "filings": filings if filings is not None else {"status": "known", "rows": []},
            "weights": _case_weights(THEN)}


def _now(base, down, up, **kw):
    return {"status": "addressed", "cases": [_case("base", base, **kw), _case("downside", down), _case("upside", up)]}


def test_the_earlier_weights_are_read_from_the_saved_card():
    assert [(row["role"], row["weight"]) for row in _case_weights(THEN)["rows"]] == [
        ("base", "0.45"), ("downside", "0.45"), ("upside", "0.10")]
    for snapshot in ({}, {"decision_context": {"scenario_decision": {"status": "unaddressed", "cases": []}}},
                     {"decision_context": {"scenario_decision": {"status": "addressed", "cases": [{"role": "base"}]}}}):
        assert _case_weights(snapshot) == {"status": "none", "rows": []}


def test_unchanged_weights_read_as_unchanged_and_changed_ones_are_named():
    same = attach_weights(_brief(), _now("0.45", "0.45", "0.1"))
    assert same["weights"]["changed"] is False
    # Weights are no longer asked for (tests/test_view_from_base_case.py), so the card prints no weights line.
    assert not any("weights" in text.lower() for text in render(same) + render(same, for_manager=True))
    moved = attach_weights(_brief(), _now("0.5", "0.35", "0.15"))
    assert moved["weights"]["changed"] is True


def test_a_rejection_counts_as_a_change_and_unmatched_cases_are_not_compared():
    rejected = attach_weights(_brief(), {"status": "addressed", "cases": [
        _case("base", "0.6"), _case("downside", None, disposition="rejected"), _case("upside", "0.4")]})
    assert rejected["weights"]["changed"] is True
    other = attach_weights(_brief(), {"status": "addressed", "cases": [_case("base", "0.5"), _case("bear", "0.5")]})
    assert other["weights"]["changed"] is None
    # Nothing to attach when this decision gave no usable answer, or the earlier one had none.
    assert "now" not in attach_weights(_brief(), {"status": "unaddressed", "cases": []})["weights"]
    plain = {**_brief(), "weights": {"status": "none", "rows": []}}
    assert attach_weights(plain, _now("0.5", "0.3", "0.2")) is plain
    assert attach_weights(None, _now("0.5", "0.3", "0.2")) is None


def test_weights_travel_from_one_publication_to_the_next_card(tmp_path, monkeypatch):
    from tests.test_assumption_history import inputs
    from tests.test_decision_brief import _published
    from tradingagents.agents.decision_brief import since_last_decision

    first = inputs()
    first["decision_context"]["scenario_decision"] = THEN["decision_context"]["scenario_decision"]
    config, _record = _published(tmp_path, monkeypatch, first)
    brief = since_last_decision(config, "DOCN", inputs())
    assert [row["weight"] for row in brief["weights"]["rows"]] == ["0.45", "0.45", "0.10"]


# What a flag means -----------------------------------------------------------------------------------

def _flagged(role, quote):
    from tests.test_disputed_case_range import inputs
    from tradingagents.agents.audit_pass import prepare_audit_dispositions

    value = inputs()
    value["advisory_audit"]["findings"][0].update(role=role, quoted_claim=quote)
    value["unvalidated_outputs"]["portfolio_manager"]["structured"]["audit_dispositions"] = [
        {"finding_id": f["finding_id"], "disposition": "accepted", "reason": "Reviewed"}
        for f in prepare_audit_dispositions(value)["findings"]]
    return value


def test_the_analysts_own_narrative_about_a_case_is_a_statement_not_a_disputed_input():
    from tradingagents.agents.decision_context import (
        prepare_decision_context,
        render_decision_context,
    )

    value = _flagged("fundamentals_analyst", "Funding is unassessed")
    card = prepare_decision_context(value)
    assert card["scenarios"]["disputed_count"] == 0
    text = render_decision_context(card)
    assert "corrects a statement the fundamentals analyst made about this case" in text
    assert "flagged by accepted audit finding" not in text


def test_a_finding_quoting_the_cases_own_input_still_disputes_it_whoever_is_named():
    from tradingagents.agents.decision_context import (
        prepare_decision_context,
        render_decision_context,
    )

    card = prepare_decision_context(_flagged("fundamentals_analyst", "The distinct equipment assumption."))
    assert card["scenarios"]["disputed_count"] == 1
    assert "flagged by accepted audit finding" in render_decision_context(card)


def test_a_role_outside_the_known_list_does_not_bypass_the_input_quote_rule():
    from tradingagents.agents.decision_context import prepare_decision_context

    assert prepare_decision_context(_flagged("valuation_reviewer", "Funding is unassessed"))["scenarios"]["disputed_count"] == 0
    assert prepare_decision_context(_flagged("valuation_reviewer", "The distinct equipment assumption."))["scenarios"]["disputed_count"] == 1
