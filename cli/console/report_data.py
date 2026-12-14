"""Project a finished run's saved state into ``console_data.json``.

Read-only: it uses only the state, the report folder and an optional price
frame. No network, no model calls. Every block is either
``{"status": "available", ...}`` or ``{"status": "unavailable", "reason": str}``.
Decimal strings in the state become floats here; the front end rounds them.
"""

from __future__ import annotations

import datetime
import json
import logging
import math
from pathlib import Path

from tradingagents.agents.rating import extract_rating, run_rating
from tradingagents.report_summary import _rating_sentence
from tradingagents.reporting import (
    historical_anchors,
    prepare_report_state,
    report_sections,
)

from . import PRODUCT_NAME
from .market import market_band, price_series, technicals

SCHEMA_VERSION = 1
_log = logging.getLogger(__name__)


def _why(exc: Exception) -> str:
    text = " ".join(str(exc).split())[:200]
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__

# Report file name -> stage id used by the stage tracker.
_FILE_STAGE = {
    "market.md": "mkt", "sentiment.md": "soc", "news.md": "nws", "fundamentals.md": "fnd",
    "bull.md": "bul", "bear.md": "ber", "manager.md": "mgr", "trader.md": "trd",
    "aggressive.md": "agg", "conservative.md": "con", "neutral.md": "neu",
    "decision.md": "pm",
}
_RISK_STAGES = ("agg", "con", "neu")

# (key, label, accepted fact metric names) for the quarterly table.
_QUARTER_METRICS = (
    ("revenue", "Revenue", ("Revenue",)),
    ("gross_profit", "Gross Profit", ("Gross Profit",)),
    ("operating_income", "Operating Income (Loss)", ("Operating Income (Loss)", "Operating Income")),
    ("net_income", "Net Income (Loss)", ("Net Income (Loss)", "Net Income")),
)


def _unavailable(reason: str) -> dict:
    return {"status": "unavailable", "reason": reason}


def _available(**fields) -> dict:
    return {"status": "available", **fields}


