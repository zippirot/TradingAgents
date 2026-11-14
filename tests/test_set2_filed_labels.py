"""Figures a company files under a label the app did not read (second list, 2026-11-14).

Booking files no NetIncomeLoss in its 10-Q or 10-K: its income statement line is the income available to common
holders, and it has no preferred shares, participating securities or outside owners. NextEra's revenue line is
RegulatedAndUnregulatedOperatingRevenue. TJX's is RevenueFromContractWithCustomerIncludingAssessedTax. Each run
stopped at "Missing or incompatible statements". Nothing is estimated: each figure is the filed one, read only
when the labels read first give no revenue or net income at all, and the source label stays on the fact.
"""
import pytest

from tradingagents.agents.evidence_validation import validate_calculation_lineage
from tradingagents.dataflows.financial_evidence import derive_common_income_as_net_income
from tradingagents.dataflows.vendors import sec_edgar

QUARTERS = [("2025-04-01", "2025-06-30"), ("2025-07-01", "2025-09-30"), ("2026-01-01", "2026-03-31")]


def _rows(values, form="10-Q", filed="2026-04-28"):
    return [{"start": start, "end": end, "val": value, "filed": filed, "form": form, "accn": "0001075531-26-000020"}
            for (start, end), value in zip(QUARTERS, values, strict=True)]


def _evidence(monkeypatch, tmp_path, gaap, **kwargs):
    gaap = {"Assets": {"units": {"USD": [{"end": "2026-03-31", "val": 500, "filed": "2026-04-28", "form": "10-Q"}]}},
            "OperatingIncomeLoss": {"units": {"USD": _rows([1, 2, 3])}}, **gaap}
    monkeypatch.setattr(sec_edgar, "cik_for", lambda ticker: "0001075531")
    monkeypatch.setattr(sec_edgar, "get_config", lambda: {"data_cache_dir": str(tmp_path)})
    monkeypatch.setattr(sec_edgar, "_cached_json", lambda *args: {"cik": 1075531, "facts": {"us-gaap": gaap}})
    return sec_edgar.get_financial_evidence("BKNG", "2026-06-01", **kwargs)


def _valued(package, metric):
    return sorted((f for f in package.facts if f.metric == metric and f.value is not None), key=lambda f: str(f.period_end))


COMMON = {"NetIncomeLossAvailableToCommonStockholdersBasic": {"units": {"USD": _rows([895000000, 2748000000, 1083000000])}}}


def test_income_available_to_common_holders_is_net_income_when_no_one_else_has_a_claim(monkeypatch, tmp_path):
    package = _evidence(monkeypatch, tmp_path, COMMON)
    income = _valued(package, "Net Income")
    assert [f.value for f in income] == [895000000, 2748000000, 1083000000]
    assert all(f.origin == "derived" and f.formula_id == "income_available_to_common_without_other_claims_v1" for f in income)
    numerator = next(f for f in _valued(package, "Basic Earnings Numerator") if str(f.period_end) == "2026-03-31")
    assert income[-1].input_fact_ids == (numerator.fact_id,)
    assert validate_calculation_lineage(package) == []
    assert not [f for f in package.facts if f.metric == "Net Income" and f.value is None]      # the empty placeholder is gone


@pytest.mark.parametrize("tag", ["PreferredStockDividendsIncomeStatementImpact", "DividendsPreferredStock",
                                 "UndistributedEarningsLossAllocatedToParticipatingSecuritiesBasic",
                                 "NetIncomeLossAttributableToNoncontrollingInterest", "MinorityInterest"])
def test_another_claim_on_income_in_the_last_three_years_leaves_net_income_unavailable(monkeypatch, tmp_path, tag):
    other = {"units": {"USD": [{"start": "2024-01-01", "end": "2024-12-31", "val": 12, "filed": "2025-02-20", "form": "10-K"}]}}
    assert _valued(_evidence(monkeypatch, tmp_path, {**COMMON, tag: other}), "Net Income") == []


def test_a_filed_net_income_is_never_replaced(monkeypatch, tmp_path):
    direct = {"NetIncomeLoss": {"units": {"USD": _rows([900000000, 2750000000, 1090000000])}}}
    income = _valued(_evidence(monkeypatch, tmp_path, {**COMMON, **direct}), "Net Income")
    assert [f.value for f in income] == [900000000, 2750000000, 1090000000] and all(f.origin == "reported" for f in income)


def test_the_bridge_refuses_a_package_with_an_outside_owner():
    from tests.test_profit_without_noncontrolling import _flow
    numerator = _flow("Basic Earnings Numerator", 1083)
    assert derive_common_income_as_net_income(numerator, ()).value == 1083
    with pytest.raises(ValueError, match="noncontrolling"):
        derive_common_income_as_net_income(numerator, (_flow("Net Income Attributable to Noncontrolling Interests", 5),))
    with pytest.raises(ValueError, match="consolidated profit"):
        derive_common_income_as_net_income(numerator, (_flow("Consolidated Profit (Loss)", 1100),))


@pytest.mark.parametrize("tag", ["RegulatedAndUnregulatedOperatingRevenue",
                                 "RevenueFromContractWithCustomerIncludingAssessedTax"])
def test_a_revenue_line_filed_under_another_label_is_read_when_the_usual_labels_give_nothing(monkeypatch, tmp_path, tag):
    package = _evidence(monkeypatch, tmp_path, {tag: {"units": {"USD": _rows([6700000000, 7966000000, 6701000000])}}})
    revenue = [f for f in _valued(package, "Revenue") if f.origin == "reported"]
    assert [f.value for f in revenue] == [6700000000, 7966000000, 6701000000] and all(tag in f.locator for f in revenue)


def test_the_total_revenue_line_is_preferred_to_the_contract_revenue_line(monkeypatch, tmp_path):
    """NextEra tags both: contract revenue (6.1bn) is part of its operating revenue (6.7bn)."""
    package = _evidence(monkeypatch, tmp_path, {
        "RegulatedAndUnregulatedOperatingRevenue": {"units": {"USD": _rows([6700000000, 7966000000, 6701000000])}},
        "RevenueFromContractWithCustomerIncludingAssessedTax": {"units": {"USD": _rows([6000000000, 7400000000, 6100000000])}}})
    assert [f.value for f in _valued(package, "Revenue") if f.origin == "reported"] == [6700000000, 7966000000, 6701000000]


def test_the_other_labels_never_fill_in_beside_a_usual_one(monkeypatch, tmp_path):
    """One definition per company: a period the usual label does not cover stays uncovered."""
    usual = {"units": {"USD": _rows([0, 0, 110])[-1:]}}
    package = _evidence(monkeypatch, tmp_path, {
        "Revenues": usual,
        "RevenueFromContractWithCustomerIncludingAssessedTax": {"units": {"USD": _rows([100, 100, 100])}}})
    assert [f.value for f in _valued(package, "Revenue") if f.origin == "reported"] == [110]
