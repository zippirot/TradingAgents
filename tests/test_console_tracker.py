import threading

from langchain_core.messages import AIMessage, ToolMessage

from cli.console.events import EventLog
from cli.console.tracker import STAGES, StageTracker


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t

    def tick(self, seconds):
        self.t += seconds


def make(selected=("market", "news"), **kw):
    clock = Clock()
    log = EventLog(clock=clock)
    return clock, log, StageTracker(log, list(selected), **kw)


def of_kind(log, kind):
    return [e["data"] for e in log.since(0) if e["kind"] == kind]


def stages_of(log, stage):
    return [(d["status"], d["seconds"]) for d in of_kind(log, "stage") if d["stage"] == stage]


def test_stage_table_ids_and_groups():
    assert [s.id for s in STAGES] == ["src", "mkt", "soc", "nws", "fnd", "evd", "bul", "ber", "doc", "mgr", "trd", "agg", "con", "neu", "aud", "pm", "rep"]
    groups = {s.id: s.group for s in STAGES}
    assert groups["src"] is None and groups["evd"] is None
    assert groups["bul"] == groups["doc"] == groups["mgr"] == "research"


def test_task_start_finish_produce_running_then_done_with_seconds():
    clock, log, tr = make()
    tr.on_task("Trader", "start", None)
    clock.tick(4.5)
    tr.on_task("Trader", "finish", None)
    assert stages_of(log, "trd") == [("running", 0.0), ("done", 4.5)]
    assert of_kind(log, "segment") == [{"stage": "trd", "start": 0.0, "end": 4.5}]
    tr.on_task("Memory Log", "start", None)  # not a stage: ignored
    tr.on_task("Run Metrics", "finish", None)


def test_parallel_analysts_overlap_and_each_get_their_own_time():
    clock, log, tr = make()
    tr.on_task("Market Analyst", "start", None)
    clock.tick(1)
    tr.on_task("News Analyst", "start", None)
    clock.tick(2)
    tr.on_task("Market Analyst", "finish", None)
    clock.tick(3)
    tr.on_task("News Analyst", "finish", None)
    assert stages_of(log, "mkt")[-1] == ("done", 3.0)
    assert stages_of(log, "nws")[-1] == ("done", 5.0)
    assert "fnd" not in tr.stage_ids


def test_debate_alternation_marks_waiting_side_between():
    clock, log, tr = make()
    tr.on_task("Bull Researcher", "start", None)
    clock.tick(2)
    tr.on_task("Bull Researcher", "finish", None)
    tr.on_task("Bear Researcher", "start", None)
    assert stages_of(log, "bul")[-1][0] == "between"
    clock.tick(1)
    tr.on_task("Bear Researcher", "finish", None)
    tr.on_task("Bull Researcher", "start", None)
    clock.tick(2)
    tr.on_task("Bull Researcher", "finish", None)
    assert stages_of(log, "bul")[-1] == ("between", 4.0)  # sum of both segments
    tr.on_task("Research Manager", "start", None)
    assert stages_of(log, "bul")[-1][0] == "done"
    assert stages_of(log, "ber")[-1][0] == "done"


def test_round_events_follow_debate_counts():
    _, log, tr = make(research_rounds=3)
    for count in range(1, 7):
        tr.on_stream([], {"investment_debate_state": {"count": count}})
    tr.on_stream([], {"investment_debate_state": {"count": 6}})  # unchanged: no event
    rounds = of_kind(log, "round")
    assert [r["round"] for r in rounds] == [1, 1, 2, 2, 3, 3]
    assert all(r == {"debate": "research", "round": r["round"], "of": 3} for r in rounds)
    _, log2, tr2 = make(risk_rounds=2)
    for count in (1, 3, 4, 6):
        tr2.on_stream([], {"risk_debate_state": {"count": count}})
    assert [(r["round"], r["of"]) for r in of_kind(log2, "round")] == [(1, 2), (1, 2), (2, 2), (2, 2)]


def test_tool_error_message_counts_as_feed_failure():
    _, log, tr = make()
    call = AIMessage(content="", id="a1", tool_calls=[{"name": "get_news", "args": {"q": "x"}, "id": "c1"}])
    bad = ToolMessage(content="boom", tool_call_id="c1", name="get_news", status="error", id="t1")
    tr.on_stream([call, bad, bad], None)
    assert of_kind(log, "tool") == [{"name": "get_news", "args": {"q": "x"}, "feed": "Independent news"}]
    assert of_kind(log, "tool_error") == [{"name": "get_news", "feed": "Independent news"}]
    assert of_kind(log, "message")[0] == {"type": "Data", "text": "boom"}


