"""How an earnings case's forecast sits against what the company has filed and what the vendor shows.

Arithmetic only. It never changes or rejects a case, and whatever cannot be stated from one filed value
is left out rather than estimated. The vendor range is unverified and is said to be.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

CALENDAR_SLACK = timedelta(days=7)  # 52/53-week fiscal years move a period end by up to a week


def _decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None


def _day(value):
    try:
        return value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _year_before(day):
    try:
        return day.replace(year=day.year - 1)
    except ValueError:  # 29 February
        return day.replace(year=day.year - 1, day=28)


def _one(facts, metric, start, end, slack=timedelta(0)):
    """The single filed value for ``metric`` over a period, or None when absent or filed with two values."""
    found = {(f.period_start, f.period_end, _decimal(f.value)) for f in facts
             if f.metric == metric and _day(f.period_start) is not None and _day(f.period_end) is not None
             and abs(_day(f.period_start) - start) <= slack and abs(_day(f.period_end) - end) <= slack}
    values = {value for _start, _end, value in found}
    return values.pop() if len(values) == 1 and None not in values else None


def _against(value, base):
    gap = (value / base - 1) * 100
    return "level with" if abs(gap) < Decimal("0.05") else f"{abs(gap):.1f}% {'above' if gap > 0 else 'below'}"


def since_last_year(facts, base) -> dict | None:
    """What is filed for the months after the fiscal year ``base`` covers; None when nothing single-valued is.

    ``trailing`` is the year plus those months less the same months a year earlier: the last four filed
    quarters. It is stated only when all three are filed with one value and it is positive.
    """
    year_start, year_end = _day(base.period_start), _day(base.period_end)
    year = _decimal(base.value)
    if None in (year_start, year_end, year):
        return None
    facts = list(facts or ())
    opening = year_end + timedelta(days=1)
    ends = sorted({_day(f.period_end) for f in facts if f.metric == base.metric and _day(f.period_start) is not None
                   and abs(_day(f.period_start) - opening) <= CALENDAR_SLACK and _day(f.period_end) is not None
                   and timedelta(days=60) <= _day(f.period_end) - opening <= timedelta(days=300)}, reverse=True)
    for end in ends:
        start = next(_day(f.period_start) for f in facts if f.metric == base.metric and _day(f.period_end) == end
                     and _day(f.period_start) is not None and abs(_day(f.period_start) - opening) <= CALENDAR_SLACK)
        filed = _one(facts, base.metric, start, end)
        if filed is None:
            continue
        before = _one(facts, base.metric, year_start, _year_before(end), CALENDAR_SLACK)
        trailing = year + filed - before if before is not None else None
        return {"start": str(start), "through": str(end), "filed": str(filed),
                "year_earlier": None if before is None else str(before),
                "trailing": None if trailing is None or trailing <= 0 else str(trailing)}
    return None


def earnings_anchor(request, facts, trade_date, vendor_estimates) -> dict | None:
    """Lines placing an earnings case's forecast against filed earnings; None when there is no filed base."""
    forecast = request.get("forecast") if isinstance(request, dict) and request.get("method") == "earnings_case" else None
    facts = list(facts or ())
    base = next((f for f in facts if f.fact_id == request.get("eps_fact_id")), None) if forecast else None
    value = _decimal(forecast.get("value")) if isinstance(forecast, dict) else None
    start, end = (_day(forecast.get(key)) for key in ("period_start", "period_end")) if isinstance(forecast, dict) else (None, None)
    filed = _decimal(base.value) if base is not None else None
    if None in (value, start, end, filed) or filed <= 0 or value <= 0:
        return None
    lines = [f"Against the filings: the forecast of {value:.2f} is {_against(value, filed)} the filed {filed:.2f} "
             f"for {base.period_start} to {base.period_end}."]
    result = {"growth_percent": str((value / filed - 1) * 100), "year_to_date": None, "since_year": None, "vendor": None}
    # The longest filed stretch that starts with the forecast period and ends inside it.
    partial = sorted({_day(f.period_end) for f in facts if f.metric == base.metric and _day(f.period_start) == start
                      and _day(f.period_end) is not None and _day(f.period_end) < end})
    if partial:
        so_far_end = partial[-1]
        so_far = _one(facts, base.metric, start, so_far_end)
        before = _one(facts, base.metric, _year_before(start), _year_before(so_far_end), CALENDAR_SLACK)
        year = _one(facts, base.metric, _year_before(start), _year_before(end), CALENDAR_SLACK)
        if None not in (so_far, before, year) and before > 0 and year - before > 0 and value - so_far > 0:
            rest, rest_before = value - so_far, year - before
            lines.append(f"Filed so far in the forecast period: {so_far:.2f} through {so_far_end}, {_against(so_far, before)} "
                         f"the {before:.2f} of the same months a year earlier. The forecast leaves {rest:.2f} for the rest "
                         f"of the period, {_against(rest, rest_before)} the {rest_before:.2f} of those months a year "
                         "earlier (per-share figures do not add exactly across quarters).")
            result["year_to_date"] = {"through": str(so_far_end), "filed": str(so_far), "year_earlier": str(before),
                                      "rest": str(rest), "rest_year_earlier": str(rest_before)}
    since = None if result["year_to_date"] else since_last_year(facts, base)
    if since:
        newer, before, trailing = (_decimal(since[key]) if since[key] else None for key in ("filed", "year_earlier", "trailing"))
        line = f"Filed since that year: {newer:.2f} for {since['start']} to {since['through']}"
        if before is not None and before > 0:
            line += f", {_against(newer, before)} the {before:.2f} of the same months a year earlier"
        if trailing is not None:
            line += (f". The last four filed quarters come to {trailing:.2f} (the year plus those months less the same "
                     f"months a year earlier; per-share figures do not add exactly), and the forecast is "
                     f"{_against(value, trailing)} that")
        lines.append(line + ".")
        result["since_year"] = {key: since[key] for key in ("through", "filed", "year_earlier", "trailing")}
    today = _day(trade_date)
    row = next((r for r in vendor_estimates or () if isinstance(r, dict) and r.get("metric") == "eps"
                and r.get("period_code") == "0y"), None)
    low, high, average = (_decimal(row.get(key)) for key in ("low", "high", "average")) if row else (None, None, None)
    if today is not None and start <= today <= end and None not in (low, high) and 0 < low <= high:
        position = "below_low" if value < low else "above_high" if value > high else "inside"
        words = {"below_low": "below the low", "above_high": "above the high", "inside": "inside the range"}[position]
        count = f" from {row['analyst_count']} analysts" if row.get("analyst_count") else ""
        lines.append(f"Unverified vendor estimates for the company's current fiscal year (the vendor does not state the "
                     f"period or basis): low {low:.2f}, " + (f"average {average:.2f}, " if average is not None else "")
                     + f"high {high:.2f}{count}; this forecast is {words}.")
        result["vendor"] = {"low": str(low), "high": str(high), "position": position}
    return {**result, "lines": lines}


