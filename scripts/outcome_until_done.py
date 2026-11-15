"""Run the outcome check for one label until every run of its set is saved, waiting out the plan's usage limit.

    PYTHONPATH=$PWD python scripts/outcome_until_done.py --label NAME [--set N] [--hours 48]

The ChatGPT plan stops answering when its usage limit is reached; runs then fail quickly. This repeats
`outcome_check.py run` (which skips what is saved) and waits 30 minutes whenever a pass saved nothing new. It
never changes provider.
"""
from __future__ import annotations

import argparse
import json
import time

from scripts import outcome_check


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--label", required=True)
    parser.add_argument("--set", dest="chosen")
    parser.add_argument("--parallel", type=int, default=4)
    parser.add_argument("--hours", type=float, default=48)
    args = parser.parse_args(argv)
    chosen = json.loads(outcome_check.set_path(args.chosen).read_text())
    deadline = time.time() + args.hours * 3600
    while True:
        before = len(outcome_check.plan(chosen, args.label))
        if not before:
            print(f"{args.label}: complete", flush=True)
            return 0
        outcome_check.run(args.label, args.parallel, chosen)
        after = len(outcome_check.plan(chosen, args.label))
        if not after:
            print(f"{args.label}: complete", flush=True)
            return 0
        if time.time() > deadline:
            print(f"{args.label}: gave up with {after} run(s) missing", flush=True)
            return 1
        if after == before:
            print(f"{args.label}: nothing saved this pass ({after} missing); waiting 30 minutes", flush=True)
            time.sleep(1800)


if __name__ == "__main__":
    raise SystemExit(main())
