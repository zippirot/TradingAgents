# Two-loop run: 10 changes, measured start to end

Ordered by the user 2026-11-15: "run 2 loops, 5 each, swap companies, follow all your recommendations, don't stop
until you do 10 and close all the gaps, do all the work, treat it as if it was your code base, measure the delta
from start and the end".

Read this first after any break. The ledger (`docs/loop/ledger.md`, from the end) has the detail.

## Rules for the run

- Bench only (`~/Worktrees/improvement-loop`). Install, push, merge and production are asked for at the end.
- Runs on the ChatGPT plan only. When its limit is hit, `scripts/outcome_until_done.py` waits and resumes.
- Test portfolio Fair band is 15 points, the user's own setting (was the 3-point default).
- Each change: reproduce or read the cause, failing test first, smallest change, full suite, targeted runs,
  ledger entry. Code never changes the rating; nothing is estimated; no new gates or confirmations.
- A change that would loosen a required check beyond what is already agreed, or adjust a filed figure in a new
  way, is written up for the user and not built.

## Measurement

| Label | Code | List | Purpose |
|---|---|---|---|
| `start2` | start commit | set 2 | start, the list loop A works on |
| `start3` | start commit | set 3 | start, the list loop B works on (never tuned on in loop A) |
| `mid3` | after loop A | set 3 | optional: what loop A did on companies it never saw |
| `end2` | final commit | set 2 | end |
| `end3` | final commit | set 3 | end |

Delta reported per list: runs rated, runs with a view, views by kind, direction right at 63 sessions, valuation
rank, and for a sample the movement between identical runs. Set 3 start to end is the cleanest measure of loop A;
both lists start to end measure the whole run.

## Loop A (set 2): candidates, in ranked order

1. The manager's view departs from code's reading of its own scenarios, always to the negative side.
2. NextEra 08-03 stops: "Primary filing at latest statement date unavailable".
3. An analyst's earnings build that gives 0.00 a share (McDonald's): cases refused, nothing priced.
4. The "no figure in this decision uses it" note sits in the Evidence section, not beside the rating.
5. The screen command reports a stop for companies a full run now rates.
6. Fast-growing or rebounding companies (Lilly, Lockheed): the forecast is a wide judgement from a stale year.
7. Oracle's closes read 172, 248, 142 on consecutive dates: verify the price record.

Five are built; a candidate that turns out not to be a defect is recorded and the next one taken.

## Loop B (set 3)

Ranked from `start3`: stopped runs first by cause, then no-view Holds, then what the views show.

## Progress

(appended as changes land)
- Start commit `97d252e8` (app code = installed d0769ae5; test band 15). Labels `start2`, `start3` running.
- Candidate 7 (Oracle's closes): checked against the price record; the moves are real. Not a defect.
- A1 `e548be1f`: a 10-Q or 10-K that SEC's structured-data file has not picked up is read from the filing itself (NextEra; `tests/test_unindexed_filing.py`). Runs `a1`: NEE 07-01, 08-03 and a current date (2026-11-13) all rated.
- A2 `2c0c51b8`: earnings build no longer rescaled by filed parts that do not tie to the filed EPS (McDonald's tags shares as 716.4; `tests/test_earnings_build.py`). Runs `a2` started.
- A3 `0057d5fc`: the screen command judges a company as a run does (`tests/test_screen.py`).
- A4: the decision card names a figure left out of the valuation (`tests/test_missing_figure_beside_the_rating.py`).
- A5: to be chosen from `start2` at band 15 (the manager's view against code's reading, or fast-growing companies).
- A2 confirmed (runs `a2` at 0057d5fc): McDonald's 05-01, 06-01, 07-01 all price three cases and reach a view (Fair). The two that stopped before are rated.