def _f(value):
    """A decimal string or number as a float; None when absent or not finite."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _fl(values):
    return [_f(v) for v in values] if isinstance(values, (list, tuple)) else None


def _map(value) -> dict:
    return value if isinstance(value, dict) else {}


def _guard(builder, *args):
    """Run a block builder; a missing or malformed source never stops the rest."""
    try:
        return builder(*args)
    except Exception as exc:  # a malformed saved block must not hide the others
        _log.exception("console data: %s failed", getattr(builder, "__name__", builder))
        return _unavailable(f"Could not read this block ({_why(exc)}).")


def _words(text) -> int:
    return len(str(text).split())


# --- header and verdict -----------------------------------------------------

def _header(state, market) -> dict:
    identity = _map(state.get("issuer_identity"))
    ticker = state.get("company_of_interest") or identity.get("ticker") or ""
    coverage = _map(_map(state.get("decision_context")).get("coverage"))
    audit = _map(state.get("advisory_audit"))
    return _available(
        product=PRODUCT_NAME,
        ticker=ticker,
        company=identity.get("name") or ticker,
        as_of=state.get("trade_date"),
        run_id=state.get("run_id"),
        market=(_available(**market_band(market)) if market is not None and len(market)
                else _unavailable("No cached price data for this run.")),
        evidence={"status": coverage.get("status") or _map(state.get("evidence_quality")).get("status"),
                  "counts": coverage.get("counts")},
        audit={"status": audit.get("status"), "counts_by_type": audit.get("counts_by_type"),
               "accepted_count": audit.get("accepted_count")},
    )


def _verdict(state) -> dict:
    rating = run_rating(state)
    context = _map(state.get("decision_context"))
    return _available(
        rating=rating,
        review=rating == "REVIEW",
        definition=_rating_sentence(rating, "English"),
        basis=context.get("basis"),
        basis_note=context.get("basis_note"),
        horizon=_map(context.get("horizon")).get("text"),
        trader_action=context.get("trader_provisional"),
        trader_reading=context.get("trader_reading"),
    )


# --- tear sheet -------------------------------------------------------------

def _price_history(state, market) -> dict:
    if market is None or not len(market):
        return _unavailable("No cached price data for this run.")
    as_of = state.get("trade_date")
    start = (datetime.date.fromisoformat(as_of) - datetime.timedelta(days=365)).isoformat()
    series = price_series(market, start)
    if not series:
        return _unavailable("No prices in the chart window.")
    return _available(start=start, series=series)


def _technicals(market) -> dict:
    if market is None or not len(market):
        return _unavailable("No cached price data for this run.")
    return _available(**technicals(market))


def _references(market, tech: dict) -> dict:
    """Calculated levels only: moving averages, Bollinger bands, 52-week range."""
    if market is None or not len(market) or tech.get("status") != "available":
        return _unavailable("No cached price data for this run.")
    band = market_band(market)
    last = price_series(market, band["session_date"])
    last = last[-1] if last else {}
    levels = [
        ("Close", band["close"]), ("20-day average", last.get("sma20")),
        ("50-day average", last.get("sma50")), ("200-day average", last.get("sma200")),
        ("Bollinger upper (20, 2)", tech.get("bb_upper")), ("Bollinger middle", tech.get("bb_mid")),
        ("Bollinger lower (20, 2)", tech.get("bb_lower")),
        ("52-week high", tech.get("high_52w")), ("52-week low", tech.get("low_52w")),
    ]
    return _available(levels=[{"label": k, "value": v} for k, v in levels if v is not None])


def _quarterly(state) -> dict:
    facts = _map(state.get("financial_evidence")).get("facts")
    if not isinstance(facts, list) or not facts:
        return _unavailable("No financial facts were retained for this run.")
    by_metric = {name: key for key, _label, names in _QUARTER_METRICS for name in names}
    periods: dict[str, dict] = {}
    for fact in facts:
        if not isinstance(fact, dict):
            continue
        key = by_metric.get(_map(fact).get("metric"))
        start, end = fact.get("period_start"), fact.get("period_end")
        if not key or not start or not end or fact.get("missing_reason"):
            continue
        days = (datetime.date.fromisoformat(end) - datetime.date.fromisoformat(start)).days
        number = _f(fact.get("value"))
        if not 80 <= days <= 100 or number is None:
            continue  # quarter durations only, not year-to-date or annual
        row = periods.setdefault(end, {"period_start": start, "period_end": end, "values": {}})
        row["values"].setdefault(key, number)
    rows = [periods[end] for end in sorted(periods)][-5:]
    if not rows:
        return _unavailable("No quarterly facts for revenue or income were retained.")
    return _available(unit="USD", metrics=[{"key": k, "label": label} for k, label, _ in _QUARTER_METRICS],
                      periods=rows)


def _capital(state) -> dict:
    block = _map(state.get("price_implied_valuation"))
    if block.get("status") != "available":
        return _unavailable(block.get("reason") or "Price-implied valuation is not available.")
    price = _map(block.get("price"))
    # Rows run narrowest to widest perimeter; show the widest (borrowings plus leases).
    row = next((r for r in reversed(_map(block).get("rows") or []) if _map(r).get("obligation_components")), {})
    obligations = [{"metric": c.get("metric"), "value_usd": _f(c.get("value_usd")), "date": c.get("date")}
                   for c in _map(row).get("obligation_components") or []]
    return _available(
        close=_f(price.get("close")), currency=price.get("currency"),
        session_date=price.get("session_date"),
        shares=_f(_map(block.get("shares")).get("value")),
        capital_basis_date=block.get("capital_basis_date"),
        equity_value_usd=_f(block.get("equity_value_usd")),
        cash_usd=_f(_map(_map(row).get("cash")).get("value_usd")),
        current_investments_usd=_f(_map(block.get("current_investments")).get("value_usd")),
        obligations=obligations,
        limitations=list(block.get("limitations") or []),
    )


def _ev_by_perimeter(state) -> dict:
    block = _map(state.get("price_implied_valuation"))
    rows = block.get("rows")
    if block.get("status") != "available" or not isinstance(rows, list) or not rows:
        return _unavailable(block.get("reason") or "No perimeter rows were calculated.")
    out = []
    for row in rows:
        ratios = _map(row.get("ratios"))
        out.append({
            "perimeter": row.get("perimeter"), "status": row.get("status"), "reason": row.get("reason"),
            "numerator_usd": _f(row.get("numerator_usd")),
            "net_obligations_usd": _f(row.get("net_obligations_usd")),
            "trailing_revenue": _f(ratios.get("trailing_revenue")),
            "less_current_investments": _f(ratios.get("less_current_investments")),
            "guidance_range": _fl(ratios.get("guidance_range")),
            "growth_floor_conditional_upper": _f(ratios.get("growth_floor_conditional_upper")),
        })
    return _available(basis="Value over revenue, by which obligations are included", rows=out)


def _guidance(state) -> dict:
    block = _map(state.get("price_implied_valuation"))
    low_high = block.get("management_revenue_guidance_range_usd")
    if block.get("status") != "available" or not low_high:
        return _unavailable("No management revenue guidance was retained.")
    refs = [{"label": name, "source_id": ref.get("source_id"), "locator": ref.get("locator"),
             "period": ref.get("period"), "quote": ref.get("quote")}
            for name, ref in _map(block.get("disclosure_references")).items() if isinstance(ref, dict)]
    return _available(
        revenue_range_usd=_fl(low_high), period=block.get("management_revenue_guidance_period"),
        guided_shares_range=_fl(block.get("guided_diluted_weighted_average_shares_range")),
        guided_share_period=block.get("guided_share_period"),
        growth_floor_percent=_f(block.get("growth_floor_percent")),
        growth_floor_period=block.get("growth_floor_period"),
        trailing_revenue_usd=_f(block.get("trailing_revenue_usd")),
        trailing_revenue_period=block.get("trailing_revenue_period"),
        references=refs,
    )


def _valuation_history(state) -> dict:
    own = _map(_map(state.get("valuation_reference")).get("own_history"))
    if own.get("status") != "available":
        return _unavailable(own.get("reason") or "No own-history valuation series was retained.")
    stats = _map(own.get("statistics"))
    position = _map(own.get("current_position"))
    earnings = _map(own.get("earnings_history"))
    return _available(
        basis=own.get("basis"), label=own.get("label"),
        statistics={k: _f(stats.get(k)) for k in ("low", "median", "high")} | {"count": stats.get("count")},
        current={"multiple": _f(position.get("multiple")), "relative_to_range": position.get("relative_to_range"),
                 "quarters_at_or_below": position.get("quarters_at_or_below"),
                 "quarters": position.get("quarters")},
        rows=[{"quarter_end": r.get("quarter_end"), "multiple": _f(r.get("multiple")),
               "status": r.get("status")} for r in own.get("rows") or [] if isinstance(r, dict)],
        excluded=list(own.get("excluded") or []),
        earnings=(_available(summary=earnings.get("summary"),
                             rows=[{k: r.get(k) for k in r if k in
                                    ("fiscal_year_end", "period_end", "close", "eps", "multiple")}
                                   for r in earnings.get("rows") or [] if isinstance(r, dict)])
                  if earnings.get("status") == "available" else
                  _unavailable(earnings.get("reason") or "No earnings history.")),
    )


def _scenarios(state) -> dict:
    shared = _map(state.get("shared_valuation_scenarios"))
    if shared.get("status") != "available":
        reasons = shared.get("reasons") or [shared.get("reason")]
        reason = " ".join(str(r) for r in reasons if r) or "Conditional scenarios are not available."
        return _unavailable(reason)
    decision = _map(_map(state.get("decision_context")).get("scenario_decision"))
    cases = decision.get("cases")
    if not isinstance(cases, list) or not cases:
        return _unavailable("No scenario cases were retained for this run.")
    rows = [{
        "name": c.get("name"), "role": c.get("role"), "value": _f(c.get("price")),
        "value_today": _f(c.get("value_today")), "unit": c.get("unit"),
        "weight": _f(c.get("weight")), "multiple": _f(c.get("multiple")),
        "multiple_basis": c.get("multiple_basis"), "forecast_revenue": _f(c.get("forecast_revenue")),
        "period_end": c.get("period_end"), "funding": c.get("funding"),
        "disposition": c.get("disposition"),
    } for c in cases if isinstance(c, dict)]
    return _available(
        rows=rows, close=_f(decision.get("close")), session_date=decision.get("session_date"),
        weighted_value=_f(decision.get("weighted_value")),
        range={"low": _f(_map(decision.get("range")).get("low")),
               "high": _f(_map(decision.get("range")).get("high"))},
        weighted_vs_close_percent=_f(decision.get("weighted_vs_close_percent")),
        direction=decision.get("direction"), unit=decision.get("unit"),
        qualification="Conditional arithmetic from stated assumptions; not a forecast.",
    )


def _conditions(state) -> dict:
    context = _map(state.get("decision_context"))
    rows = context.get("conditions")
    if not isinstance(rows, list) or not rows:
        return _unavailable("No conditions were retained for this run.")
    keys = ("metric", "kind", "comparator", "threshold", "unit", "status", "status_label",
            "thesis_role", "reason")
    return _available(rows=[{k: r.get(k) for k in keys} for r in rows if isinstance(r, dict)],
                      warnings=list(context.get("condition_warnings") or []))


def _sources(state) -> dict:
    refs, seen = [], set()
    block = _map(state.get("price_implied_valuation"))
    for name, ref in _map(block.get("disclosure_references")).items():
        if isinstance(ref, dict) and (ref.get("source_id"), ref.get("locator")) not in seen:
            seen.add((ref.get("source_id"), ref.get("locator")))
            refs.append({"kind": "disclosure", "label": name, "source_id": ref.get("source_id"),
                         "locator": ref.get("locator"), "period": ref.get("period")})
    price = _map(block.get("price"))
    if price.get("url"):
        refs.append({"kind": "price", "label": "Completed close", "source_id": price.get("source_id"),
                     "url": price.get("url"), "period": price.get("session_date")})
    for doc in _map(state.get("filing_evidence")).get("documents") or []:
        filing = _map(_map(doc).get("filing"))
        refs.append({"kind": "filing", "label": filing.get("form"), "source_id": doc.get("source_id"),
                     "url": doc.get("url"), "period": filing.get("report_date")})
    if not refs:
        return _unavailable("No source references were retained for this run.")
    return _available(references=refs)


def _tear_sheet(state, market) -> dict:
    tech = _guard(_technicals, market)
    return _available(
        price_history=_guard(_price_history, state, market),
        quarterly=_guard(_quarterly, state),
        references=_guard(_references, market, tech),
        capital=_guard(_capital, state),
        ev_by_perimeter=_guard(_ev_by_perimeter, state),
        guidance=_guard(_guidance, state),
        valuation_history=_guard(_valuation_history, state),
        technicals=tech,
        scenarios=_guard(_scenarios, state),
        conditions=_guard(_conditions, state),
        sources=_guard(_sources, state),
    )


# --- research note ----------------------------------------------------------

def _report_view(state):
    """Sections and anchors exactly as the saved report page renders them."""
    parts = report_sections(prepare_report_state(state))
    return parts, historical_anchors(parts)


def _summary(report_dir: Path) -> dict:
    path = Path(report_dir) / "executive_summary.json"
    if not path.is_file():
        return _unavailable("No executive summary was saved with this report.")
    record = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        return _unavailable("The saved executive summary is not readable.")
    return _available(
        summary_status=record.get("status"), reason=record.get("error_category"),
        process=record.get("process"), sentences=list(record.get("sentences") or []),
        body_items=[{"text": i.get("text"), "sections": list(i.get("sections") or [])}
                    for i in record.get("body_items") or [] if isinstance(i, dict)],
        generation_model=record.get("generation_model"),
        validated=False,
    )


def _contents(parts, anchors) -> dict:
    entries = [{"title": heading, "anchor": anchors[folder],
                "words": sum(_words(text) for _a, _f_, text in written)}
               for heading, folder, written in parts]
    return _available(entries=entries) if entries else _unavailable("The report has no sections.")


def _structured_results(state) -> list[dict]:
    metrics = _map(state.get("run_metrics"))
    context = _map(state.get("decision_context"))

    def rounds(key):
        count = metrics.get(key)
        return f"{count} round{'' if count == 1 else 's'} completed" if isinstance(count, int) else None

    rows = [{"stage": "Research debate", "result": rounds("research_rounds_completed")}]
    plan = extract_rating(state.get("investment_plan") or "")
    rows.append({"stage": "Research manager", "result": plan})
    rows.append({"stage": "Trader", "result": (f"{context['trader_provisional']} (provisional)"
                                                 if context.get("trader_provisional") else None)})
    rows.append({"stage": "Risk debate", "result": rounds("risk_rounds_completed")})
    rows.append({"stage": "Portfolio manager", "result": run_rating(state)})
    return [r for r in rows if r["result"]]


def _committee(state, summary: dict, parts, anchors) -> dict:
    if summary.get("status") == "available" and summary.get("summary_status") == "completed" \
            and summary.get("body_items"):
        titles = {folder: (heading, anchors[folder]) for heading, folder, _w in parts}
        items = [{"text": item["text"],
                  "sections": [{"title": titles[s][0], "anchor": titles[s][1]}
                               for s in item["sections"] if s in titles]}
                 for item in summary["body_items"]]
        return _available(source="summary", items=items)
    rows = _structured_results(state)
    if not rows:
        return _unavailable("No committee results were retained for this run.")
    return _available(source="structured", items=rows)


def _research_note(state, report_dir, view) -> dict:
    summary = _guard(_summary, report_dir)
    parts, anchors = view if isinstance(view, tuple) else ([], {})
    return _available(
        summary=summary,
        contents=_guard(_contents, parts, anchors) if parts else _unavailable(
            view if isinstance(view, str) else "The report sections could not be read."),
        committee=_guard(_committee, state, summary, parts, anchors),
    )


def _anchors(parts, anchors) -> dict:
    """Stage id -> the report anchor that shows its output."""
    out: dict[str, str] = {}
    for _heading, folder, written in parts:
        section = anchors[folder]
        for index, (_agent, filename, _text) in enumerate(written, 1):
            stage = _FILE_STAGE.get(filename)
            if stage:
                out[stage] = f"{section}-{index}"
            elif filename == "debate.md":
                out.update(dict.fromkeys(_RISK_STAGES, f"{section}-{index}"))
            elif folder == "6_evidence":
                out.update({"src": section, "evd": section, "aud": section})
        if folder == "5_portfolio":
            out["doc"] = out.get("pm", section)
    return out


# --- audit record -----------------------------------------------------------

def _publication(state) -> dict:
    record = _map(state.get("publication_record"))
    if not record:
        return _unavailable("This run was not published.")
    return _available(decision_id=record.get("decision_id"), published_at=record.get("published_at"),
                      record_sha256=record.get("record_sha256"),
                      evaluation_mode=state.get("evaluation_mode"), run_id=state.get("run_id"))


def _configuration(state) -> dict:
    settings = _map(state.get("run_settings"))
    if not settings:
        return _unavailable("No run settings were retained.")
    keys = ("version", "source_hash", "llm_provider", "deep_think_provider", "deep_think_llm",
            "quick_think_provider", "quick_think_llm", "analysts", "max_debate_rounds",
            "max_risk_discuss_rounds", "decision_horizon_months", "output_language",
            "ground_truth_audit", "data_vendors")
    return _available(**{k: settings.get(k) for k in keys})


def _metrics(state) -> dict:
    metrics = _map(state.get("run_metrics"))
    if not metrics:
        return _unavailable("No run metrics were retained.")
    keys = ("model_calls", "model_call_scope", "input_tokens", "output_tokens", "token_usage_scope",
            "research_rounds_completed", "risk_rounds_completed", "research_turns", "risk_turns",
            "token_usage_limits")
    return _available(**{k: metrics.get(k) for k in keys})


def _checks(state) -> dict:
    quality = _map(state.get("evidence_quality"))
    checks = quality.get("checks")
    if not isinstance(checks, list):
        return _unavailable("No evidence checks were retained.")
    calcs = state.get("financial_calculations")
    counts: dict[str, int] = {}
    for check in checks:
        status = _map(check).get("status")
        counts[status] = counts.get(status, 0) + 1
    return _available(
        quality_status=quality.get("status"), scope=quality.get("scope"), counts=counts,
        checks=[{"code": c.get("code"), "status": c.get("status"), "message": c.get("message")}
                for c in checks if isinstance(c, dict)],
        warnings=list(quality.get("warnings") or []),
        calculations=[{"method": c.get("method"), "status": c.get("status"), "unit": c.get("unit"),
                       "result": _f(c.get("result")), "expected": _f(c.get("expected")),
                       "reason_code": c.get("reason_code"), "message": c.get("message")}
                      for c in calcs or [] if isinstance(c, dict)],
    )


def _findings(state) -> dict:
    audit = _map(state.get("advisory_audit"))
    if not audit:
        return _unavailable("No advisory audit was retained.")
    keys = ("finding_id", "role", "issue_type", "quoted_claim", "evidence_label", "explanation")
    return _available(
        audit_status=audit.get("status"), counts_by_type=audit.get("counts_by_type"),
        submitted_count=audit.get("submitted_count"), accepted_count=audit.get("accepted_count"),
        rejected_count=audit.get("rejected_count"), auditor_model=audit.get("auditor_actual_model_id"),
        error=audit.get("error"),
        findings=[{k: f.get(k) for k in keys} for f in audit.get("findings") or [] if isinstance(f, dict)],
    )


def _questions(state) -> dict:
    block = _map(state.get("document_followups"))
    results = block.get("results")
    if not isinstance(results, list):
        return _unavailable("No document follow-up questions were retained.")
    return _available(status=block.get("status"), rows=[{
        "role": r.get("role"), "question_id": r.get("question_id"), "query": r.get("query"),
        "status": r.get("status"), "duplicate_of": r.get("duplicate_of"),
        "passages": [{"source_id": p.get("source_id"), "locator": p.get("locator"),
                      "filing_form": p.get("filing_form"), "filing_date": p.get("filing_date")}
                     for p in r.get("passages") or [] if isinstance(p, dict)],
        "gaps": list(r.get("gaps") or []), "reason": r.get("reason"),
    } for r in results if isinstance(r, dict)])


def _filings(state) -> dict:
    block = _map(state.get("filing_evidence"))
    docs = block.get("documents")
    if not isinstance(docs, list) or not docs:
        return _unavailable("No filings were retained for this run.")
    return _available(rows=[{
        **{k: _map(d.get("filing")).get(k) for k in ("form", "filed_date", "report_date", "accession")},
        "source_id": d.get("source_id"), "url": d.get("url"), "gaps": list(d.get("gaps") or []),
    } for d in docs if isinstance(d, dict)], gaps=list(block.get("gaps") or []))


def _history(state) -> dict:
    text = state.get("outcome_summary")
    if not isinstance(text, str) or not text.strip():
        return _unavailable("No outcome history was retained.")
    return _available(outcome_summary=text)


def _audit_record(state) -> dict:
    return _available(
        publication=_guard(_publication, state), configuration=_guard(_configuration, state),
        metrics=_guard(_metrics, state), checks=_guard(_checks, state),
        findings=_guard(_findings, state), questions=_guard(_questions, state),
        filings=_guard(_filings, state), history=_guard(_history, state),
    )


# --- entry points -----------------------------------------------------------

def build_console_data(final_state: dict, report_dir: Path, market) -> dict:
    """The console's report data for one finished run."""
    state = final_state if isinstance(final_state, dict) else {}
    try:
        view = _report_view(state)
        reason = None
    except Exception as exc:
        _log.exception("console data: report sections failed")
        view, reason = None, f"The report sections could not be read ({_why(exc)})."
    parts, anchors = view or ([], {})
    return {
        "schema_version": SCHEMA_VERSION,
        "header": _guard(_header, state, market),
        "verdict": _guard(_verdict, state),
        "tear_sheet": _tear_sheet(state, market),
        "research_note": _research_note(state, report_dir, view if view else reason),
        "audit_record": _audit_record(state),
        "anchors": _guard(_anchors, parts, anchors) if parts else {},
    }


def write_console_data(report_dir: Path, data: dict) -> Path:
    """Write ``console_data.json`` into the report folder."""
    path = Path(report_dir) / "console_data.json"
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    temp.replace(path)
    return path
