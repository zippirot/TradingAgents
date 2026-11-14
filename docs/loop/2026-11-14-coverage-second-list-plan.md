# TradingAgents: get the second list's stopped companies to a rating

Written 2026-11-14. Status: APPROVED 2026-11-14 ("use your recommendations for decisions"): C1 yes, C2 yes with its boundary, C3 yes, C4 install once at the end. Approval covers the build and its runs on the bench. It does not cover merge, push, install or production promotion; those are asked for when the work is done. Nothing is built yet.

## The outcome

On the second list of 25 companies, 35 of 100 past-date runs stop without a rating. Nine companies stop on every date. After this plan, as many of those as can honestly be rated are rated, and the ones that cannot say plainly why.

## Where it stands

| Group | Companies | Runs | What stops them |
|---|---|---|---|
| 1. A line the company files is not read | Booking, NextEra, TJX, Exxon | 16 | Net income or revenue not found; for Exxon, no filings read at all |
| 2. Cash at a lender or card company | American Express, Bank of America | 8 | Cash cannot be established from the lines the app reads |
| 3. The filing does not state a required figure on its own | Procter & Gamble, Thermo Fisher, T-Mobile | 11 | Lease payments, an equity reconciliation, a debt breakdown |

These causes come from the saved run records. None has been reproduced yet; step 1 of each group does that.

## How each company is handled

The same four steps every time, one company at a time:

1. **Reproduce** the stop with a failing test built from that company's real filing data.
2. **Fix** the smallest thing that makes the test pass.
3. **Confirm** with that company's four past-date runs.
4. **Check nothing else moved:** the full test suite, then a note in the record.

If a cause turns out to be different from the table, I fix what I find when it stays inside this plan, and tell you when it does not.

## Group 1: read what is filed (no check is loosened)

Order: Exxon, Booking, NextEra, TJX.

- **Exxon:** nothing was read, so this is most likely a lookup fault and the cheapest to clear.
- **Booking, NextEra, TJX:** the company reports the figure under a different label from the ones the app looks for. The fix adds the label the company actually uses. The figure must still come from the filing; nothing is estimated.
- **NextEra** also fails a second check (cash spending). If that remains after the revenue fix, it moves to group 3.

Done when: each company reaches a rating on its four dates, or the record names the exact remaining stop.

## Group 2: cash at a lender or card company

Order: Bank of America, American Express.

- JPMorgan already passes, so the app has a way to read a bank's cash. I find why that way does not reach these two and extend it.
- Bank of America also fails the cash-spending check. If that remains, it moves to group 3.

Done when: both reach a rating on their four dates, or the record names the remaining stop.

## Group 3: the filing does not state the figure (needs your decision)

These three stop because a required figure is not stated on its own in the filing:

- **Thermo Fisher, Procter & Gamble:** lease and equipment payments during the period.
- **Procter & Gamble:** two lines of the equity reconciliation.
- **T-Mobile:** a breakdown of borrowings.

Reading more will not clear these. The only way is to accept less, and that is your call. I propose one rule, with a boundary:

> **A missing figure stops the run only when a number in the decision depends on it.** When nothing in the valuation, the rating or the size uses the missing figure, the run continues and the report states in plain words which figure the filing does not give and what was left out because of it.

What the rule does not do:

- It never fills in, estimates or assumes a figure.
- It does not apply when the valuation or the rating uses the missing figure. Those runs still stop.
- It does not touch the checks that the statements add up (balance sheet, core statements, source matching).

For each of the three companies I first establish whether any decision number depends on the missing figure. Only where none does is the run allowed through. I bring you the list of which runs pass under the rule and which still stop before anything is installed.

The same rule would cover the 11 stopped runs left from the first list (McDonald's 2, DOCN 4, Pfizer 4, Caterpillar 1). I would test it on those too.

## What does not change

- Code never changes the rating the agents reached.
- No new gates, prompts or confirmations.
- Default models and depth stay as they are. Runs use your ChatGPT plan.
- I do not read your portfolio file. All runs use the made-up portfolio.
- Nothing is merged, pushed or installed without your say, each time.

## How the whole thing is judged

- **Per company:** its four runs reach a rating, as above.
- **At the end:** a full 100-run pass on the second list, compared with its baseline. Rated runs must rise from 65. The views of companies that were already rated should not move more than identical re-runs do.
- **First list:** one date (25 runs) re-run to confirm nothing there broke.
- **What this will not show:** whether the new ratings are right. Coverage only gets a company to a view. Whether the view is right is the six-month re-read in February 2027.

## Decisions (all decided 2026-11-14 as recommended)

| # | Decision | Decided |
|---|---|---|
| C1 | Approve groups 1 and 2 | Yes. Nothing is loosened |
| C2 | Approve the group 3 rule as worded above | Yes, with the boundary. The alternative is to leave those 11 runs (and the first list's 11) stopped |
| C3 | Apply the group 3 rule to the first list's backlog as well | Yes. It is the same cause |
| C4 | Install after each group, or once at the end | Once at the end, after the full pass, unless a group 1 fix is something you want sooner |

Before any install you still get the list of which group 3 runs pass under the rule and which still stop.

## Estimates

- Build size: medium.
- Recommended model: Claude Fable 5.2 (`claude-fable-5-2`), medium effort. Reason: nine separate causes in filing-reading code, each small, but group 3 changes when a required check may be passed, where a plausible but wrong reading could let an unsupported run through.
- Wall-clock: 10 to 16 hours of active work. About 4 to 6 for group 1, 2 to 3 for group 2, 3 to 5 for group 3, and 3 for the closing runs. Assumes the causes are as the table says; a cause that turns out deeper adds time for that company only.
- Run cost: none in dollars. About 60 targeted runs plus 125 closing runs on your ChatGPT plan; its usage limits could slow the closing runs.
- Codex credits: not applicable.

## State at the time of writing

- Production `268ffcf3`. Staging and your launcher `1914d4e2`.
- Bench (`~/Worktrees/improvement-loop`): `106b681e`, scripts and records only beyond the installed version.
- Second-list baseline: label `s2base`. Record: `~/Worktrees/improvement-loop/docs/loop/ledger.md`.
