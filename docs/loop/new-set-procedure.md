# "New list" / "new set of companies": what to do

Agreed with the user 2026-11-13. The loop runs in blocks of 5 changes. Each block is judged on its own
list of 25 companies, so the app is not tuned to familiar names. When the user says "new list" or
"new set of companies", do these steps without asking again. Runs use the ChatGPT plan (Terra).

1. **Close the current block.** If its end run has not been done, run the full set on the installed
   version and apply the pass rule against that block's own baseline. Record the verdict in the ledger.
2. **Pick the next list.** N = the next unused number. 25 US-listed companies, none in any earlier
   `docs/loop/outcome_set*.json`, spread across sectors, with at least one bank and one insurer. Same four
   dates unless a later date now has 63 trading sessions after it. Save as `docs/loop/outcome_set_N.json`
   (the test in `tests/test_outcome_check.py` checks set 2; extend it for N). Show the user the list; they
   need not approve it before the baseline starts.
3. **Baseline.** From a frozen worktree at the installed version (`~/Worktrees/outcome-baseline`):
   `PYTHONPATH=$PWD python scripts/outcome_check.py run --label sNbase --set N --parallel 4`
   (100 runs, 2 to 3 hours, resumable with the same command). Then `report --label sNbase`.
4. **Rank and bring to the user.** Stopped runs, rated views, direction right, the losses ranked with a
   recommendation. The user picks the target.
5. **Five changes.** Each: failing test first, one change, then targeted runs only (the companies and
   dates the change could affect, plus one date of the set as a spot check, label `sNcK`). Install needs
   the user's approval each time, as always.
6. **End run.** Full set on the final version: `run --label sNend --set N`, then
   `report --label sNend --against sNbase`. Pass rule, on the block as a whole: PASS when at least 8 views
   changed and they moved toward what happened at least twice as often as away; FAIL when more moved away
   than toward; otherwise NEUTRAL. The number of rated views must not fall.
7. **Record.** Ledger, the open-decisions map and the handoff. Then wait for "new list".

Rules that hold throughout: a label belongs to one set and is compared only with that set's baseline;
results from different sets are never pooled into one score; nothing here authorises a merge, push,
install or production promotion.

Sets so far: 1 = `outcome_set.json` (labels `base`, `cycle1`); 2 = `outcome_set_2.json` (not yet run).
