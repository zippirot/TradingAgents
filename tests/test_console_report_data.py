import json
import re
from pathlib import Path

import pandas as pd

from cli.console.report_data import build_console_data, write_console_data
from tradingagents.agents.rating import RATINGS_5_TIER
from tradingagents.reporting import prepare_report_state, report_sections, write_report_tree

FIXTURE = Path(__file__).parent / "fixtures" / "console_final_state.json"


def load_state(followups=False):
    state = json.loads(FIXTURE.read_text())
    if not followups:
        # Rendering a follow-up re-checks it against the full document corpus,
        # which the trimmed fixture does not carry.
        state.pop("document_followups")
    return state


def market_frame(days=300):
    dates = pd.bdate_range(end="2026-11-12", periods=days)
    close = [50 + i * 0.1 for i in range(days)]
    return pd.DataFrame({"Date": dates, "Open": close, "High": [c + 1 for c in close],
                         "Low": [c - 1 for c in close], "Close": close, "Volume": [1000] * days})


def test_verdict_uses_canonical_rating_and_definition(tmp_path):
    data = build_console_data(load_state(), tmp_path, None)
    verdict = data["verdict"]
    assert data["schema_version"] == 1
    assert verdict["rating"] == "Underweight" and verdict["rating"] in RATINGS_5_TIER
    assert verdict["definition"] == "Underweight favors reducing exposure toward a lower-than-normal allocation."
    assert verdict["review"] is False
    assert verdict["trader_action"] == "Sell"


def test_review_run_marks_verdict_review_and_keeps_audit(tmp_path):
    state = load_state()
    state["final_rating"] = None
    state["final_trade_decision"] = "No decision could be read."
    data = build_console_data(state, tmp_path, None)
    assert data["verdict"]["rating"] == "REVIEW" and data["verdict"]["review"] is True
    assert "no actionable rating" in data["verdict"]["definition"]
    findings = data["audit_record"]["findings"]
    assert findings["status"] == "available" and findings["findings"]
    assert data["audit_record"]["checks"]["status"] == "available"


def test_scenarios_unavailable_reason_is_kept(tmp_path):
    state = load_state()
    state["shared_valuation_scenarios"] = {"status": "unavailable", "reasons": ["Inputs are missing."]}
    scenarios = build_console_data(state, tmp_path, None)["tear_sheet"]["scenarios"]
    assert scenarios == {"status": "unavailable", "reason": "Inputs are missing."}
    assert build_console_data(load_state(), tmp_path, None)["tear_sheet"]["scenarios"]["status"] == "available"


def test_contents_word_counts_match_report_sections(tmp_path):
    state = load_state()
    expected = report_sections(prepare_report_state(state))
    entries = build_console_data(state, tmp_path, None)["research_note"]["contents"]["entries"]
    assert [e["title"] for e in entries] == [heading for heading, _f, _w in expected]
    assert [e["words"] for e in entries] == [
        sum(len(text.split()) for _a, _n, text in written) for _h, _f, written in expected]
    assert all(set(e) == {"title", "anchor", "words"} for e in entries)


def test_committee_uses_summary_body_items_when_completed_else_structured_results(tmp_path):
    state = load_state()
    summary = {"status": "completed", "process": "p", "sentences": ["a"] * 5, "generation_model": "m",
               "body_items": [{"text": "The decision.", "sections": ["5_portfolio", "2_research"]}]}
    (tmp_path / "executive_summary.json").write_text(json.dumps(summary))
    committee = build_console_data(state, tmp_path, None)["research_note"]["committee"]
    assert committee["source"] == "summary"
    assert committee["items"][0]["text"] == "The decision."
    assert [s["anchor"] for s in committee["items"][0]["sections"]] == ["s5", "s2"]

    summary["status"] = "unavailable"
    (tmp_path / "executive_summary.json").write_text(json.dumps(summary))
    committee = build_console_data(state, tmp_path, None)["research_note"]["committee"]
    assert committee["source"] == "structured"
    results = {row["stage"]: row["result"] for row in committee["items"]}
    assert results["Portfolio manager"] == "Underweight"
    assert results["Trader"] == "Sell (provisional)"
    assert results["Research debate"] == "1 round completed"


