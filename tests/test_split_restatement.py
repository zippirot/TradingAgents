"""Per-share figures filed before a share split are restated, with the proof taken from the filings.

Booking, 2026-11-14: a 25-for-1 split in early 2026. Its FY2025 diluted EPS, 165.57 on 32.6m shares, was filed
before the split; the price is on the new share count, so no valuation could be set against it. After a split a
company files an earlier period again on the new share count: Booking's first quarter of 2025 is filed as
33,093,000 diluted shares (2025-04-29) and as 827,000,000 (2026-04-28).

Boundary. A figure is restated only when (1) the filings carry one period's diluted share count on both bases,
(2) the ratio between them agrees within half a percent with the split in the price record between the two
filings, and (3) the figure was filed before the first filing on the new basis. The original stays in the
evidence, renamed "(before split)"; the restated figure is derived and names its inputs. Anything else: nothing
is restated and the run reads as before. Net income and every balance are untouched.
"""
from decimal import Decimal

import pytest

from tradingagents.agents.evidence_validation import validate_calculation_lineage
from tradingagents.dataflows.vendors import sec_edgar


def _row(start, end, value, filed, form="10-Q"):
    return {"start": start, "end": end, "val": value, "filed": filed, "form": form, "accn": f"0001075531-{filed[2:4]}-{filed[5:7]}{filed[8:]}"}


def _gaap(refiled_shares=827000000):
    return {
        "Assets": {"units": {"USD": [{"end": "2026-03-31", "val": 500, "filed": "2026-04-28", "form": "10-Q"}]}},
        "EarningsPerShareDiluted": {"units": {"USD/shares": [
            _row("2025-01-01", "2025-03-31", 10.07, "2025-04-29"), _row("2025-01-01", "2025-03-31", 0.4, "2026-04-28"),
            _row("2025-01-01", "2025-12-31", 165.57, "2026-02-18", "10-K"), _row("2026-01-01", "2026-03-31", 1.36, "2026-04-28")]}},
        "WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": [
            _row("2025-01-01", "2025-03-31", 33093000, "2025-04-29"), _row("2025-01-01", "2025-03-31", refiled_shares, "2026-04-28"),
            _row("2025-01-01", "2025-12-31", 32639000, "2026-02-18", "10-K"), _row("2026-01-01", "2026-03-31", 794000000, "2026-04-28")]}},
        "NetIncomeLoss": {"units": {"USD": [
            _row("2025-01-01", "2025-12-31", 5404000000, "2026-02-18", "10-K"), _row("2026-01-01", "2026-03-31", 1083000000, "2026-04-28")]}},
    }


def _evidence(monkeypatch, tmp_path, gaap, price_ratio=Decimal(25)):
    asked = []
    monkeypatch.setattr(sec_edgar, "cik_for", lambda ticker: "0001075531")
    monkeypatch.setattr(sec_edgar, "get_config", lambda: {"data_cache_dir": str(tmp_path)})
    monkeypatch.setattr(sec_edgar, "_cached_json", lambda *args: {"cik": 1075531, "facts": {"us-gaap": gaap}})
    monkeypatch.setattr(sec_edgar, "_price_record_split", lambda ticker, after, through, as_of: asked.append((after, through)) or price_ratio)
    return sec_edgar.get_financial_evidence("BKNG", "2026-06-01"), asked


def _one(package, metric, end, start=None):
    found = [f for f in package.facts if f.metric == metric and str(f.period_end) == end and f.value is not None
             and (start is None or str(f.period_start) == start)]
    assert len(found) == 1, (metric, end, found)
    return found[0]


