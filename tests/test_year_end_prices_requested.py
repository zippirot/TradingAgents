"""The price record asks for the close at each fiscal year end the filings cover, not only at revenue quarters.

Found reading 200 saved loop runs (2026-11-15): 45 of 50 companies held five years of filed annual diluted
EPS, and the own price-to-earnings record never had more than three points, because year-end closes were
only requested for dates that were also a filed revenue quarter (about three years).
"""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from tradingagents.agents.valuation_reference_flow import _quarters


def _fact(metric, start, end):
    return SimpleNamespace(metric=metric, period_start=date.fromisoformat(start), period_end=date.fromisoformat(end),
                           value=Decimal("1"))


def _package(facts, as_of="2026-08-03"):
    return SimpleNamespace(facts=facts, as_of=date.fromisoformat(as_of))


def test_fiscal_year_ends_with_filed_eps_are_requested_beside_the_revenue_quarters():
    facts = [_fact("Revenue", "2026-01-01", "2026-03-31"), _fact("Revenue", "2025-10-01", "2025-12-31"),
             *[_fact("Diluted EPS", f"{year}-01-01", f"{year}-12-31") for year in range(2020, 2026)],
             _fact("Diluted EPS", "2026-01-01", "2026-03-31")]
    asked = _quarters(_package(facts))
    # 2020 is more than five years back and is not asked for; a quarter's EPS adds no date.
    assert asked == ["2021-12-31", "2022-12-31", "2023-12-31", "2024-12-31", "2025-12-31", "2026-03-31"]


def test_the_request_never_exceeds_the_vendor_bound_and_keeps_the_year_ends():
    quarters = [("2020-10-01", "2020-12-31")]
    for year in range(2021, 2027):
        quarters += [(f"{year}-01-01", f"{year}-03-31"), (f"{year}-04-01", f"{year}-06-30"),
                     (f"{year}-07-01", f"{year}-09-30"), (f"{year}-10-01", f"{year}-12-31")]
    facts = [_fact("Revenue", start, end) for start, end in quarters if end <= "2026-06-30"]
    facts += [_fact("Diluted EPS", f"{year}-02-01", f"{year + 1}-01-31") for year in range(2021, 2026)]
    asked = _quarters(_package(facts))
    assert len(asked) == 24 and asked == sorted(asked)
    assert {"2022-01-31", "2023-01-31", "2024-01-31", "2025-01-31", "2026-01-31"} <= set(asked)
    assert "2026-06-30" in asked                                                # the newest quarters are kept
