"""What an earnings case's share count needs funded, set beside what the company filed.

An earnings case is forecast earnings times a multiple; it carries no cash plan, so the lease-schedule funding
check has nothing to read and every such case said "funding unassessed". This states, from the case's own
share count, the latest close and single filed values, what the assumed share reduction costs and how that
compares with the last filed year. It compares; it forecasts nothing and changes no case value.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

FLOWS = {"operating_cash": "Operating Cash Flow", "capital_spending": "Capital Expenditure",
         "buybacks": "Stock Repurchase Payments"}
INSTANTS = {"cash": "Cash and Equivalents", "debt_due": "Current Long-term Borrowings"}
NONE_ASSUMED = "no buyback assumed"
WITHIN_BUYBACKS = "within last year's filed buyback spending"
WITHIN_CASH = "above last year's filed buybacks, within last year's filed cash after capital spending"
ABOVE_CASH = "above last year's filed cash after capital spending"
UNKNOWN = "cannot be told from filed figures"


def _decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return number if number.is_finite() else None


def _day(value):
    try:
        return value if isinstance(value, date) else date.fromisoformat(str(value))
    except ValueError:
        return None


def filed_cash(facts, base) -> dict | None:
    """Single filed values for the fiscal year ``base`` covers; a figure filed twice with two values is left out."""
    if base is None or base.period_start is None or base.period_end is None:
        return None

    def one(metric, instant):
        found = {f.value for f in facts or () if f.metric == metric and f.value is not None
                 and str(f.period_end) == str(base.period_end)
                 and (instant or str(f.period_start) == str(base.period_start))}
        return str(next(iter(found))) if len(found) == 1 else None

    record = {key: one(metric, False) for key, metric in FLOWS.items()}
    record.update({key: one(metric, True) for key, metric in INSTANTS.items()})
    if not any(record.values()):
        return None
    return {**record, "period_start": str(base.period_start), "period_end": str(base.period_end)}


def funding_statement(case, close) -> dict | None:
    """One case's share change, its cost at the close per year, and where that sits against the filed year.

    None when the case has no checked build or no filed record. The cost is arithmetic on the case's own share
    count and the close; it is not a forecast of what buybacks will cost.
    """
    build, filed = case.get("earnings_build"), case.get("filed_cash")
    if not isinstance(build, dict) or build.get("status") != "checked" or not isinstance(filed, dict):
        return None
    shares, change, price = (_decimal(build.get("filed_shares")), _decimal(build.get("shares_change_percent")),
                             _decimal(close))
    start, end = _day(case.get("filed_eps_period_end")), _day(case.get("period_end"))
    if None in (shares, change, price, start, end) or end <= start or shares <= 0 or price <= 0:
        return None
    fewer = -shares * change / 100
    years = Decimal((end - start).days) / Decimal("365.25")
    record = {"shares_change_percent": str(change), "fewer_shares": str(fewer), "years": str(years),
              "cost": None, "cost_per_year": None}
    if fewer <= 0:
        return {**record, "status": NONE_ASSUMED}
    yearly = fewer * price / years
    record.update(cost=str(fewer * price), cost_per_year=str(yearly))
    buybacks = abs(_decimal(filed.get("buybacks"))) if _decimal(filed.get("buybacks")) is not None else None
    cash, spending = _decimal(filed.get("operating_cash")), _decimal(filed.get("capital_spending"))
    free = cash - abs(spending) if None not in (cash, spending) else None
    if buybacks is not None and yearly <= buybacks:
        status = WITHIN_BUYBACKS
    elif free is not None:
        status = WITHIN_CASH if yearly <= free and buybacks is not None else (ABOVE_CASH if yearly > free else UNKNOWN)
    else:
        status = UNKNOWN
    return {**record, "status": status}


def _amount(value) -> str:
    number = Decimal(str(value))
    return f"{number / Decimal(10) ** 9:,.1f} billion" if abs(number) >= Decimal(10) ** 9 else f"{number / Decimal(10) ** 6:,.1f} million"


def render_case_funding(summary) -> list[str]:
    """The funding block for the decision card; empty when no case carries a statement."""
    rows = [(case, case["funding_statement"]) for case in summary.get("cases") or ()
            if isinstance(case.get("funding_statement"), dict)]
    if not rows:
        return []
    filed, unit = rows[0][0]["filed_cash"], str(rows[0][0].get("unit") or "").split("/")[0]
    parts = []
    cash, spending = _decimal(filed.get("operating_cash")), _decimal(filed.get("capital_spending"))
    if None not in (cash, spending):
        parts.append(f"operating cash flow {_amount(cash)} less capital spending {_amount(abs(spending))} = "
                     f"{_amount(cash - abs(spending))}")
    elif cash is not None:
        parts.append(f"operating cash flow {_amount(cash)} (capital spending not filed as one figure)")
    if _decimal(filed.get("buybacks")) is not None:
        parts.append(f"buybacks {_amount(abs(_decimal(filed['buybacks'])))}")
    lines = ["What the assumed share counts need funded: arithmetic on each case's own share count and the "
             f"{summary.get('session_date')} close, not a forecast of buyback cost. The share change is net of new shares "
             "issued, so gross buybacks would be larger. Operating cash and spending in the case period are not modelled."
             + (f" Filed for the year to {filed['period_end']} ({unit}): " + "; ".join(parts) + "." if parts else
                f" No cash figure for the year to {filed['period_end']} is filed as one value.")]
    for case, statement in rows:
        change = Decimal(statement["shares_change_percent"])
        if statement["status"] == NONE_ASSUMED:
            lines.append(f"- {case['role']}: diluted shares {change:+.1f}% on the filed year; {NONE_ASSUMED}.")
            continue
        lines.append(f"- {case['role']}: {_amount(statement['fewer_shares'])} fewer "
                     f"diluted shares than the filed year ({change:+.1f}%) over {Decimal(statement['years']):.1f} years; at "
                     f"the close that is {_amount(statement['cost'])}, or {_amount(statement['cost_per_year'])} a year: "
                     f"{statement['status']}.")
    debt, held = _decimal(filed.get("debt_due")), _decimal(filed.get("cash"))
    if None not in (debt, held):
        lines.append(f"Filed debt due within a year of {filed['period_end']}: {_amount(debt)}, beside filed cash of {_amount(held)}.")
    return lines
