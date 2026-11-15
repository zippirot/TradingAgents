"""Outside owners shown only in the total-equity line still enter the balance check.

Morgan Stanley, 2026-11-15 (third list, all four dates): assets 1,581,418m; liabilities 1,466,034m; parent equity
114,286m; total equity including noncontrolling interests 115,384m. It tags no separate noncontrolling-interest
balance, so the app kept only parent equity, found a 1,098m residual it could not assess, and stopped. Liabilities
plus total equity equals assets exactly.

Boundary: the total-equity line is kept when it differs from parent equity at the latest balance date; that
difference is the outside owners. Nothing is derived or assumed, and a filer whose two lines are equal, or who
files no total-equity line, is read exactly as before.
"""
from tests.test_set2_filed_labels import _evidence
from tradingagents.agents.evidence_validation import latest_balance_check
from tradingagents.dataflows.financial_evidence import TOTAL_EQUITY


def _instant(value):
    return {"units": {"USD": [{"end": "2026-03-31", "val": value, "filed": "2026-04-28", "form": "10-Q"}]}}


def _gaap(total_equity):
    gaap = {"Assets": _instant(1581418), "Liabilities": _instant(1466034), "StockholdersEquity": _instant(114286),
            "LiabilitiesAndStockholdersEquity": _instant(1581418)}
    if total_equity is not None:
        gaap["StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"] = _instant(total_equity)
    return gaap


def test_the_balance_closes_on_total_equity_when_it_differs_from_parent_equity(monkeypatch, tmp_path):
    package = _evidence(monkeypatch, tmp_path, _gaap(115384))
    assert [f.value for f in package.facts if f.metric == TOTAL_EQUITY and f.value is not None] == [115384]
    balance = latest_balance_check(package)
    assert balance.status == "pass" and balance.residual == 0


def test_a_filer_whose_two_equity_lines_agree_or_who_files_one_is_read_as_before(monkeypatch, tmp_path):
    for total in (114286, None):
        package = _evidence(monkeypatch, tmp_path, _gaap(total))
        assert not [f for f in package.facts if f.metric == TOTAL_EQUITY]