def test_anchors_match_complete_report_html_ids(tmp_path):
    state = load_state()
    write_report_tree(state, "DOCN", tmp_path, state["run_settings"])
    html = (tmp_path / "complete_report.html").read_text()
    data = build_console_data(state, tmp_path, None)
    assert data["research_note"]["summary"]["status"] == "available"
    assert {"mkt", "pm", "mgr", "trd", "agg", "aud"} <= set(data["anchors"])
    for anchor in data["anchors"].values():
        assert f'id="{anchor}"' in html
    for entry in data["research_note"]["contents"]["entries"]:
        assert f'id="{entry["anchor"]}"' in html


def test_no_market_data_leaves_price_blocks_unavailable(tmp_path):
    tear = build_console_data(load_state(), tmp_path, None)["tear_sheet"]
    for key in ("price_history", "technicals", "references"):
        assert tear[key]["status"] == "unavailable" and tear[key]["reason"]
    assert tear["quarterly"]["status"] == "available"
    with_market = build_console_data(load_state(), tmp_path, market_frame())
    assert with_market["tear_sheet"]["price_history"]["series"]
    assert with_market["tear_sheet"]["technicals"]["rsi14"] is not None
    assert with_market["header"]["market"]["close"] is not None


def test_tear_sheet_figures_come_from_the_saved_state(tmp_path):
    tear = build_console_data(load_state(), tmp_path, None)["tear_sheet"]
    quarterly = tear["quarterly"]
    assert len(quarterly["periods"]) == 5
    assert quarterly["periods"][-1]["period_end"] == "2026-09-30"
    assert set(quarterly["periods"][-1]["values"]) == {"revenue", "gross_profit", "operating_income",
                                                        "net_income"}
    assert tear["capital"]["shares"] == 117920731.0
    # the widest obligation perimeter: borrowings plus finance and operating leases
    assert [o["metric"] for o in tear["capital"]["obligations"]] == [
        "Total Borrowings", "Finance Lease and Equipment Obligations", "Operating Lease Liabilities"]
    assert {r["perimeter"] for r in tear["ev_by_perimeter"]["rows"]} >= {"borrowings_only"}
    assert tear["guidance"]["revenue_range_usd"] == [1208000000.0, 1211000000.0]
    assert tear["valuation_history"]["statistics"]["count"] == 8
    assert tear["conditions"]["rows"] and tear["sources"]["references"]


def test_audit_record_and_missing_blocks_do_not_crash(tmp_path):
    state = load_state(followups=True)
    audit = build_console_data(state, tmp_path, None)["audit_record"]
    assert audit["publication"]["decision_id"] and audit["questions"]["rows"]
    assert audit["filings"]["rows"][0]["form"] and audit["configuration"]["quick_think_llm"]
    assert audit["metrics"]["model_calls"] == 19 and audit["history"]["status"] == "available"
    empty = build_console_data({}, tmp_path, None)
    assert empty["audit_record"]["checks"]["status"] == "unavailable"
    assert empty["tear_sheet"]["quarterly"]["status"] == "unavailable"


def test_write_console_data_round_trips(tmp_path):
    data = build_console_data(load_state(), tmp_path, market_frame())
    path = write_console_data(tmp_path, data)
    assert path == tmp_path / "console_data.json"
    assert json.loads(path.read_text()) == json.loads(json.dumps(data))
    assert not re.search(r"NaN|Infinity", path.read_text())


def _unavailable_paths(block, path=""):
    found = []
    if isinstance(block, dict):
        if block.get("status") == "unavailable":
            found.append(path)
        else:
            for key, value in block.items():
                found += _unavailable_paths(value, f"{path}/{key}")
    return found


def test_only_expected_blocks_are_unavailable_without_market(tmp_path):
    data = build_console_data(load_state(), tmp_path, None)
    assert sorted(_unavailable_paths(data)) == [
        "/audit_record/questions", "/header/market", "/research_note/summary", "/tear_sheet/price_history",
        "/tear_sheet/references", "/tear_sheet/technicals"]


def test_followups_without_document_corpus_make_contents_unavailable_with_reason(tmp_path):
    data = build_console_data(load_state(followups=True), tmp_path, None)
    contents = data["research_note"]["contents"]
    assert contents["status"] == "unavailable"
    assert "Document follow-up scope, questions or corpus mismatch" in contents["reason"]
    assert data["anchors"] == {}
    for block in (data["header"], data["verdict"], data["audit_record"]):
        assert block["status"] == "available"