def test_unknown_tool_goes_to_other_feed():
    _, log, tr = make()
    tr.on_stream([AIMessage(content="", tool_calls=[{"name": "mystery", "args": {}, "id": "c"}])], None)
    assert of_kind(log, "tool")[0]["feed"] == "Other"


def test_resumed_run_marks_prior_stages_resumed():
    _, log, tr = make(resumed=True)
    tr.on_stream([], {"market_report": "m", "news_report": "n",
                      "investment_debate_state": {"bull_history": "", "count": 0}})
    assert stages_of(log, "mkt") == [("resumed", None)]
    assert stages_of(log, "nws") == [("resumed", None)]
    assert stages_of(log, "src") == [("resumed", None)]
    assert stages_of(log, "bul") == []
    tr.on_stream([], {"market_report": "m"})  # only the first state is consulted
    assert len(stages_of(log, "mkt")) == 1


def test_resume_right_after_a_stage_without_a_report_marks_it_resumed():
    _, log, tr = make(resumed=True)
    tr.on_stream([], {"evidence_acquisition": {"status": "complete"},
                      "evidence_quality": {"status": "sufficient"}})
    assert stages_of(log, "src") == [("resumed", None)]
    assert stages_of(log, "evd") == [("resumed", None)]
    assert stages_of(log, "mkt") == []


def test_not_resumed_run_does_not_mark_resumed():
    _, log, tr = make()
    tr.on_stream([], {"market_report": "m"})
    assert stages_of(log, "mkt") == []
    assert of_kind(log, "report") == [{"section": "market_report", "stage": "mkt", "text": "m"}]


def test_stats_events_carry_handler_totals():
    from cli.stats_handler import StatsCallbackHandler
    handler = StatsCallbackHandler()
    handler.llm_calls, handler.tool_calls, handler.tokens_in, handler.tokens_out = 3, 2, 100, 50
    _, log, tr = make()
    tr.on_stats(handler.get_stats())
    tr.on_stats(handler.get_stats())  # unchanged: no repeat
    assert of_kind(log, "stats") == [{"llm_calls": 3, "tool_calls": 2, "tokens_in": 100, "tokens_out": 50}]


def test_finish_and_fail():
    clock, log, tr = make()
    tr.on_task("Portfolio Manager", "start", None)
    clock.tick(2)
    tr.on_task("Portfolio Manager", "finish", None)
    clock.tick(1)
    tr.finish("d-1")
    assert stages_of(log, "rep")[-1] == ("done", 1.0)
    assert of_kind(log, "run")[-1] == {"status": "complete", "decision_id": "d-1"}
    clock, log, tr = make()
    tr.on_task("Trader", "start", None)
    tr.fail("ValueError")
    assert stages_of(log, "trd")[-1][0] == "failed"
    assert of_kind(log, "run")[-1] == {"status": "failed", "error": "ValueError"}


def test_eventlog_jsonl_round_trip(tmp_path):
    log = EventLog()
    log.append("message", {"type": "Agent", "text": "héllo"})
    log.append("run", {"status": "complete"})
    path = tmp_path / "console_events.jsonl"
    log.write_jsonl(path)
    again = EventLog.read_jsonl(path)
    assert again.since(0) == log.since(0)
    assert again.closed and again.append("x", {}) is None   # a saved run is read-only


def test_since_and_wait_return_only_newer_events():
    log = EventLog()
    a = log.append("a", {})
    log.append("b", {})
    assert [e["kind"] for e in log.since(a)] == ["b"]
    assert log.wait(2, 0.05) == []
    got = []
    t = threading.Thread(target=lambda: got.extend(log.wait(2, 5)))
    t.start()
    log.append("c", {})
    t.join(5)
    assert [e["kind"] for e in got] == ["c"]
    log.close()
    assert log.wait(3, 5) == []


def test_run_info_is_added_to_the_first_run_event():
    _clock, log, _tr = make(run_info={"ticker": "DOCN", "status": "ignored", "stages": ["x"]})
    first = log.since(0)[0]
    assert first["kind"] == "run"
    assert first["data"]["ticker"] == "DOCN"
    assert first["data"]["status"] == "running" and first["data"]["stages"][0] == "src"


