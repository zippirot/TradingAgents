"""The weekly logbook: the full app's calls on 25 companies, written down each week to be read against outcomes."""
import datetime

from scripts import logbook, outcome_check


def test_a_run_is_dated_on_the_day_it_runs_and_measured_from_the_close_it_saw():
    # Found on the first week: dated on the Friday before, the app treated every run as historical and gave it
    # no outside estimates. A Saturday run is dated Saturday and its outcome starts at Friday's close.
    from scripts.lookback_outcomes import from_last_session
    assert logbook.as_of(datetime.date(2026, 11, 21)) == "2026-11-21"
    days, closes = ["2026-11-19", "2026-11-20", "2026-11-23", "2026-11-24"], [10.0, 11.0, 12.0, 13.0]
    assert from_last_session(days, closes, "2026-11-21") == [11.0, 12.0, 13.0]
    assert from_last_session(days, closes, "2026-11-23") == [12.0, 13.0]      # a trading day is itself, as before


def test_the_three_lists_take_turns_week_by_week():
    weeks = [logbook.week_set(f"2026-11-{day}") for day in ("13", "20", "27")]
    assert sorted(name or "1" for name in weeks) == ["1", "2", "3"]
    assert logbook.week_set("2026-12-04") == weeks[0]                       # every third week the same list


def test_the_logbook_runs_every_analyst_and_the_look_back_still_runs_two(tmp_path, monkeypatch):
    seen = []

    def fake(line, cwd, env, **_):
        seen.append(env["LOOP_ANALYSTS"])
        return type("Done", (), {"returncode": 0})()

    monkeypatch.setattr(outcome_check.subprocess, "run", fake)
    chosen = {"dates": ["2026-11-13"], "tickers": ["MSFT"]}
    outcome_check.run("fwd", 1, chosen, tmp_path, analysts=logbook.ANALYSTS)
    outcome_check.run("base", 1, chosen, tmp_path)
    assert seen == ["market,social,news,fundamentals", "market,fundamentals"]


def test_a_week_passed_over_is_written_down_and_a_week_with_no_entry_reads_as_missed(tmp_path):
    book = tmp_path / "logbook.jsonl"
    logbook.record({"week": "2026-W46", "date": "2026-11-13", "status": "ran", "saved": 25, "of": 25}, book)
    logbook.record({"week": "2026-W48", "date": "2026-11-27", "status": "skipped", "reason": "usage needed"}, book)
    text = "\n".join(logbook.status(book, today=datetime.date(2026, 12, 5)))
    assert "2026-W46  ran      25 of 25" in text
    assert "2026-W47  missed" in text
    assert "2026-W48  skipped  usage needed" in text
    assert "2026-W49  open" in text                                     # this week can still be run
    assert "2026-W50" not in text


def test_a_week_already_complete_is_not_run_again(tmp_path):
    saved = tmp_path / "logs-oc-fwd-20261113" / "MSFT" / "TradingAgentsStrategy_logs"
    saved.mkdir(parents=True)
    (saved / "full_states_log_2026-11-13.json").write_text("{}")
    assert outcome_check.plan({"dates": ["2026-11-13"], "tickers": ["MSFT"]}, logbook.LABEL, tmp_path) == []
