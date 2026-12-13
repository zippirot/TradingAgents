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
    assert any(e["kind"] == "run" and e["data"]["status"] == "complete" for e in events)
    assert fake.task_hooks and fake.task_hooks[0] is not None
    assert web_env and web_env[0].startswith("http://127.0.0.1:")


def test_web_run_failure_emits_run_failed_and_reraises(monkeypatch, tmp_path, web_env):
    fake = _WebGraph(tmp_path)
    logs = []
    original = web.WebSession.fail

    def spy(self, exc):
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


def _run_cli_web(monkeypatch, tmp_path, fake):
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
    cli_run.run_analysis(web=True)
