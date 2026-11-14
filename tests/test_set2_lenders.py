"""A lender recognised from its own deposits line, and its top line read as it files it (second list, 2026-11-14).

Bank of America and American Express stopped where JPMorgan does not: the app knew a bank only by the
RevenuesNetOfInterestExpense label on a revenue figure it had read. Bank of America files its revenue as Revenues,
and for American Express the contract-revenue label was read first, which is 10.5bn of an 18.9bn top line.
Both file us-gaap:Deposits. Nothing is estimated and no check is changed: a company that files a deposits balance
is a financial company, as JPMorgan already is, and a filer that states revenue net of interest expense has that
as its revenue.
"""
from tests.test_set2_filed_labels import _evidence, _rows, _valued
from tradingagents.agents.evidence_validation import financial_kind

DEPOSITS = {"Deposits": {"units": {"USD": [{"end": "2026-03-31", "val": 2010000000000, "filed": "2026-04-28", "form": "10-Q"}]}}}
REVENUES = {"Revenues": {"units": {"USD": _rows([26000000000, 28000000000, 30272000000])}}}


def test_a_company_that_files_a_deposits_balance_is_a_bank(monkeypatch, tmp_path):
    assert financial_kind(_evidence(monkeypatch, tmp_path, {**REVENUES, **DEPOSITS})) == "bank"
    assert financial_kind(_evidence(monkeypatch, tmp_path, REVENUES)) is None


def test_a_company_with_no_deposits_line_gets_no_empty_deposits_row(monkeypatch, tmp_path):
    assert not [f for f in _evidence(monkeypatch, tmp_path, REVENUES).facts if f.metric == "Deposits"]


def test_revenue_net_of_interest_expense_is_the_top_line_of_a_filer_that_states_it(monkeypatch, tmp_path):
    package = _evidence(monkeypatch, tmp_path, {
        "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": _rows([9000000000, 9800000000, 10517000000])}},
        "RevenuesNetOfInterestExpense": {"units": {"USD": _rows([17000000000, 18000000000, 18907000000])[1:]}}})
    revenue = [f for f in _valued(package, "Revenue") if f.origin == "reported"]
    # The contract-revenue figure never stands in for a period the top line does not cover.
    assert [f.value for f in revenue] == [18000000000, 18907000000]
    assert all("RevenuesNetOfInterestExpense" in f.locator for f in revenue)


def test_a_filer_stating_the_same_top_line_under_revenues_keeps_both_labels(monkeypatch, tmp_path):
    """JPMorgan: Revenues for some periods, RevenuesNetOfInterestExpense for others, the same figure where both exist."""
    package = _evidence(monkeypatch, tmp_path, {
        "Revenues": {"units": {"USD": _rows([45000000000, 46000000000, 49836000000])[:2]}},
        "RevenuesNetOfInterestExpense": {"units": {"USD": _rows([45000000000, 46000000000, 49836000000])[1:]}}})
    assert [f.value for f in _valued(package, "Revenue") if f.origin == "reported"] == [45000000000, 46000000000, 49836000000]
