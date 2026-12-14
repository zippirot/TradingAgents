"""Each earnings case says what its share count needs funded, beside what the company filed.

Found 2026-12-13 (ledger): 9 of 12 scored reports were marked down because every case read "funding
unassessed" (576 of 576 cases in 200 runs) while the debate turned on buybacks or debt. The existing funding
check reads a lease payment schedule and has nothing to read on an earnings case. Apple, 2026-08-03: the base
case assumes 5.4% fewer diluted shares and nothing said what buying them costs.

Boundary: a comparison from the case's own share count, the latest close and single filed values for the last
fiscal year. Printed on the decision card only. It forecasts nothing, changes no case value, view or rating,
and says "cannot be told from filed figures" where the filed figures are missing. The user approved pricing
the assumed share change at the latest close, labelled as arithmetic on the case's assumption (2026-12-14).
"""
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from tradingagents.agents import case_funding as cf


def _fact(metric, value, start="2024-09-29", end="2025-09-27"):
    return SimpleNamespace(metric=metric, value=Decimal(value), period_start=date.fromisoformat(start) if start else None,
                           period_end=date.fromisoformat(end))


BASE = _fact("Diluted EPS", "7.46")
AAPL = [BASE, _fact("Operating Cash Flow", "111482000000"), _fact("Capital Expenditure", "12715000000"),
        _fact("Stock Repurchase Payments", "90711000000"), _fact("Cash and Equivalents", "35934000000", start=None),
        _fact("Current Long-term Borrowings", "12350000000", start=None)]
FILED = {"operating_cash": "111482000000", "capital_spending": "12715000000", "buybacks": "90711000000",
         "cash": "35934000000", "debt_due": "12350000000", "period_start": "2024-09-29", "period_end": "2025-09-27"}


def _case(change, filed=FILED, role="base", status="checked"):
    return {"role": role, "unit": "USD/shares", "period_end": "2027-09-25", "filed_eps_period_end": "2025-09-27",
            "filed_cash": filed, "earnings_build": {"status": status, "filed_shares": "15004697000",
                                                    "shares_change_percent": change}}


def test_the_filed_year_is_read_from_single_filed_values_only():
    assert cf.filed_cash(AAPL, BASE) == FILED
    twice = [*AAPL, _fact("Capital Expenditure", "12000000000")]
    assert cf.filed_cash(twice, BASE)["capital_spending"] is None
    assert cf.filed_cash([BASE], BASE) is None and cf.filed_cash(AAPL, None) is None


def test_the_cost_is_the_case_share_change_at_the_close_and_is_set_against_the_filed_year():
    # 5.4% of 15,004,697,000 shares = 810,253,638 fewer over 728 days (1.993 years); at 213.25 that is 172.8 billion, 86.7 a year.
    statement = cf.funding_statement(_case("-5.4"), "213.25")
    assert Decimal(statement["fewer_shares"]).quantize(Decimal(1)) == Decimal("810253638")
    assert Decimal(statement["cost"]).quantize(Decimal("1e9")) == Decimal("173e9")
    assert Decimal(statement["cost_per_year"]).quantize(Decimal("1e8")) == Decimal("867e8")
    assert statement["status"] == cf.WITHIN_BUYBACKS                       # 86.7 a year against 90.7 filed
    assert cf.funding_statement(_case("-6.0"), "213.25")["status"] == cf.WITHIN_CASH    # 96.2 against cash of 98.8
    assert cf.funding_statement(_case("-8.0"), "213.25")["status"] == cf.ABOVE_CASH     # 128.3 a year
    assert cf.funding_statement(_case("1.0"), "213.25")["status"] == cf.NONE_ASSUMED


def test_what_the_filings_do_not_give_is_said_and_not_filled_in():
    no_cash = {**FILED, "operating_cash": None, "buybacks": None}
    assert cf.funding_statement(_case("-5.4", no_cash), "213.25")["status"] == cf.UNKNOWN
    no_buybacks = {**FILED, "buybacks": None}
    assert cf.funding_statement(_case("-5.4", no_buybacks), "213.25")["status"] == cf.UNKNOWN      # under cash, pace unknown
    assert cf.funding_statement(_case("-8.0", no_buybacks), "213.25")["status"] == cf.ABOVE_CASH
    assert cf.funding_statement(_case("-5.4", None), "213.25") is None
    assert cf.funding_statement(_case("-5.4", status="untied"), "213.25") is None
    assert cf.funding_statement(_case("-5.4"), None) is None


def test_the_card_block_states_the_filed_year_each_case_and_the_debt_due():
    cases = [{**_case(change, role=role), "funding_statement": cf.funding_statement(_case(change), "213.25")}
             for role, change in (("base", "-5.4"), ("downside", "1.0"), ("upside", "-8.0"))]
    text = "\n".join(cf.render_case_funding({"cases": cases, "session_date": "2026-08-03"}))
    assert "not a forecast of buyback cost" in text and "gross buybacks would be larger" in text
    assert "operating cash flow 111.5 billion less capital spending 12.7 billion = 98.8 billion; buybacks 90.7 billion" in text
    assert "- base: 810.3 million fewer diluted shares than the filed year (-5.4%) over 2.0 years" in text
    assert "172.8 billion, or 86.7 billion a year: within last year's filed buyback spending." in text
    assert "- downside: diluted shares +1.0% on the filed year; no buyback assumed." in text
    assert "- upside:" in text and "above last year's filed cash after capital spending." in text
    assert "Filed debt due within a year of 2025-09-27: 12.4 billion, beside filed cash of 35.9 billion." in text
    assert cf.render_case_funding({"cases": [_case("-5.4")], "session_date": "2026-08-03"}) == []