def multiple_reference(request, history) -> str | None:
    """Where an earnings case's multiple sits against the company's own year-end price-to-earnings points."""
    multiple = _decimal(request.get("multiple")) if isinstance(request, dict) and request.get("method") == "earnings_case" else None
    if multiple is None or not isinstance(history, dict) or history.get("status") != "available":
        return None
    points = [_decimal(row.get("multiple")) for row in history.get("rows") or ()]
    if not points or None in points:
        return None
    where = ("below the lowest" if multiple < min(points) else "above the highest" if multiple > max(points)
             else "inside the span")
    today = _decimal((history.get("today") or {}).get("multiple"))
    listed = ", ".join(f"{point:.1f}×" for point in points)
    recent = history.get("today_trailing") or {}
    trailing = _decimal(recent.get("multiple")) if recent else None
    return (f"Against the company's own history: the case multiple of {multiple:.1f}× is {where} of its {len(points)} "
            f"fiscal year-end price-to-earnings points ({listed})"
            + (f"; the latest close is {today:.1f}× filed earnings" if today is not None else "")
            + (f" and {trailing:.1f}× the last four filed quarters (through {recent['through']})"
               if today is not None and trailing is not None else "")
            + ". Those points divide a close by the year just filed; the case multiplies a forecast year, so the "
            "comparison is indicative, and a few year ends are not a range to rely on.")
