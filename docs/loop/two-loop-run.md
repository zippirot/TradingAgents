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
- A5 `61c56c8e`: the Portfolio Manager is told how wide Fair is before it gives its view (it never was; `tests/test_manager_told_the_fair_band.py`). Loop A is complete: A1 to A5.
- Start numbers (band 15), from `scripts/outcome_delta.py`:
  - `start2`: 100 saved, 97 rated, 97 with a view; views A/F/U 6/55/36; code reading 5/72/16; view differs from reading 21 of 93; Underweight or Sell 72; direction right 24 of 42 by view, 13 of 21 by code reading.
  - `start3`: 100 saved, 83 rated, 82 with a view; views 5/33/44; code reading 3/49/27; view differs 18 of 79; Underweight or Sell 65; direction right 19 of 49 by view, 11 of 30 by reading.
- `mid3` (loop A's code, 61c56c8e, on set 3) running: loop A's effect on a list it never saw, and loop B's baseline.

## Loop B (set 3), ranked from `start3`

Stopped: Chubb 4, Duke 4, Morgan Stanley 4, IBM 3, Prologis 1, Target 1. Rated with no view: FedEx 1. And at band 15, 21 of 33 Fair stocks the portfolio does not hold are rated Underweight (32 of 51 on set 2).

- B1 `992973f0` Chubb: a dividend tagged in two currencies stopped the whole company (a regression from the dividend added on 2026-11-13). It is left out and said (`tests/test_ambiguous_dividend_tag.py`).
- B2 `f3ec3873` Morgan Stanley: outside owners shown only in the total-equity line now enter the balance check; liabilities plus total equity equals assets exactly (`tests/test_total_equity_without_a_minority_line.py`).
- B3: a Fair stock that is not held is a Hold unless a portfolio reason is named; the manager is told and asked once; code never changes the rating (`tests/test_fair_not_held_is_hold.py`).
- B4, B5: from IBM (a 1m balance residual with no stated rounding), Duke (document byte limit; liabilities sum), and the single stops (Prologis, Target, FedEx) once `mid3` shows what loop A already cleared.
- B4 `446974ea` Duke: its combined 10-K is 16,080,280 bytes against a 16,000,000 ceiling; ceiling raised to 24 MB (`tests/test_large_annual_report.py`).
- B5 Target: a cold first run needs twelve document requests against a budget of ten, so the last earnings exhibit was refused and the run stopped; budget 16 requests and 150 seconds (`tests/test_filing_request_budget.py`). Loop B is complete: B1 to B5.
- Not built, for the user: IBM stops on a 1m balance residual (156,230m against 156,229m) whose rounding cannot be assessed; accepting it would loosen the balance-sheet check. FedEx 05-01 is a Hold with no view after its Freight separation: honest, left. Prologis 08-03 is expected to clear with A1; `mid3` will show.
- Runs `b1` (Chubb, Morgan Stanley, Duke, 12 runs at 446974ea) in progress. Then the end measurement: `end2` and `end3` at the final commit.
- Runs `b1` (446974ea): Chubb 4 of 4 rated (Hold, Fair), Duke 4 of 4 (Hold, Fair), Morgan Stanley 3 of 4. Two leftovers found and fixed in `ad731c1a`: Morgan Stanley 05-01 stopped on "No eligible 10-Q primary filing in recent metadata" (older filing lists are now read for a missing 10-Q as well as a 10-K); Chubb's cases had no value against the price because the case took a 2022 cash balance as its share-basis date (`case_basis_date`). Tests in `tests/test_older_submissions.py`. Suite 4,944.
- Final code for the end measurement: `ad731c1a`. `end2` started; `end3` follows `mid3`. Runs `b2` confirm the leftovers and the single stops.
- Runs `b2` (ad731c1a): Morgan Stanley 05-01 rated; Chubb now has a value against the price (gaps -15.0, -8.4); Target 05-01 rated; IBM still stops (balance residual, for the user). Prologis 08-03 showed a REGRESSION from A1: its 10-Q covers two registrants, both sets of undimensioned figures were read, cash became ambiguous and no evidence was read. Fixed in the next commit: a filing that states one figure two ways is not read and is named (`tests/test_unindexed_filing.py`). Prologis 08-03 then reads as it did at the start (a stop: its June figures are not in SEC's file and cannot be told apart in the filing).
- `end2` was started one commit earlier (ad731c1a). The later commit only changes what happens for a filing with conflicting figures, which before raised an error. Any `end2` run that stopped with "SEC unavailable" is re-run on the final commit; all others are identical under both.
- `mid3` (loop A's code on set 3, which loop A never saw) against `start3`: rated 83 to 84; views A/F/U 5/33/44 to 4/53/26; view differs from code's reading 18 of 79 to 5 of 80; Underweight or Sell 65 to 63 (loop B's rule is not in this code); direction right by view 19 of 49 to 11 of 30. Telling the manager the band removed most of its departures from its own arithmetic.
- `end2` against `start2` (set 2, 100 runs each): rated 97 to 98 (NextEra 08-03; the two left are Exxon's dates from July, by the user's decision); with a view 97 to 98; views A/F/U 6/55/36 to 5/78/15; view differs from code's reading 21 of 93 to 1 of 98; ratings Underweight 72, Hold 17, Overweight 8 to Underweight 21, Hold 66, Overweight 11; Fair views rated Underweight 36 to 6; direction right by view 24 of 42 to 14 of 20; mean result against the market for Unattractive views -1.2 to -2.7, Attractive -3.1 to +1.9. No rating or view lost. No run stopped on "SEC unavailable" other than Exxon, so none needed re-running on the later commit.
- `end3` against `start3` (set 3, 100 runs each; `mid3` between): rated 83, 84, 96; with a view 82, 83, 94; views A/F/U 5/33/44, 4/53/26, 3/64/27; view differs from code's reading 18 of 79, 5 of 80, 1 of 91; ratings Underweight 65, Hold 13, Overweight 5 at the start and Underweight 29, Hold 65, Overweight 2 at the end; Fair views rated Underweight 21 to 2; direction right by view 19 of 49, 11 of 30, 11 of 30. Stopped at the end, 4: IBM 3 (the 1m balance residual, for the user), Prologis 08-03 (its June figures are not in SEC's file and its 10-Q covers two registrants). Rated with no view, 2: FedEx 05-01 (after its Freight separation; as at the start) and Target 07-01 (the manager returned no stock view in that one run; cases priced; not a code path). No rating lost.

## Result, start to end (200 runs each side)

| | Start | End |
|---|---|---|
| Rated | 180 | 194 |
| With a view | 179 | 192 |
| Rated Underweight or Sell | 137 | 50 |
| Rated Hold | 30 | 131 |
| Manager's view differs from code's reading | 39 of 172 | 2 of 189 |
| Fair views rated Underweight | 57 | 8 |
| Direction right, of views that took a side | 43 of 91 (47%) | 25 of 50 (50%) |

Final code `79ae8a49` (records after it). Suite 4,945 passed; ruff clean. Not installed.
Open for the user: install; IBM's balance residual; Exxon's dates from July 2026 (left by their decision).
