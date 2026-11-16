"""The weekly logbook: what the full app said about 25 companies this week, kept to be read against outcomes.

    PYTHONPATH=$PWD python scripts/logbook.py run    [--date YYYY-MM-DD] [--hours 12]
    PYTHONPATH=$PWD python scripts/logbook.py skip   --reason "usage needed this week"
    PYTHONPATH=$PWD python scripts/logbook.py status

`run` analyses this week's list as of the day it runs with every analyst (market, social, news,
fundamentals), the code of the checkout this script is in, and the made-up standard portfolio. The three
lists take turns, so each company is run every third week. Runs already saved are not repeated; when the
ChatGPT plan's limit stops runs it waits and resumes, and never changes provider. Nothing is back-filled: a
week with no entry reads as missed. Read the results with `outcome_check.py report --label fwd`.
"""
from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import time
from pathlib import Path

from scripts import outcome_check

LABEL = "fwd"
ANALYSTS = "market,social,news,fundamentals"
BOOK = outcome_check.HOME / "logbook.jsonl"
SETS = (None, "2", "3")


def as_of(today: datetime.date) -> str:
    """The day it runs. A run dated in the past is historical to the app: it is given no outside estimates and
    only dated news. On a weekend the app reads Friday's close, and the outcome is measured from that close."""
    return today.isoformat()


def week(day: str | datetime.date) -> str:
    year, number, _ = (datetime.date.fromisoformat(day) if isinstance(day, str) else day).isocalendar()
    return f"{year}-W{number:02d}"


def week_set(day: str) -> str | None:
    return SETS[datetime.date.fromisoformat(day).isocalendar()[1] % len(SETS)]


def record(entry: dict, book: Path = BOOK) -> None:
    book.parent.mkdir(parents=True, exist_ok=True)
    with book.open("a") as out:
        out.write(json.dumps(entry) + "\n")


def status(book: Path = BOOK, today: datetime.date | None = None) -> list[str]:
    """One line per week from the first entry to this week; the latest entry of a week is the one shown."""
    entries = [json.loads(line) for line in book.read_text().splitlines() if line.strip()] if book.exists() else []
    if not entries:
        return ["logbook: no entries yet"]
    latest = {entry["week"]: entry for entry in entries}
    today = today or datetime.date.today()
    monday = datetime.date.fromisoformat(min(entry["date"] for entry in entries))
    monday -= datetime.timedelta(days=monday.weekday())
    out = []
    while monday <= today:
        name, entry = week(monday), latest.get(week(monday))
        if entry is None:
            out.append(f"{name}  " + ("open" if name == week(today) else "missed"))
        elif entry["status"] == "skipped":
            out.append(f"{name}  skipped  {entry.get('reason', '')}")
        else:
            out.append(f"{name}  {entry['status']:7}  {entry['saved']} of {entry['of']}"
                       + (f"  list {entry['set']}  as of {entry['date']}  code {entry['code']}" if "set" in entry else ""))
        monday += datetime.timedelta(days=7)
    return out


def run(day: str, hours: float, parallel: int) -> int:
    name = week_set(day)
    tickers = json.loads(outcome_check.set_path(name).read_text())["tickers"]
    chosen = {"dates": [day], "tickers": tickers}
    deadline = time.time() + hours * 3600
    while True:
        before = len(outcome_check.plan(chosen, LABEL))
        if before:
            outcome_check.run(LABEL, parallel, chosen, analysts=ANALYSTS)
        missing = len(outcome_check.plan(chosen, LABEL))
        if not missing or time.time() > deadline:
            break
        if missing == before:
            print(f"logbook: nothing saved this pass ({missing} missing); waiting 30 minutes", flush=True)
            time.sleep(1800)
    code = subprocess.run(["git", "rev-parse", "--short=8", "HEAD"], cwd=outcome_check.ROOT,  # noqa: S603, S607
                          capture_output=True, text=True, check=False).stdout.strip()
    record({"week": week(day), "date": day, "set": name or "1", "status": "partial" if missing else "ran",
            "saved": len(tickers) - missing, "of": len(tickers), "code": code,
            "at": datetime.datetime.now().isoformat(timespec="seconds")})
    print(f"logbook {week(day)}: {len(tickers) - missing} of {len(tickers)} saved as of {day}, list {name or '1'}")
    return 1 if missing else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("run", "skip", "status"))
    parser.add_argument("--date", help="run only: the as-of date; default is the last weekday")
    parser.add_argument("--reason", default="", help="skip only: why this week is passed over")
    parser.add_argument("--hours", type=float, default=12, help="run only: how long to keep waiting out the plan's limit")
    parser.add_argument("--parallel", type=int, default=4)
    args = parser.parse_args(argv)
    day = args.date or as_of(datetime.date.today())
    if args.action == "run":
        return run(day, args.hours, args.parallel)
    if args.action == "skip":
        record({"week": week(day), "date": day, "status": "skipped", "reason": args.reason,
                "at": datetime.datetime.now().isoformat(timespec="seconds")})
    print("\n".join(status()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
