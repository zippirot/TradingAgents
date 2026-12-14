"""The --web console and the console command."""

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

import cli.run as cli_run
from cli.console import session as web
from tests.test_cli_memory_log import _FakeGraph, _run_cli
from tradingagents.graph.trading_graph import TradingAgentsGraph


class _WebGraph(_FakeGraph):
    def __init__(self, tmp_path):
        super().__init__()
        self.config = {"results_dir": str(tmp_path / "results")}
        self.task_hooks = []

    def run_settings(self):
        return {}

    def save_reports(self, final_state, ticker, save_path=None, html=True):
        return TradingAgentsGraph.save_reports(self, final_state, ticker, save_path, html=html)

    def stream_run(self, graph_input, on_task=None, **kwargs):
        self.task_hooks.append(on_task)
        if on_task:
            on_task("Market Analyst", "start", None)
        yield from super().stream_run(graph_input, **kwargs)


@pytest.fixture
def web_env(monkeypatch, tmp_path):
    started = []
    monkeypatch.setattr(web, "load_market", lambda *a: None)
    monkeypatch.setattr(web, "STATIC_DIR", tmp_path / "static")
    monkeypatch.setattr(web.WebSession, "serve_until_interrupted",
                        lambda self: (started.append(self.url), self.server.stop()))
    monkeypatch.setenv("SSH_CONNECTION", "1 2 3 4")   # never open a real browser
    return started


def test_without_web_flag_no_server_is_started(monkeypatch, tmp_path):
    created = []
    monkeypatch.setattr(web.ConsoleServer, "start", lambda self: created.append(1) or "x")
    _run_cli(monkeypatch, tmp_path, _FakeGraph())
    assert created == []


def test_web_run_saves_report_with_html_and_console_files(monkeypatch, tmp_path, web_env, capsys):
    fake = _WebGraph(tmp_path)
    _run_cli_web(monkeypatch, tmp_path, fake)

    reports = list((tmp_path / "results").glob("NVDA/2026-01-10/*/reports"))
    assert len(reports) == 1
    folder = reports[0]
    assert (folder / "complete_report.html").is_file()
    assert (folder / "console_data.json").is_file()
    events = [json.loads(line) for line in (folder / "console_events.jsonl").read_text().splitlines()]
    assert events[0]["data"]["status"] == "running"
    assert events[0]["data"]["ticker"] == "NVDA" and events[0]["data"]["analysis_date"] == "2026-01-10"
    assert events[0]["data"]["started_at"] and events[0]["data"]["analysts"] == ["market"]
    assert any(e["kind"] == "run" and e["data"]["status"] == "complete" for e in events)
    assert fake.task_hooks and fake.task_hooks[0] is not None
    assert web_env and web_env[0].startswith("http://127.0.0.1:")


def test_web_run_failure_emits_run_failed_and_reraises(monkeypatch, tmp_path, web_env):
    fake = _WebGraph(tmp_path)
    logs = []
    original = web.WebSession.fail
    sessions = []

    def spy(self, exc):
        sessions.append(self)
        original(self, exc)
        logs.extend(e for e in self.log.since(0) if e["kind"] == "run")

    monkeypatch.setattr(web.WebSession, "fail", spy)

    def broken(graph_input, **kw):
        raise RuntimeError("boom")
        yield
    fake.stream_run = broken
    with pytest.raises(RuntimeError, match="boom"):
        _run_cli_web(monkeypatch, tmp_path, fake)

    assert logs[-1]["data"] == {"status": "failed", "error": "RuntimeError"}
    log = (tmp_path / "results/NVDA/2026-01-10/message_tool.log").read_text()
    rows = [json.loads(line.removeprefix("[Evaluation Attempt] "))
            for line in log.splitlines() if line.startswith("[Evaluation Attempt] ")]
    assert [row["event"] for row in rows] == ["started", "failed"]
    assert sessions and sessions[0].server._httpd is None   # the server was stopped


def test_console_command_rejects_folder_without_console_data(tmp_path):
    from cli import main as cli_main

    result = CliRunner().invoke(cli_main.app, ["console", str(tmp_path)])
    assert result.exit_code == 1
    assert "console_data.json" in result.output
    missing = CliRunner().invoke(cli_main.app, ["console", str(tmp_path / "nope")])
    assert missing.exit_code == 1 and "No report folder" in missing.output


