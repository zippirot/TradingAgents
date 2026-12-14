"""The console for one run: live while it runs, saved beside the report after."""

from __future__ import annotations

import contextlib
import datetime
import threading
import time
import webbrowser
from pathlib import Path

from cli.console.events import EventLog
from cli.console.market import load_market, market_band
from cli.console.report_data import build_console_data, write_console_data
from cli.console.server import ConsoleServer
from cli.console.tracker import StageTracker

STATIC_DIR = Path(__file__).parent / "static"
EVENTS_FILE = "console_events.jsonl"
DATA_FILE = "console_data.json"


def open_in_browser(url: str, say) -> None:
    """Open the page when a graphical browser exists; the URL is always printed by the caller."""
    from cli.run import _graphical_browser

    browser = _graphical_browser()
    if browser is None:
        return
    try:
        opened = browser.open(url)
    except (webbrowser.Error, OSError):
        opened = False
    if not opened:
        say(f"Could not open a browser; open {url} yourself.")


def _wait_for_interrupt() -> None:
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass


class WebSession:
    def __init__(self, selections: dict, config: dict, stats_handler, selected_analysts=None, port: int = 0):
        self.selections = selections
        self.config = config
        self.stats_handler = stats_handler
        self.analysts = list(selected_analysts or [])
        self.log = EventLog()
        self.started_at = datetime.datetime.now().astimezone()  # wall clock of event time 0
        self.server = ConsoleServer(self.log, STATIC_DIR, port=port)
        self.tracker: StageTracker | None = None
        self.url: str | None = None
        self._stop_stats = threading.Event()
        self._market_started = False

    def bind(self) -> str:
        """Open the local port; raises OSError if it is taken."""
        if self.url is None:
            self.url = self.server.start()
        return self.url

    def start(self, resumed: bool = False) -> str:
        self.bind()
        self.tracker = StageTracker(
            self.log, self.analysts, resumed=resumed,
            research_rounds=self.config.get("max_debate_rounds", 1),
            risk_rounds=self.config.get("max_risk_discuss_rounds", 1),
            run_info=self.run_info())
        threading.Thread(target=self._post_stats, daemon=True).start()
        return self.url

    def run_info(self) -> dict:
        """What the run analyzes and with which settings, from the selections and config only.

        The issuer's company name is not part of the selections, so it is left out.
        """
        import tradingagents

        cfg = self.config
        provider = cfg.get("llm_provider")
        return {
            "ticker": self.selections.get("ticker"),
            "analysis_date": str(self.selections.get("analysis_date") or "") or None,
            "started_at": self.started_at.isoformat(timespec="seconds"),
            "deep_model": cfg.get("deep_think_llm"),
            "quick_model": cfg.get("quick_think_llm"),
            "provider": provider,
            "deep_provider": cfg.get("deep_think_provider") or provider,
            "quick_provider": cfg.get("quick_think_provider") or provider,
            "research_rounds": cfg.get("max_debate_rounds"),
            "risk_rounds": cfg.get("max_risk_discuss_rounds"),
            "analysts": list(self.analysts),
            "data_vendors": dict(cfg.get("data_vendors") or {}),
            "version": tradingagents.__version__,
        }

    def _post_stats(self) -> None:
        while not self._stop_stats.wait(1.0):
            with contextlib.suppress(Exception):
                self.tracker.on_stats(self.stats_handler.get_stats())

    def on_task(self, node, phase, error=None):
        self.tracker.on_task(node, phase, error)
        # First read once sources are acquired (a resumed run starts at a later stage).
        if not self._market_started and (node != "Source Acquisition" or phase == "finish"):
            self._market_started = True
            threading.Thread(target=self._post_market, daemon=True).start()
        elif node == "Market Analyst" and phase == "finish":
            # The market analyst's tools write or refresh the price cache: read it again.
            threading.Thread(target=self._post_market, daemon=True).start()

    def _post_market(self) -> None:
        """Append the market band (missing values null); never blocks or breaks the run."""
        with contextlib.suppress(Exception):
            self.log.append("market", market_band(self._market()))

    def _market(self):
        """The run's cached prices, read only (never downloaded or rewritten)."""
        return load_market(self.selections["ticker"], str(self.selections["analysis_date"]),
                           self.config.get("data_cache_dir"))

    def on_stream(self, messages, state):
        self.tracker.on_stream(messages, state)

    def finish(self, final_state: dict, report_dir: Path) -> None:
        from tradingagents.agents.rating import is_review, run_rating

        self._stop_stats.set()
        report_dir = Path(report_dir)
        self.tracker.on_stats(self.stats_handler.get_stats())
        market = self._market()
        data = build_console_data(final_state, report_dir, market)
        write_console_data(report_dir, data)
        decision_id = (final_state.get("publication_record") or {}).get("decision_id")
        self.tracker.finish(decision_id)
        if is_review(run_rating(final_state)):
            self.log.append("run", {"status": "review", "decision_id": decision_id})
        self.log.write_jsonl(report_dir / EVENTS_FILE)
        self.server.set_report_dir(report_dir)
        self.log.close()

    def fail(self, exc) -> None:
        """Report the failure and stop serving; never raises, so it cannot mask the real error."""
        self._stop_stats.set()
        name = exc if isinstance(exc, str) else type(exc).__name__
        with contextlib.suppress(Exception):
            if self.tracker is not None:
                self.tracker.fail(name)
            self.log.close()
            time.sleep(0.3)   # let a connected browser read the last events
        with contextlib.suppress(Exception):
            self.server.stop()

    def stop(self) -> None:
        self._stop_stats.set()
        self.server.stop()

    def serve_until_interrupted(self) -> None:
        _wait_for_interrupt()
        self.server.stop()


def serve_saved(path: Path, port: int, say) -> None:
    """Serve a saved report folder's console until Ctrl+C; raises ValueError if it has none."""
    path = Path(path).expanduser()
    if not path.is_dir():
        raise ValueError(f"No report folder at {path}")
    if not (path / DATA_FILE).is_file():
        raise ValueError(f"{path} has no {DATA_FILE}; it was not saved with the run console.")
    events = path / EVENTS_FILE
    log = EventLog.read_jsonl(events) if events.is_file() else EventLog()
    log.close()
    server = ConsoleServer(log, STATIC_DIR, report_dir=path, port=port)
    url = server.start()
    say(f"Run console: {url}")
    open_in_browser(url, say)
    say("Press Ctrl+C to stop.")
    _wait_for_interrupt()
    server.stop()
