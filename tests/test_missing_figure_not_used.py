"""A missing net-debt or cash-spending figure stops the run only when a number in the decision depends on it.

Agreed with the user 2026-11-14 (second list: Procter & Gamble, Thermo Fisher, T-Mobile; first list: McDonald's,
Pfizer, Caterpillar, DOCN). Their filings do not state lease payments or a borrowings breakdown on their own, so
net debt or cash spending cannot be established, and every run stopped. An earnings case is earnings per share
times a multiple: it uses neither figure.

Boundary. Only the two checks named here, only when "unavailable" (a contradiction still stops), only when they
are the sole thing stopping the run, and only when every valuation case that priced is an earnings case. A case
that needs the figure, no priced case at all, or any other failed check: the run stops as before. Nothing is
estimated; the report names the missing figure. Banks and insurers keep their own path.
"""
from tradingagents.agents.evidence_validation import (
    decision_uses_missing,
    evidence_quality,
    perimeter_only_gaps,
    settle_missing_figures,
)

PASSING = [{"code": code, "status": "pass", "message": "ok"} for code in (
    "source_integrity", "core_statements", "balance_sheet", "equity_movement", "disclosure_coverage", "material_claims")]
DEBT = {"code": "obligation_perimeter", "status": "unavailable", "message": "borrowings, equipment not established"}
CASH = {"code": "cash_flow_perimeter", "status": "unavailable", "message": "Lease/equipment principal cash-flow coverage unavailable"}


def _case(method, status="supported", net=None):
    return {"name": "Base", "request": {"method": method}, "result": {"status": status, "method": method, "net_obligations": net}}


EARNINGS = {"status": "available", "rows": [_case("earnings_case"), _case("earnings_case")]}


def test_only_the_two_figures_alone_and_unavailable_are_held_for_the_cases():
    assert perimeter_only_gaps(evidence_quality([*PASSING, DEBT, CASH])) == ("obligation_perimeter", "cash_flow_perimeter")
    assert perimeter_only_gaps(evidence_quality([*PASSING, {**DEBT, "status": "pass"}, CASH])) == ("cash_flow_perimeter",)
    assert perimeter_only_gaps(evidence_quality([*PASSING, {**DEBT, "status": "fail"}, CASH])) == ()       # a contradiction
    broken = [c for c in PASSING if c["code"] != "core_statements"] + [{"code": "core_statements", "status": "unavailable", "message": "Revenue missing"}]
    assert perimeter_only_gaps(evidence_quality([*broken, DEBT, CASH])) == ()                                # another stop
    assert perimeter_only_gaps(evidence_quality([*PASSING, {**DEBT, "status": "pass"}, {**CASH, "status": "pass"}])) == ()


def test_an_earnings_case_uses_neither_figure_and_anything_else_does():
    for code in ("obligation_perimeter", "cash_flow_perimeter"):
        assert decision_uses_missing(code, EARNINGS) is None
        assert "no valuation case" in decision_uses_missing(code, {"status": "unavailable", "rows": []})
        assert "no valuation case" in decision_uses_missing(code, {"status": "available", "rows": [_case("earnings_case", "unsupported")]})
        assert "no valuation case" in decision_uses_missing(code, {})
        mixed = {"status": "available", "rows": [_case("earnings_case"), _case("revenue_case", net="120")]}
        assert "revenue case" in decision_uses_missing(code, mixed)


def test_the_run_continues_on_earnings_cases_and_the_report_names_what_is_missing():
    stopped = {"evidence_quality": evidence_quality([*PASSING, DEBT, CASH]), "final_rating": "REVIEW",
               "final_trade_decision": "Research incomplete", "canonical_financial_context": "the figures"}
    seen = {}

    def price(trial):
        seen.update(trial)
        return EARNINGS

    update, scenarios = settle_missing_figures(stopped, price)
    assert seen["evidence_quality"]["status"] == "limited" and "final_rating" not in seen      # cases are priced as for a live run
    assert scenarios is EARNINGS and update["evidence_quality"]["status"] == "limited"
    assert "final_rating" not in update and "final_trade_decision" not in update
    assert update["fundamentals_report"] == "the figures"
    text = " ".join(update["evidence_quality"]["warnings"])
    assert "Net debt is not established" in text and "Cash spending is not established" in text
    assert "no figure in this decision uses it" in text and "borrowings, equipment not established" in text


def test_the_run_still_stops_when_a_case_needs_the_figure_or_none_priced():
    stopped = {"evidence_quality": evidence_quality([*PASSING, DEBT]), "final_rating": "REVIEW",
               "final_trade_decision": "Research incomplete", "canonical_financial_context": "the figures"}
    for record in ({"status": "available", "rows": [_case("revenue_case", net="120")]}, {"status": "unavailable", "rows": []}):
        update, scenarios = settle_missing_figures(stopped, lambda trial, record=record: record)
        assert scenarios is None and update["final_rating"] == "REVIEW"
        assert update["evidence_quality"]["status"] == "insufficient" and "fundamentals_report" not in update
        assert any("borrowings, equipment not established" in c["message"] and ("revenue case" in c["message"] or "no valuation case" in c["message"])
                   for c in update["evidence_quality"]["checks"])
        assert "no valuation case" in update["final_trade_decision"] or "revenue case" in update["final_trade_decision"]


def test_a_run_stopped_for_any_other_reason_is_left_exactly_as_it_was():
    broken = [c for c in PASSING if c["code"] != "balance_sheet"] + [{"code": "balance_sheet", "status": "fail", "message": "does not balance"}]
    stopped = {"evidence_quality": evidence_quality([*broken, DEBT]), "final_rating": "REVIEW"}
    update, scenarios = settle_missing_figures(stopped, lambda trial: (_ for _ in ()).throw(AssertionError("must not price")))
    assert update is stopped and scenarios is None
    live = {"evidence_quality": evidence_quality([*PASSING, {**DEBT, "status": "pass"}, {**CASH, "status": "pass"}])}
    assert settle_missing_figures(live, lambda trial: EARNINGS) == (live, None)


def test_a_bank_keeps_its_own_path():
    quality = evidence_quality([*PASSING, DEBT, CASH], financial="bank")
    assert quality["status"] == "limited" and perimeter_only_gaps(quality) == ()