def test_console_command_serves_a_saved_run(monkeypatch, tmp_path):
    from cli import main as cli_main

    (tmp_path / "console_data.json").write_text("{}")
    seen = []
    monkeypatch.setattr(web, "_wait_for_interrupt", lambda: seen.append("waited"))
    monkeypatch.setenv("SSH_CONNECTION", "1 2 3 4")
    result = CliRunner().invoke(cli_main.app, ["console", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "http://127.0.0.1:" in result.output and seen == ["waited"]


def test_url_is_printed_when_no_graphical_browser(monkeypatch, tmp_path, web_env, capsys):
    assert cli_run._graphical_browser() is None
    _run_cli_web(monkeypatch, tmp_path, _WebGraph(tmp_path))
    assert "Run console: http://127.0.0.1:" in capsys.readouterr().out


def _run_cli_web(monkeypatch, tmp_path, fake, port=0):
    import cli.main as m
    from cli.models import AnalystType
    from tests.test_cli_memory_log import _FakeBuffer, _NullLive

    monkeypatch.setattr(cli_run, "TradingAgentsGraph", lambda *a, **k: fake)
    monkeypatch.setattr(cli_run, "message_buffer", _FakeBuffer())
    monkeypatch.setattr(cli_run, "create_layout", lambda: None)
    monkeypatch.setattr(cli_run, "update_display", lambda *a, **k: None)
    monkeypatch.setattr(cli_run, "Live", _NullLive)
    monkeypatch.setattr(cli_run, "get_user_selections", lambda flags=None: {
        "ticker": "NVDA", "analysis_date": "2026-01-10",
        "analysts": [AnalystType.MARKET], "asset_type": "stock"})
    monkeypatch.setattr(cli_run, "_build_run_config", lambda selections, checkpoint: {
        "data_cache_dir": str(tmp_path / "cache"), "results_dir": str(tmp_path / "results"),
        "max_debate_rounds": 1, "max_risk_discuss_rounds": 1})
    monkeypatch.setattr(m.typer, "prompt", lambda *a, **k: "N")
    cli_run.run_analysis(web=True, port=port, selections={
        "ticker": "NVDA", "analysis_date": "2026-01-10",
        "analysts": [AnalystType.MARKET], "asset_type": "stock"})


def test_no_terminal_run_returns_and_stops_the_server(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(web, "load_market", lambda *a: None)
    monkeypatch.setenv("SSH_CONNECTION", "1 2 3 4")
    monkeypatch.setattr(cli_run.sys.stdin, "isatty", lambda: False)
    made = []
    original = web.WebSession.__init__

    def spy(self, *a, **k):
        original(self, *a, **k)
        made.append(self)

    monkeypatch.setattr(web.WebSession, "__init__", spy)
    _run_cli_web(monkeypatch, tmp_path, _WebGraph(tmp_path))   # must return, not wait
    out = capsys.readouterr().out
    assert made[0].server._httpd is None
    assert "no longer live" in out and "tradingagents console" in out


def test_finish_error_fails_the_session_and_reraises(monkeypatch, tmp_path, web_env):
    def broken(self, final_state, report_dir):
        raise ValueError("bad data")

    monkeypatch.setattr(web.WebSession, "finish", broken)
    seen = []
    original = web.WebSession.fail
    monkeypatch.setattr(web.WebSession, "fail", lambda self, exc: (seen.append(exc), original(self, exc)))
    with pytest.raises(ValueError, match="bad data"):
        _run_cli_web(monkeypatch, tmp_path, _WebGraph(tmp_path))
    assert isinstance(seen[0], ValueError)


def test_port_in_use_exits_with_a_plain_message(monkeypatch, tmp_path, web_env, capsys):
    import socket

    import typer

    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        monkeypatch.setattr(cli_run.sys.stdin, "isatty", lambda: False)
        with pytest.raises(typer.Exit):
            _run_cli_web(monkeypatch, tmp_path, _WebGraph(tmp_path), port=taken.getsockname()[1])
    assert "is not available" in capsys.readouterr().out


def test_run_info_carries_selections_and_settings_without_fetching():
    import datetime

    import tradingagents

    config = {"llm_provider": "openrouter", "deep_think_llm": "deep-x", "quick_think_llm": "quick-y",
              "quick_think_provider": "openai", "max_debate_rounds": 3, "max_risk_discuss_rounds": 2,
              "data_vendors": {"core_stock_apis": "yfinance", "fundamental_data": "sec_edgar,yfinance"},
              "backend_url": "https://user:secret@example.invalid"}
    session = web.WebSession({"ticker": "DOCN", "analysis_date": "2026-11-13"}, config, None,
                             ["market", "news"])
    info = session.run_info()
    assert info == {
        "ticker": "DOCN", "analysis_date": "2026-11-13", "started_at": info["started_at"],
        "deep_model": "deep-x", "quick_model": "quick-y", "provider": "openrouter",
        "deep_provider": "openrouter", "quick_provider": "openai",
        "research_rounds": 3, "risk_rounds": 2, "analysts": ["market", "news"],
        "data_vendors": {"core_stock_apis": "yfinance", "fundamental_data": "sec_edgar,yfinance"},
        "version": tradingagents.__version__,
    }
    started = datetime.datetime.fromisoformat(info["started_at"])
    assert started.tzinfo is not None
    assert "secret" not in json.dumps(info)   # no endpoints or credentials


def test_market_band_event_after_sources_are_acquired(monkeypatch):
    import pandas as pd

    from cli.console.tracker import StageTracker

    days = pd.bdate_range(end="2026-11-13", periods=3)
    frame = pd.DataFrame({"Date": days, "Open": [10.0, 11.0, 12.0], "High": [11.0, 12.0, 13.0],
                          "Low": [9.0, 10.0, 11.0], "Close": [10.0, 11.0, 12.1], "Volume": [100, 200, 300]})
    asked = []
    monkeypatch.setattr(web, "load_market", lambda ticker, date, cache_dir=None: asked.append((ticker, date)) or frame)
    session = web.WebSession({"ticker": "DOCN", "analysis_date": "2026-11-13"}, {}, None, ["market"])
    session.tracker = StageTracker(session.log, ["market"])
    session.on_task("Source Acquisition", "start")
    assert asked == []                       # prices are cached only once sources finish
    session.on_task("Source Acquisition", "finish")
    events = _market_events(session)
    assert asked == [("DOCN", "2026-11-13")]
    assert len(events) == 1
    band = events[0]
    assert band["close"] == 12.1 and band["session_date"] == "2026-11-13"
    assert round(band["change_pct"], 2) == 10.0 and band["volume"] == 300
    assert band["vs_sma50_pct"] is None and band["vs_sma200_pct"] is None   # too little history: null
    session.on_task("Market Analyst", "start")
    assert asked == [("DOCN", "2026-11-13")]  # not again until the market analyst finishes
    session.on_task("Market Analyst", "finish")  # its tools write or refresh the price cache
    assert len(_market_events(session, 2)) == 2
    assert asked == [("DOCN", "2026-11-13")] * 2


def test_market_band_event_with_no_price_data_is_all_null(monkeypatch):
    from cli.console.tracker import StageTracker

    monkeypatch.setattr(web, "load_market", lambda *a: None)
    session = web.WebSession({"ticker": "DOCN", "analysis_date": "2026-11-13"}, {}, None, ["market"])
    session.tracker = StageTracker(session.log, ["market"])
    session.on_task("Market Analyst", "start")   # a resumed run: sources already done
    events = _market_events(session)
    assert events and all(value is None for value in events[0].values())


def test_session_reads_prices_from_the_runs_cache_dir_without_fetching(monkeypatch, tmp_path):
    import tradingagents.dataflows.vendors.yahoo.ohlcv as ohlcv
    from tests.test_console_market import _write_cache

    def refuse(*a, **k):
        raise AssertionError("the console tried to download or write prices")

    for name in ("load_ohlcv", "yf_retry", "recorded_history", "replace_file"):
        monkeypatch.setattr(ohlcv, name, refuse)
    path = _write_cache(tmp_path, "2026-11-14T15:00:00+00:00")
    before = (path.stat().st_mtime, path.read_bytes())
    session = web.WebSession({"ticker": "DOCN", "analysis_date": "2026-11-13"},
                             {"data_cache_dir": str(tmp_path)}, None, ["market"])
    frame = session._market()
    assert frame is not None and frame["Close"].iloc[-1] == 23.0
    assert (path.stat().st_mtime, path.read_bytes()) == before
    assert web.WebSession({"ticker": "DOCN", "analysis_date": "2026-11-13"},
                          {"data_cache_dir": str(tmp_path / "none")}, None)._market() is None


def _market_events(session, count=1, timeout=5.0):
    """Wait for the background market thread's events (at least ``count``)."""
    import time

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        events = [e["data"] for e in session.log.since(0) if e["kind"] == "market"]
        if len(events) >= count:
            return events
        time.sleep(0.02)
    return []
