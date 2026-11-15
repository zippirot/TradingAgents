# TradingAgents: two small builds, Exxon and Booking

Written 2026-11-14. Status: BOTH APPROVED 2026-11-14 ("follow your recommendations for 1-3"): E1, E2, B1, B2 as recommended. Approval covers the build and its runs on the bench, not merge, push, install or promotion.

---

## Plan 1: Exxon, link a company to the registrant it replaced

### The outcome

Exxon can be analysed, on past dates and today. The same fix covers any company that reorganises under a new holding company.

### Why it stops today

On 1 July 2026 Exxon became a holding company. Its ticker now belongs to a new registrant whose first statements were filed in August 2026. Everything earlier is filed under the old registrant, which no longer has a ticker. The SEC's data gives no machine-readable link between the two, so the app sees a company with no history. Exxon stops on every past date, and on a run today it stops until the new registrant files its first annual report (about February 2027).

### What gets built

1. **A small hand-kept table** in the code: new registrant, old registrant, the date of the change, and the SEC filing that announced it. One row to start: Exxon.
2. **Reading across the link.** When a company has a row, figures and reports filed before the change date are read from the old registrant; everything after from the new one.
3. **A proof before the link is trusted.** The new registrant's first report repeats the old one's year-end figures as comparatives. The app checks that total assets and equity at that date are the same under both registrants. If they differ, the link is refused and the run stops as it does now.
4. **Said in the report:** one line stating that earlier figures were filed by the predecessor, naming it.

### What does not change

- No company without a row is affected.
- Nothing is estimated. Every figure is a filed one.
- The table is never filled in automatically. A new row is added by hand, with its source filing, and I tell you when one is added.

### How it is checked

- Failing tests first: the link is used when the proof holds; refused when the figures differ; a company with no row reads exactly as before.
- Exxon's four past-date runs and one run as of today.
- Full test suite. One date of the second list re-run to confirm nothing else moved.

### Decisions for you

| # | Decision | My recommendation |
|---|---|---|
| E1 | Keep the link in a hand-kept table | Yes. The alternative, reading the link out of the announcement's prose, is fragile |
| E2 | Require the year-end figures to match before the link is used | Yes |

### Estimate

- Build size: small.
- Recommended model: Claude Fable 5.2 (`claude-fable-5-2`), medium effort. Reason: little code, but it decides which filings count as a company's own, so the proof and its tests need care.
- Wall-clock: 2 to 4 hours of active work, including the runs.
- Run cost: none in dollars (about 30 runs on your ChatGPT plan). Codex credits: not applicable.

---

## Plan 2: Booking, per-share figures after a share split

### The outcome

A company that has split its shares gets a valuation against its price. Today Booking is rated Hold with no view on every date.

### Why there is no view today

Booking split its shares 25 for 1 in early 2026. Its latest annual earnings per share, 165.57, was filed before the split, on the old share count. The price, about 170, is on the new one. The app rightly refuses to set one against the other. The restated annual figure will not be filed until the next annual report, about February 2027.

### What gets built

1. **Detect the split from the filings themselves.** After a split a company files the same earlier quarter twice: once on the old share count and once restated. For Booking, the first quarter of 2025 is filed on both. The ratio between the two share counts is the split, and it has to agree with the split in the price record.
2. **Restate the earlier annual figures** by that ratio: earnings per share divided by it, share count multiplied by it. Net income is untouched, so the restated earnings per share still equals net income divided by shares.
3. **Label it.** The restated figure is marked as derived, names the two filed figures the ratio came from, and the report says the annual figure is restated for the split.
4. **Refuse when the proof is missing.** If the filings do not carry the same period on both bases, or the ratio disagrees with the price record, nothing is restated and the run reads as it does today.

### What does not change

- A company with no split is untouched.
- The ratio is never taken from the price record alone, and never assumed.
- Code still never changes the rating.

### Why this needs your approval

This is the first place the app would change a filed figure, not only read it. The change is arithmetic with a filed proof, but it is still an adjustment, which the last plan ruled out.

### How it is checked

- Failing tests first: Booking's real figures restate to the right values; a wrong or missing ratio restates nothing; a company with no split is unchanged.
- Booking's four past-date runs reach a view.
- Full test suite. One date of the second list re-run.

### Decisions for you

| # | Decision | My recommendation |
|---|---|---|
| B1 | Allow restating filed per-share figures for a split, only with the filed proof | Yes |
| B2 | Require the filed ratio to agree with the price record's split | Yes |

### Estimate

- Build size: small.
- Recommended model: Claude Fable 5.2 (`claude-fable-5-2`), medium effort. Reason: simple arithmetic, but it alters a figure the valuation rests on, so the proof and refusal cases matter more than the code.
- Wall-clock: 3 to 5 hours of active work, including the runs.
- Run cost: none in dollars (about 30 runs on your ChatGPT plan). Codex credits: not applicable.

---

## State at the time of writing

- Production `268ffcf3`. Staging and your launcher `42ba23ce`.
- Record: `~/Worktrees/improvement-loop/docs/loop/ledger.md`.
