"""Tables of period-end values say so, and point to the decision card for the value today.

Found 2026-12-02 (ledger): 7 of 12 scored reports were marked down because one section said "Future values
are undiscounted" / "not discounted to today" / "no ... discounting is inferred" while the decision card rates
the stock on values brought back at the required return. Each sentence was true of its own table and read as
a statement about the whole report. Present in every report of the installed version (100 of 100 checked).

Boundary: wording of three printed sentences only. No figure, rating or calculation changes.
"""
from tests import test_mechanical_valuation as mech
from tests.test_case_valuation import revenue_case
from tests.test_report_presentation import ev_request
from tests.test_shared_valuation import state
from tests.test_valuation import evidence
from tradingagents.agents import mechanical_valuation as grid
from tradingagents.agents.schemas import render_target_result
from tradingagents.agents.shared_valuation import prepare_shared_valuation, render_shared_valuation
from tradingagents.agents.valuation import validate_target

BARE = ("Future values are undiscounted", "not discounted to today.", "discounting is inferred")
POINTER = "the decision card"


def _checked(text):
    assert not any(phrase in text for phrase in BARE), text
    assert "period end" in text and POINTER in text


def test_the_shared_scenario_table_scopes_its_statement_to_the_table():
    _checked(render_shared_valuation(prepare_shared_valuation(state([revenue_case()]))))


def test_the_mechanical_sensitivity_section_scopes_its_statement(monkeypatch):
    prepared, _ = mech.prepared(monkeypatch)
    _checked(grid.render_mechanical_valuation_grid(grid.mechanical_valuation_grid(prepared)))


def test_the_target_block_scopes_its_statement():
    _checked(render_target_result(validate_target(ev_request(), evidence())))