def test_band_events_for_evidence_audit_and_rating_are_sent_once_each():
    _clock, log, tr = make()
    checks = [{"status": "pass"}, {"status": "pass"}, {"status": "unavailable"}]
    tr.on_stream([], {"evidence_quality": {"status": "limited", "checks": checks}})
    tr.on_stream([], {"evidence_quality": {"status": "limited", "checks": checks},
                      "advisory_audit": {"status": "completed with findings",
                                         "counts_by_type": {"contradiction": 1, "unsupported_claim": 2}}})
    tr.on_stream([], {"evidence_quality": {"status": "limited", "checks": checks},
                      "advisory_audit": {"status": "completed with findings", "counts_by_type": {}},
                      "decision_context": {"rating": "Underweight",
                                           "coverage": {"status": "sufficient", "counts": {"pass": 9}}}})
    assert of_kind(log, "band") == [
        {"evidence": {"status": "limited", "counts": {"pass": 2, "unavailable": 1}}},
        {"audit": {"status": "completed with findings", "findings": 3}},
        {"rating": "Underweight"},
    ]


def test_band_evidence_prefers_decision_context_coverage():
    _clock, log, tr = make()
    tr.on_stream([], {"decision_context": {"coverage": {"status": "limited", "counts": {"pass": 20, "fail": 0}}},
                      "evidence_quality": {"status": "limited", "checks": []}})
    assert of_kind(log, "band") == [{"evidence": {"status": "limited", "counts": {"pass": 20, "fail": 0}}}]


def test_append_after_close_is_dropped_without_error(tmp_path):
    log = EventLog()
    log.append("run", {"status": "running"})
    log.close()
    assert log.append("market", {"close": 1.0}) is None
    assert [e["kind"] for e in log.since(0)] == ["run"]
    log.write_jsonl(tmp_path / "e.jsonl")
    assert "market" not in (tmp_path / "e.jsonl").read_text(encoding="utf-8")


def test_write_jsonl_survives_a_value_json_cannot_encode(tmp_path):
    import datetime

    log = EventLog()
    log.append("tool", {"name": "x", "args": {"when": datetime.date(2026, 11, 13), "raw": b"\x00"}})
    log.write_jsonl(tmp_path / "e.jsonl")
    back = EventLog.read_jsonl(tmp_path / "e.jsonl").since(0)
    assert back[0]["data"]["args"]["when"] == "2026-11-13"


def test_report_event_carries_the_stage_text_as_streamed():
    _, log, tr = make()
    tr.on_stream([], {"market_report": "  Market view  "})
    tr.on_stream([], {"market_report": "  Market view  "})   # unchanged: no new event
    assert of_kind(log, "report") == [{"section": "market_report", "stage": "mkt", "text": "Market view"}]


def test_debate_report_events_carry_each_sides_latest_turn():
    _, log, tr = make()
    tr.on_stream([], {"investment_debate_state": {"bull_history": "\nBull Analyst: one", "bear_history": ""}})
    tr.on_stream([], {"investment_debate_state": {"bull_history": "\nBull Analyst: one",
                                                  "bear_history": "\nBear Analyst: two"}})
    tr.on_stream([], {"investment_debate_state": {"bull_history": "\nBull Analyst: one\nBull Analyst: three",
                                                  "bear_history": "\nBear Analyst: two"}})
    assert [(d["stage"], d["text"]) for d in of_kind(log, "report")] == [
        ("bul", "Bull Analyst: one"), ("ber", "Bear Analyst: two"), ("bul", "Bull Analyst: three")]


def test_long_report_text_is_capped_and_marked_truncated():
    from cli.console.tracker import REPORT_TEXT_LIMIT

    _, log, tr = make()
    tr.on_stream([], {"news_report": "x" * (REPORT_TEXT_LIMIT + 50)})
    (event,) = of_kind(log, "report")
    assert len(event["text"]) == REPORT_TEXT_LIMIT and event["truncated"] is True


def test_non_text_section_is_filed_once_without_text():
    _, log, tr = make()
    tr.on_stream([], {"advisory_audit": {"status": "complete"}})
    tr.on_stream([], {"advisory_audit": {"status": "complete", "more": 1}})
    assert of_kind(log, "report") == [{"section": "advisory_audit", "stage": "aud"}]


def test_sentiment_prefetch_tools_map_to_their_feeds():
    from cli.console.tracker import feed_for

    assert feed_for("prefetched_stocktwits") == "StockTwits, Reddit"
    assert feed_for("prefetched_reddit") == "StockTwits, Reddit"
    assert feed_for("prefetched_news") == "Independent news"