def test_the_annual_figures_filed_before_the_split_are_restated(monkeypatch, tmp_path):
    package, asked = _evidence(monkeypatch, tmp_path, _gaap())
    eps = _one(package, "Diluted EPS", "2025-12-31", "2025-01-01")
    assert eps.value == Decimal("6.6228") and eps.origin == "derived" and eps.formula_id == "restated_for_filed_split_v1"
    assert _one(package, "Weighted Average Diluted Shares", "2025-12-31").value == 32639000 * 25
    assert _one(package, "Diluted EPS (before split)", "2025-12-31").value == Decimal("165.57")      # the filed figure stays
    assert _one(package, "Net Income", "2025-12-31").value == 5404000000                               # untouched
    # Figures already filed on the new basis are left as filed.
    assert _one(package, "Diluted EPS", "2026-03-31").origin == "reported"
    assert _one(package, "Diluted EPS", "2025-03-31").value == Decimal("0.4")
    # The price record is asked about the window between the last old filing and the first new one.
    assert [(str(a), str(b)) for a, b in asked] == [("2026-02-18", "2026-04-28")]
    ratio = next(f for f in package.facts if f.metric == "Share Split Ratio")
    assert ratio.value == 25 and len(ratio.input_fact_ids) == 2
    assert eps.input_fact_ids == (_one(package, "Diluted EPS (before split)", "2025-12-31").fact_id, ratio.fact_id)
    assert validate_calculation_lineage(package) == []
    assert any("25-for-1 share split" in warning for warning in package.warnings)


@pytest.mark.parametrize("price_ratio", [None, Decimal(20), Decimal(2)])
def test_nothing_is_restated_when_the_price_record_does_not_confirm_the_split(monkeypatch, tmp_path, price_ratio):
    package, _ = _evidence(monkeypatch, tmp_path, _gaap(), price_ratio)
    assert _one(package, "Diluted EPS", "2025-12-31").value == Decimal("165.57")
    assert not [f for f in package.facts if "before split" in f.metric or f.metric == "Share Split Ratio"]
    assert any("not restated" in warning for warning in package.warnings)


def test_a_company_with_no_refiled_share_count_is_untouched_and_the_price_record_is_not_asked(monkeypatch, tmp_path):
    gaap = _gaap()
    gaap["WeightedAverageNumberOfDilutedSharesOutstanding"]["units"]["shares"].pop(1)       # no period filed on two bases
    package, asked = _evidence(monkeypatch, tmp_path, gaap)
    assert asked == [] and _one(package, "Diluted EPS", "2025-12-31").origin == "reported"
    assert not any("split" in warning for warning in package.warnings)


def test_a_small_refiling_difference_is_not_a_split(monkeypatch, tmp_path):
    package, asked = _evidence(monkeypatch, tmp_path, _gaap(refiled_shares=33100000))
    assert asked == [] and _one(package, "Diluted EPS", "2025-12-31").value == Decimal("165.57")


def test_an_earnings_case_may_rest_on_a_restated_annual_figure(monkeypatch, tmp_path):
    from tradingagents.dataflows.financial_evidence import SPLIT_RESTATED_FORMULA, usable_annual_eps
    package, _ = _evidence(monkeypatch, tmp_path, _gaap())
    assert usable_annual_eps(_one(package, "Diluted EPS", "2025-12-31", "2025-01-01"))
    assert usable_annual_eps(_one(package, "Diluted EPS", "2026-03-31"))                     # a filed figure, as before
    other = _one(package, "Diluted EPS", "2025-12-31", "2025-01-01").model_copy(update={"formula_id": "something_else"})
    assert not usable_annual_eps(other) and SPLIT_RESTATED_FORMULA == "restated_for_filed_split_v1"


def test_the_price_comparison_accepts_a_split_the_restatement_covers(monkeypatch, tmp_path):
    """Booking's balance date (2026-03-31) is before its split (2026-04-06), so every case was refused a comparison
    with the price ("Observed split after original capital/share-basis date"). The figures filed on 2026-04-28 are
    on the new share count and the earlier ones are restated to it."""
    from datetime import date

    from tradingagents.agents.valuation_comparison import split_basis_restated
    package, _ = _evidence(monkeypatch, tmp_path, _gaap())
    split = [{"session_date": "2026-04-06", "ratio": "25"}]
    assert split_basis_restated(package, split, date(2026, 3, 31))
    assert not split_basis_restated(package, [{"session_date": "2026-04-06", "ratio": "20"}], date(2026, 3, 31))      # another ratio
    assert not split_basis_restated(package, [{"session_date": "2026-05-06", "ratio": "25"}], date(2026, 3, 31))      # after the refiling
    assert not split_basis_restated(package, [*split, {"session_date": "2026-04-20", "ratio": "2"}], date(2026, 3, 31))
    plain, _ = _evidence(monkeypatch, tmp_path, _gaap(), None)
    assert not split_basis_restated(plain, split, date(2026, 3, 31))                                                   # nothing restated
