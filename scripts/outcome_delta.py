"""Set one label of the outcome check beside another: coverage, views, agreement with the arithmetic, outcomes.

    PYTHONPATH=$PWD python scripts/outcome_delta.py --set N LABEL [LABEL ...]

Reads the saved runs of each label (never the portfolio inputs) and prints one column per label. Outcomes are
against the market over 63 trading sessions, from scripts/lookback_outcomes.py.
"""
from __future__ import annotations

import argparse
import glob
import json
import statistics
from pathlib import Path

from scripts import outcome_check

HOME = Path.home() / ".tradingagents" / "loop"


def saved(label: str, chosen: dict, home: Path = HOME) -> dict:
    out = {}
    for path in sorted(glob.glob(str(home / f"logs-oc-{label}-*/*/TradingAgentsStrategy_logs/full_states_log_*.json"))):
        with open(path, encoding="utf-8") as handle:
            state = json.load(handle)
        state = next(iter(state.values())) if len(state) == 1 else state
        key = (state.get("company_of_interest"), state.get("trade_date"))
        if key in out or key[0] not in chosen["tickers"] or key[1] not in chosen["dates"]:
            continue
        decision = (state.get("decision_context") or {}).get("scenario_decision") or {}
        manager = ((state.get("unvalidated_outputs") or {}).get("portfolio_manager") or {}).get("structured") or {}
        gap = decision.get("return_gap_points")
        out[key] = {"rating": state.get("final_rating"), "view": manager.get("stock_view"),
                    "reading": decision.get("valuation_reading"), "gap": None if gap is None else float(gap)}
    return out


def measures(label: str, chosen: dict, excess: dict, home: Path = HOME) -> dict:
    runs = saved(label, chosen, home)
    viewed = {k: v for k, v in runs.items() if v["view"]}
    both = [v for v in viewed.values() if v["reading"]]

    def right(field):
        calls = [(v[field] == "Attractive") == (excess[k] > 0) for k, v in viewed.items()
                 if v[field] in ("Attractive", "Unattractive") and excess.get(k) is not None]
        return f"{sum(calls)} of {len(calls)}"

    def mean(view):
        found = [excess[k] for k, v in viewed.items() if v["view"] == view and excess.get(k) is not None]
        return f"{statistics.mean(found):+.1f} ({len(found)})" if found else "none"

    return {
        "runs saved": len(runs),
        "rated": sum(v["rating"] != "REVIEW" for v in runs.values()),
        "with a view": len(viewed),
        "views A/F/U": "/".join(str(sum(v["view"] == name for v in viewed.values())) for name in ("Attractive", "Fair", "Unattractive")),
        "code reading A/F/U": "/".join(str(sum(v["reading"] == name for v in both)) for name in ("Attractive", "Fair", "Unattractive")),
        "view differs from code reading": f"{sum(v['view'] != v['reading'] for v in both)} of {len(both)}",
        "Underweight or Sell": sum(v["rating"] in ("Underweight", "Sell") for v in runs.values()),
        "Overweight or Buy": sum(v["rating"] in ("Overweight", "Buy") for v in runs.values()),
        "direction right, view": right("view"),
        "direction right, code reading": right("reading"),
        "excess, Attractive": mean("Attractive"), "excess, Fair": mean("Fair"), "excess, Unattractive": mean("Unattractive"),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("labels", nargs="+")
    parser.add_argument("--set", dest="chosen")
    args = parser.parse_args(argv)
    chosen = json.loads(outcome_check.set_path(args.chosen).read_text())
    from scripts.lookback_outcomes import outcomes, runs

    excess = {}
    for label in args.labels:
        for row in outcomes(runs(HOME, f"logs-oc-{label}-")):
            excess.setdefault((row["ticker"], row["date"]), row.get("excess_63"))
    table = {label: measures(label, chosen, excess) for label in args.labels}
    width = max(len(name) for name in next(iter(table.values())))
    print(" " * width + " | " + " | ".join(f"{label:>16}" for label in args.labels))
    for name in next(iter(table.values())):
        print(f"{name:<{width}} | " + " | ".join(f"{str(table[label][name]):>16}" for label in args.labels))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
