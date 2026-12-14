# Loop ledger

Target: Investment Decision Quality. Evaluator skill version is recorded with every score; scores across versions
are not compared. Differences under 0.3 between runs of the same code are treated as noise.

## Scores (one row per evaluated run)

| cycle | date | company | run | code | Decision (holistic / weighted) | Research | Operational | D1 | D2 | D3 | D4 | D5 | D6 | D7 | caps | evaluator | run cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 2026-11-11 | DOCN | 46c345dc (Sell) | 2ff7a43c | 7.5 / 7.5 | 8.2 | 3 | 7.0 | 7.8 | 7.4 | 8.0 | 7.5 | 7.2 | 8.5 | CF3, CF6, CF10 | Claude helper, TAE-1.1-loop1 | 1.35 |
| 0 | 2026-11-11 | MSFT | 3d4741a9 (Underweight) | 2ff7a43c | 6.3 / 6.4 | 7.4 | 3 | 6.0 | 7.0 | 6.3 | 6.5 | 5.5 | 6.3 | 7.8 | CF3, CF4, CF6, CF10 | Claude helper, TAE-1.1-loop1 | 1.11 |
| 0 | 2026-11-11 | WMT | 7897e51f (Hold) | 2ff7a43c | 5.5 / 5.0 | 6.0 | 3 | 2.5 | 6.0 | 6.0 | 4.5 | 5.5 | 6.5 | 7.5 | CF1, CF3, CF6, CF10 | Claude helper, TAE-1.1-loop1 | 0.83 |
| 0 (second opinion) | 2026-11-11 | WMT | 7897e51f (Hold) | 2ff7a43c | 5.2 / 5.2 | 6.7 | 3 | 2.5 | 7.5 | 8.0 | 4.0 | 4.5 | 4.0 | 8.5 | CF1 and others, see evaluation.codex.md | Codex, user's skill TAE-1.1 (full; 956k input tokens of which 884k cached, 21k output, 12 minutes) | Codex allowance |
| skill check | 2026-11-11 | DOCN | saved 3f72250f (Underweight), older code | b-series | 7.5 / 7.5 | 8.2 | 3 | 6.8 | 7.8 | 7.6 | 7.5 | 7.3 | 8.0 | 8.5 | CF3, CF4, CF5, CF9, CF10 | Claude helper, TAE-1.1-loop1 | 0 |
| skill check | 2026-11-11 | MSFT | saved 5bc202c4 (Overweight), before the case fix | pre-2ff7a43c | 5.2 / 5.0 | 6.9 | 3 | 2.5 | 6.0 | 5.5 | 5.0 | 6.0 | 6.5 | 7.0 | CF1, CF4, CF5, CF6, CF7, CF10 | Claude helper, TAE-1.1-loop1 | 0 |

## Fixes (one row per fix)

| cycle | date | company | finding | type | target factor | estimated effect | fix commit | replay: outputs changed | paid run id | score before → after | verdict | cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

## Not worth it / not confirmed

| date | finding | why it was not built |
|---|---|---|

## Waiting for the user's decision

| date | item | why it needs a decision |
|---|---|---|

## Noise baseline (cycle 0, portfolio v2 with MSFT held; three independent runs each on 2ff7a43c; evaluator Claude helper TAE-1.1-loop1)

| company | ratings | Decision mean (spread) | Research mean | D1 | D2 | D3 | D4 | D5 | D6 | D7 |
|---|---|---|---|---|---|---|---|---|---|---|
| DOCN | Sell x3 | 7.33 (0.5) | 8.27 | 7.1 (0.7) | 7.8 (0.0) | 7.2 (0.8) | 7.6 (1.0) | 7.2 (0.7) | 6.93 (0.2) | 8.57 (0.2) |
| MSFT | Overweight x3 | 6.67 (0.4) | 7.47 | 6.37 (0.2) | 6.67 (0.5) | 6.5 (1.0) | 6.37 (1.0) | 6.97 (0.9) | 7.6 (1.2) | 7.77 (0.7) |
| WMT | Hold x3 | 5.5 (0.0) | 6.23 | 2.67 (0.5) | 6.4 (0.3) | 6.5 (0.0) | 5.5 (0.0) | 6.33 (1.5) | 6.5 (1.0) | 7.33 (0.5) |
| CAT (holdout, one run) | Sell | 6.7 | 7.0 | 6.0 | 7.0 | 6.8 | 7.5 | 7.5 | 6.5 | 7.8 |

Lines a change must beat (three-run means): Decision by more than 0.5; a single factor by more than 1.0 (1.5 for D5). Rating agreement is 3 of 3 everywhere, so stability starts at its ceiling; the goal is not to lose it. Cost of the ten runs: 11.74 dollars. Open question: MSFT rated Underweight in the one portfolio-v1 run (not held) and Overweight in all three v2 runs (held); not yet investigated.

## State

2026-11-11: baseline (cycle 0) complete, 3.30 dollars spent. The user put cycle 1 ON HOLD while they finish the loop's design; do not start a fix or a paid run until they say so. Loop runs use a made-up portfolio with none of the three stocks held, so ratings are not comparable with the user's own runs.

Codex check (2026-11-11): works from this Mac with `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex exec -s read-only --skip-git-repo-check -o OUT "/evaluate-tradingagents-report PATH"` run from `~/Documents/ChatGPT/Tauric` (the user's skill lives in `.agents/skills` there). Its record uses different key names from the helper's (`C_decision_quality_rubric.D1.score`, `section_18_machine_readable_record`). On WMT the two evaluators agree on Decision (5.2 vs 5.5) and on D1 (2.5 both) but differ by up to 2.5 on D3 and D6 and by 0.7 on Research.

## Cycle 1 (APPROVED by the user 2026-11-11; diagnosis done, nothing built yet)

Target: D1 on WMT (2.67, no valuation). User's direction: keep DOCN-level accuracy, but handle what other companies file differently; three input levels (verified / corroborated / unverified) approved in principle.

Diagnosis (reproduced in saved state `~/.tradingagents/loop/logs-n1/WMT/...`): WMT passes all seven required source checks. The only blocker is "Common Shares Outstanding": value None. Walmart tags no balance-date share count; it gives only the cover count (7,933,746,241, dated late August, after the 2026-07-31 balance date). `face_liabilities._filed_shares` refuses a cover count dated after the balance date by design. So the fix needs NO vendor fallback: the figure is filed.

Planned fix (not started): in `_filed_shares`, last resort = cover count `dei:EntityCommonStockSharesOutstanding` dated after the balance date (within about 120 days, not after as_of), accepted only if within about 2% of the quarter's filed weighted-average basic shares (WMT: 7,954M vs 7,934M, 0.3%). Emit an input fact "Cover Shares Outstanding" at its true date plus a derived "Common Shares Outstanding" at the balance date with a new formula id (pattern: `derive_shares_outstanding` / `shares_issued_less_treasury_v1` in `dataflows/financial_evidence.py`); add the formula to `evidence_validation.validate_calculation_lineage` (line ~144) and to `counted` in `valuation_cases.py:867`; print a plain label in the case assumptions. Failing test first (see `tests/test_face_liabilities.py:325`). Then: replay (DOCN/MSFT must not change), offline 31-company count of companies with a share count, three WMT runs, must beat 0.5.
Also open: MSFT Underweight (not held) vs Overweight x3 (held) not investigated.

MSFT held-versus-not-held question, RESOLVED 2026-11-11 (free check on saved states): not caused by holdings. The single portfolio-v1 run priced MSFT at the 2026-11-10 close (533.16) because the 11-11 bar was not yet posted; the three v2 runs used the 11-11 close (521.13), and their cases used multiples of 11 against 10.5. Rule for the loop from now on: every run uses `--date 2026-11-11` so price and filings are the same in every cycle. Left as an observation, not a target: a 2.3% lower price plus a slightly higher multiple moved MSFT two notches (Underweight to Overweight) in one comparison.

## Cycle 1 result (WMT, three runs on 6e1f35d4; fixes b4faf29d cover share count, the derived-count brief fix, 6e1f35d4 mistyped reference)

| | baseline (3 runs) | cycle 1 (3 runs) |
|---|---|---|
| Rating | Hold x3 | Sell x3 |
| Reached a decision | 3 of 3 | 3 of 3 (an interim batch had 1 of 3 stop at REVIEW on a mistyped reference; fixed) |
| Valuation cases priced | 0 of 3 | 3 of 3 |
| Decision | 5.5, 5.5, 5.5 | 6.3, 6.4, 6.2 (mean 6.3, +0.8, beats the 0.5 line) |
| Research | 6.2, 6.0, 6.5 | 6.8, 6.8, 6.7 |

Verdict: mattered. Cost of cycle 1 paid runs: about 8.5 dollars (nine WMT runs; the first three were run before the second fix and were wasted: rule added, one run before three).
Fix 4 (ecd7ee3a, action reading agrees with the holding) is built and tested but not yet in a paid run.
Offline coverage 2026-11-11: 15 of 31 stored companies pass all seven source checks (16 blocked: equity_movement 8, obligation_perimeter 7, cash_flow_perimeter 3, core_statements 1, balance_sheet 1, disclosure_coverage 1).
User decisions 2026-11-11: build an earnings-based valuation for mature companies (approved); run remaining cycles unattended (approved, after the 16-blocked question is settled). New loop rules: one run before three; track "reached a decision"; track offline coverage count.

## Aperture program (APPROVED by the user 2026-11-11: "yes to both, include step 3, complete all the work")

Work in this order, each with a failing test first, the offline 31-company coverage count before and after, replay of saved runs (DOCN and MSFT must not change), then one live run before three:
1. Equity-movement check becomes a warning that lowers stated confidence, not a stop (unblocks LLY, AMD, ABBV, TXN; needed with step 2 for KO, PG, GE, COST).
2. Teach the readers: cash under other tags (CVX, PG, GE); debt-like face lines (TSLA, KO); company-specific financing lines (INTC, NVDA, AMZN); net income tag (AVGO).
3. Labelled outside-data fallback, capped (revenue always verified; at most one of shares, cash, debt unverified; any number corroborated), for what is left (TSLA rounding, COST document limit, AMAT, TMO).
4. Earnings-based valuation for mature profitable companies (approved separately).
5. Fresh-company test: a new set of companies never used for tuning, offline, to claim general coverage.
6. Loop rules added (one run before three; track reached-a-decision; track coverage), then remaining cycles unattended.
Nothing is merged, pushed or installed without the user's explicit approval.

### Aperture progress, 2026-11-11 late (all committed locally; suite 4,763 passing; 27 saved runs replay unchanged)

Offline coverage ("open" = no required source check stops the run): 15 -> 27 of 31. All seven checks passed: 15 -> 20.
Done: step 1 (equity check advisory when unavailable); step 2: cash from the filer's own current-assets cash line (CVX, PG, GE), debt lines (KO NotesAndLoansPayable, CVX LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities, TSLA own DebtAndFinanceLeases lines), own financing lines read as equipment principal (INTC, NVDA, AMZN), profit as parent income when no noncontrolling interest (AVGO).
Still blocked (4): TSLA balance_sheet "nonzero residual cannot be assessed without source rounding precision"; COST disclosure_coverage (filing count limit 6 / document count limit); AMAT borrowings not on a separate line (within other liabilities); TMO filed liabilities sum differs from total liabilities.
Next: step 3 for these four; step 4 earnings-based valuation; step 5 fresh-company test (the 31 are now tuned on); step 6 loop rules; live check of one opened company (one run before three); fix 4 (action reading) still not in a paid run.

### Aperture progress, 2026-11-11 night (committed; suite 4,766 passing)

Offline coverage on the 31 tuned companies: open 30 of 31 (was 15); all seven checks 23 (was 15).
Added since the last note: TSLA (one temporary-equity balance under two tags counted once), AMAT (borrowings from a complete filed list stand over overlapping tags), TMO (a filed list closes on a derived total within rounding: 3 units and at most 0.005%).
Still blocked: COST only. disclosure_coverage: "Filing count limit 6 reached" and "Document count limit reached" (Costco files many current reports). The selection already keeps statements, non-reliance notices, the latest earnings and the latest financing report; what is dropped is older general 8-Ks, and some exhibits. Making those two notices warnings is a change to a deliberate rule ("omitted filings/exhibits remain critical"); not done, recommended to the user.
Step 3 (outside-data fallback): NOT built. All four failure modes closed by reading the filings, and the one remaining block is not a missing figure, so there is nothing for a fallback to supply on these companies. Decide after the fresh-company test shows what is actually missing.
Step 5 running: fresh cohort of 20 never-tuned companies captured to ~/.tradingagents/private/fresh-cohort-20261111 (XOM, UNH, V, PEP, MCD, NKE, DIS, VZ, BA, HON, UPS, LOW, SBUX, ADBE, CRM, NFLX, QCOM, IBM, PFE, DE); result in capture.json there.
Not yet done: live run of a newly opened company (one before three); step 4 earnings-based valuation; step 6 loop rules; fix 4 (action reading) in a paid run.

### Fresh-company test, 2026-11-11 night (committed; suite 4,769 passing)

20 companies never used for tuning (XOM, UNH, V, PEP, MCD, NKE, DIS, VZ, BA, HON, UPS, LOW, SBUX, ADBE, CRM, NFLX, QCOM, IBM, PFE, DE), store ~/.tradingagents/private/fresh-cohort-20261111.
Out of the box: open 16 of 20 (80%), all seven checks 9. That is the honest general-coverage figure.
After two fixes found there: open 18 of 20, all seven 10. DE: us-gaap:SecuredDebt / UnsecuredDebt classified as borrowings. PEP: a borrowing-detail tag stated in several currencies at one date gives nothing instead of stopping the read (core figures still stop it). Also added: older SEC submissions archives are read when the recent list has no 10-K (built for XOM; not the cause there).
Still blocked: XOM (registrant CIK 0002115436 has only 42 filings since 2026-07-01 and no 10-K: a new registrant; correct to stop); IBM (financing arm: filed liability lines and financing lines do not add up; three checks).
Tuned set unchanged: 30 of 31 (COST).

### 2026-11-11 late night

Costco opened (3b8b61f6): tuned set 31 of 31. Live check (one run before three): CVX, blocked this afternoon, reached a valued decision live: Sell, Base 206.1 / Downside 141.2 vs close 213.27, evidence "limited", cash read from cvx:CashAndCashEquivalentsExcludingTimeDeposits; fix 4's reading line appears as intended. Run folder ~/.tradingagents/loop/logs-live-cvx.
User 2026-11-11: do the remaining work and apply my recommendations (Costco warning: done; outside-data fallback: skipped, nothing needs it).
Earnings case: plan in docs/loop/earnings-case-plan.md. Task 1 (model and pricing) built and tested. Tasks 2 to 5 open.

### Cycle 2: earnings-based valuation (built 2026-11-11 night; suite 4,779 passing; saved runs replay unchanged)

Commits: task 1 model and pricing; task 2 weighable in the valuation step, mixed methods refused; tasks 3 and 4 manager weighing, printing, analyst prompt; split check and price comparison.
One run before three (WMT, ~/.tradingagents/loop/logs-e1, 1.00 dollar): the analyst chose earnings cases unprompted by anything but the new instructions: Base 2.95 x 38 = 112.10, Downside 2.60 x 30 = 78.00, Upside 3.20 x 42 = 134.40, close 125.66; weighted value 106.33 printed; rating Underweight. Defect found in that run: "No comparable completed close is available" (the case was anchored to the earnings year end, before the price coverage starts). Fixed and proven by replaying the same saved run: all three cases now compare with the 125.67 close.
Paid check running: three runs each of WMT, CAT, DOCN, MSFT (tags e2a, e2b, e2c). CAT is the holdout: these three runs are its end reading and must not be used to adjust anything.
Open note: prior-case comparison and own-history placement do not yet cover earnings cases (they say nothing rather than something wrong).

### Cycle 2 result: earnings-based valuation (scored 2026-11-12; evaluator Claude helper TAE-1.1-loop1)

| company | method chosen | ratings | reached a decision | Decision before | Decision after (3 runs) | D1 before -> after |
|---|---|---|---|---|---|---|
| WMT | earnings | Underweight, Sell, Sell | 3 of 3 | 6.3 (cycle 1) | 6.23 (5.6, 6.5, 6.6) | 5.17 -> 5.53 |
| MSFT | earnings | Overweight x2, Underweight | 3 of 3 | 6.67 (baseline) | 6.83 | 6.37 -> 6.7 |
| DOCN | revenue (unchanged) | Sell x2 scored (third evaluation pending) | 2 of 2 | 7.33 (baseline) | 7.7 | 7.1 -> 7.6 |
| CAT (holdout, end reading) | earnings | Underweight x3 | 3 of 3 | 6.7 (one run) | 5.8 | 6.0 -> 6.0 |

Verdict against the keep rule: NO MEASURED GAIN. No company moved by more than the 0.5 line upward; the holdout fell 0.9 (its baseline was one run); rating agreement fell from 3 of 3 to 2 of 3 on WMT and MSFT. The "wrong method for the company" finding is gone. Not reverted: left for the user's decision (recommendation: keep, because valuing a mature retailer on revenue was the wrong tool and the score is now held down by other things).
What now holds Decision down, seen across companies in these runs:
1. A negative rating on a stock not held becomes an opening purchase (Underweight = half the standard weight) with a negative modelled return and no stated override: CF3 and CF6 on almost every report. CAT's fall is this: at baseline it rated Sell (no purchase), now Underweight (buy). Needs the user's decision on what a rating means for an unheld stock.
2. The target weight is not tested against the accepted downside case: CF5 on CAT and MSFT ("exceeds the loss budget in the downside case while the report says inside the budget").
3. Earnings-case inputs are not anchored: forecast EPS not reconciled with filed year-to-date earnings or the vendor range printed in the same report; multiples not compared with the trailing multiple. The "what the price implies" line (4c781db9) was added after these runs and is not in them.
4. Case period ends 81 days out for WMT (fiscal year end) against a six-month horizon: CF9.
Cost of cycle 2: about 18.5 dollars (one WMT, twelve of which nine crashed on a printing bug introduced after the one-run check, then one WMT and eight reruns). Lesson recorded: after any change, however small, replay the saved run through the WHOLE report path (prepare and render), not only the step that changed, before paying for a batch.
Total paid spend to date: about 43 dollars.

DOCN third cycle-2 evaluation (e2c): Decision 7.1, Research 7.9. DOCN after: 7.7, 7.7, 7.1, mean 7.5 against the 7.33 baseline (+0.17, inside noise); ratings Sell x3; reached a decision 3 of 3.

## User decisions 2026-11-12 ("Yes yes yes")

1. Earnings method: KEEP.
2. For a stock not held, Underweight or Sell means do not buy: YES. Built as "a rating below Hold never opens or enlarges a position" (f0b4b8c8 and the commit after it): unheld Underweight prints "no purchase"; a holding smaller than the Underweight weight is not added to; a Trader Sell with nothing held reads as no purchase; the agents are told the rule in the portfolio block and the Trader prompt. The portfolio review already read an unheld negative rating as "No action", so the two now agree.
3. Remaining loop cycles unattended: YES.

## Cycles 3 and 4 (one paid batch, attribution by company)

- Item 1 (no purchase under a negative rating) is measured on the unheld companies: WMT and DOCN.
- Item 2 (the rating's size tested against the lowest accepted case and the loss budget; the manager asked once to answer an OUTSIDE result) is measured on the held company: MSFT.
- The two do not touch the same reports, so one batch of nine runs measures both and saves nine runs and nine evaluations. Owner's change to the approved "three cycles": two measured batches instead of three (this one, then earnings-case anchors with CAT's end reading).
- Free checks before paying: suite; 18 saved cycle-2 reports re-rendered offline through the whole report path (all render; unheld Underweight shows "no purchase"; held MSFT unchanged).

### Cycles 3 and 4 result (scored 2026-11-12; nine runs k3a/k3b/k3c on f0b4b8c8..downside-size commit; evaluator Claude helper TAE-1.1-loop1)

| company | ratings | reached a decision | Decision before (cycle 2) | Decision after (3 runs) | D1 after | what it measures |
|---|---|---|---|---|---|---|
| WMT | Underweight x3 | 3 of 3 | 6.23 | 6.43 (6.5, 6.3, 6.5) | 5.33 | item 1, no purchase |
| DOCN | Underweight x3 (was Sell x3) | 3 of 3 | 7.5 | 7.6 (7.6, 7.5, 7.7) | 7.27 | item 1, no purchase |
| MSFT | Underweight x2, Hold (was Overweight x2, Underweight) | 3 of 3 | 6.83 | 6.73 (7.0, 6.7, 6.5) | 6.43 | item 2, size against the downside case |

Verdict against the keep rule: KEEP both, on the second leg of the rule (a code-checkable wrong result removed), not on the score. No company moved by more than the 0.5 line. What changed in the findings: CF3 (contradictory logic) triggered on 0 of 9 reports and CF5 (portfolio risk mismatch) on 0 of 9; CF6 once, mitigated. In cycle 2 these were on almost every report. Spread between runs narrowed (WMT 5.6 to 6.6 became 6.3 to 6.5).
Things to know:
- The size check changed a rating once: MSFT k3c, Research Manager Overweight, Portfolio Manager Hold after being told the Overweight size broke the loss budget in its own downside case. That is the rating bending to the position limit; it bears on the parked decision "split stock view from position action".
- MSFT's direction is not stable between batches (baseline Underweight; cycle 2 Overweight x2; now Underweight x2 and Hold), with the same close.
- CONFOUND: these nine runs had no vendor estimates. The fixed run date 2026-11-11 became a past date on 2026-11-12, and the vendor reader correctly refuses a past date without a retained snapshot. The cycle-2 reports had the vendor table; these did not. Remaining runs use `--date 2026-11-12` (the last completed close is still 2026-11-11 until that day's close).
- What holds Decision down now, named as the biggest weakness in 8 of 9 evaluations: the valuation inputs. Multiples have no own-history or peer reference; case weights are asserted and equal weights flip the answer; EPS is not built up or tested against the quarter already filed; WMT's 81-day case window is annualised to "-52% a year" (CF9 on 3 of 3).
Cost: nine runs, about 9 dollars. Total paid spend to date: about 52 dollars.

## Cycle 5 (last batch): the valuation-input package for earnings cases

Built before paying, each with a test first:
1. Earnings anchor (done): each earnings case states its forecast against the filed prior year, the filed quarters of the forecast period, and the vendor range when retrieved.
2. A case period much shorter than a year is not annualised (to build).
3. Own-history price-to-earnings reference for earnings cases (to build if it can be stated safely across splits).

### Cycle 5 result: valuation-input package for earnings cases (scored 2026-11-12; runs f5a/f5b/f5c dated 2026-11-12 on the 2026-11-11 close; evaluator Claude helper TAE-1.1-loop1)

Built (each with a failing test first): earnings anchor (forecast against the filed year, the filed quarters and the vendor range); a case period under half a year states its own return before the yearly figure; own price-to-earnings points from fiscal year ends, with each case multiple placed against them; analyst prompt asks for both comparisons in the rationales.

| company | ratings | Decision before (cycles 3-4) | Decision after (3 runs) | D1 before -> after | reading |
|---|---|---|---|---|---|
| WMT | Underweight x3 | 6.43 | 6.90 (6.8, 6.9, 7.0) | 5.33 -> 6.27 | measured gain: +0.47 on the mean, every run above every earlier run; D1 +0.94 |
| MSFT | Underweight x2, Hold | 6.73 | 6.73 (6.6, 6.8, 6.8) | 6.43 -> 6.77 | no change in Decision; D1 up inside noise |
| CAT (holdout, second end reading) | Underweight x3 | 5.8 (cycle 2); 6.7 (one baseline run) | 6.50 (6.8, 6.3, 6.4) | 6.0 -> 5.67 | recovered the cycle-2 fall (the no-purchase rule); not above its baseline |
| DOCN (guard; revenue cases, package does not apply) | Underweight x3 | 7.60 | 7.27 (7.0, 7.7, 7.1) | 7.27 -> about 6.9 | down 0.33, inside the 0.5 line; Research 8.07 -> 7.77, at the 0.3 guardrail |

Verdict: KEEP. WMT is the loop's one measured Decision gain from a build (with cycle 1). MSFT flat. DOCN's weaknesses in these runs are the asserted scenario weights and, in one run, the analyst pricing a 2026 period 50 days out; neither comes from this package, but DOCN has not improved in the loop and its guard reading is at the edge.
Where each company ended against its noise baseline: WMT 5.5 -> 6.9 (+1.4); MSFT 6.67 -> 6.73 (flat); DOCN 7.33 -> 7.27 (flat); CAT 6.7 (one run) -> 6.5 (flat).
Still open, by evidence in these evaluations:
1. Scenario weights are asserted and equal weights flip the answer (named on DOCN, MSFT, WMT). Type 3 (what the manager is told) and a product question: should code require a stated basis for weights or show the rating at equal weights as the default?
2. Case period: analysts still choose periods far shorter than the six-month horizon (WMT fiscal year end 81 days out: CF9 on 3 of 3; DOCN once at 50 days). The short-period line states it; nothing yet makes the analyst price the next year.
3. The size check's figures are withheld from the published record when the manager repeats them, so a reader cannot see why the manager overrode the research rating (MSFT f5c, CF3). The Hold size is tested at 5.0% while 5.2% is held (same report, CF2/CF5).
4. Earnings cases are EPS times a multiple with "funding unassessed" (CF4 on every MSFT report): no built-up earnings bridge.
5. MSFT's direction is unstable between batches (Overweight, Underweight, Hold on the same close).
Cost of cycle 5: 12 runs, about 12 dollars. Total paid spend for the loop: about 64 dollars of the 250 allowed.
Not done: the full Codex check at the end (the plan's second opinion).

## After the loop (user's "yes to both", 2026-11-12)

- Codex second opinion at the end (full, WMT f5c): Decision 7.3 against the Claude helper's 7.0 on the same report, Research 7.1 against 7.0. Inside the 0.5 line: the two evaluators agree.
- Scenario weights need a stated basis: when equal weights would put the accepted cases on the other side of the close, the manager is asked once for `weight_basis` and the card prints it, or says none was given. Boundary: nothing is asked where equal weights agree with the manager's. It would have fired on 5 of the 12 cycle-5 reports. One paid MSFT check (w6a): the manager gave a case-by-case basis. Not scored in a three-run batch.
- Merge to staging and launcher install approved by the user.

## After the loop, continued (2026-11-12; user: "execute your recommendations ... as if this was your codebase")

### Case period reaches the horizon (8f2998f4) - KEEP
Analyst is told the earliest acceptable period end (run date plus the horizon) and to price the following fiscal year when the current one ends sooner; code notes any case that still ends short. Nine runs p6a/b/c: no case ended short (WMT priced the year to 2028-01-31; its return read -9.8% a year, not -61%).
| company | Decision before | after (3 runs) |
|---|---|---|
| WMT | 6.90 | 7.07 (7.0, 7.0, 7.2) |
| DOCN | 7.27 | 7.37 (7.3, 6.9, 7.9) |
| MSFT | 6.73 | 5.93 (6.2, 5.3, 6.3): caused by the size check below, not by this change |

### DEFECT FOUND AND FIXED: the size check bent the rating (introduced in cycle 4, merged in 005215b8, fixed in 70f49644, installed as 820598eb)
`size_feedback` asked the manager to answer when the rating's size broke the loss budget in the lowest accepted case. In p6a/b/c all three MSFT runs rated Underweight for that reason alone ("Even the 5.0% standard allocation exceeds that limit, so the available 2.5% Underweight is the appropriate discrete size"), once against an Overweight research view; the evaluator scored that report 5.3 (CF3). Earlier single cases (k3c, f5c) were the same thing. Fix: the test is printed by code and never sent back; the printed line says the rating is not changed by it. Confirmed on three paid MSFT runs (q7a/b/c): no rating cited the budget. Lesson: a correction sent back to the manager with "or revise the rating" will be answered by revising the rating. Send back only what should change the rating.
Also lesson: the cycle-4 batch was scored at "no change" for MSFT with one Hold in three; the mechanism was visible then (ledger noted "the rating bending to the position limit") and I kept it. A noted side effect on what a rating means should have blocked the keep.

### Diagnosis: why MSFT's rating flips (free, thirteen saved runs on one close)
Weighted value today within -4.6% to +5.3% of the close in every run. Rating follows the sign of the yearly return against the 9.88% required return: 14% to 20% Overweight; 2% to 6% Underweight; 9% and 13% Hold. Base inputs stable since the anchor (20.00 x 28); the spread comes from the downside and upside cases and the weights. Not a case for the earnings model.

### Inside 10 percent the cases support Hold; a Hold with nothing held opens no position (owner's decision under the user's delegation; reversible)
Inside the band code already calls "near the close", any rating other than Hold owes a reason from outside the cases, on either side; the manager is told before deciding and asked once after. A Hold on an unheld stock prints "no purchase" (the portfolio review already read it as "No action"); only Buy or Overweight opens a position. On the twelve latest saved runs the rule would have asked on 7 (all MSFT, one DOCN).

### Result: the soft Hold rule did NOT work and was removed (2026-11-12)
Three paid MSFT runs (h8a/b/c) with the rule: Overweight (+4.5% against the close, reason given: growth and margins), Hold (+1.4%), Underweight (-2.2%, reason given). The manager states a reason and keeps its rating; a soft ask does not steady it. Removed the same day (one strike, clear mechanism). Kept: a Hold with nothing held opens no position (agrees with the portfolio review's "No action").
Open for the user: inside the 10 percent band, should CODE set the published rating to Hold? That is the only version that would steady MSFT, and it makes the rating a function of the scenario arithmetic there. DOCN (h8, unscored): Underweight x3, weighted value today 11% to 24% below the close; unaffected.
Total paid spend to date: about 90 dollars.

### Carry-forward test for earnings cases (2026-11-12; four paid MSFT follow-up runs that kept their history)
Before the fix (local commit "Earnings cases are carried to the next run like revenue cases") the carry-forward selected revenue cases only, so MSFT, WMT and CAT re-derived every input each run.
Result: every follow-up reproduced its predecessor's three cases and the manager's weights exactly (weighted value today identical to the cent: 544.82, 528.52, 509.49). Ratings: Overweight -> Overweight; Underweight -> Underweight; Hold -> Underweight, Underweight on identical numbers (+1.4% against the close, +12.3% a year against a required 9.88%; the Research Manager said Underweight and the manager kept it "as a portfolio risk judgment").
Reading: the numbers are now steady in normal use; what still moves is the judgment call when the stock is valued at about its price. That is the case the "Hold (on the line)" label is for. The loop's fresh-start runs overstated the flipping in the numbers.
Total paid spend to date: about 96 dollars.

### Hold (on the line) (user decision 2026-11-12: "execute this")
Trigger, from the report's own weight arithmetic and never a fixed percentage of the price: equal weights put the accepted cases on the other side of the close, or the highest case's weight needs to move by no more than 10 points (the spread measured between runs) for the weighted value today to equal the close. Then the published rating is Hold, set by code; the manager's own rating is recorded as the lean (asked once, as an instruction, not a choice); the holding is left as it is; the report says so beside the rating and on the scenario card, with the manager's words on what would move it.
Free check on 37 saved runs: MSFT on the line in 12 of 16, WMT 0 of 6, DOCN 2 of 9, CAT 2 of 3.
Paid check, three MSFT follow-up runs with history (h8a/b/c): +1.4% and -2.2% against the close -> Hold (on the line), lean Underweight both, executive summary rewritten for holding; +4.5% -> Overweight, off the line (no reweighting of its cases reaches the close), the same rating as its two predecessors. With carry-forward each history now repeats its own answer.
Also installed earlier today: earnings cases carried forward (fc60981e).
Known limit: two fresh starts can still land on different sides (one on the line, one not). The label steadies a history; it does not make fresh starts agree.
Total paid spend to date: about 99 dollars.

### MSFT scored after the day's changes: 5.6 average, DOWN from 6.7 (three follow-up runs h8a/b/c; reports made just before the final wording fix)
| run | rating | Decision | biggest weakness named |
|---|---|---|---|
| h8a | Overweight (off the line) | 5.6 | the printed size test: 6.2% loses 1.31% against a 1.00% budget in the report's own downside case, the case allows 4.8%, 5.2% is already held, and nothing in the report acts on it |
| h8b | Hold (on the line), lean Underweight | 5.9 | see evaluation; CF3 and CF5 again |
| h8c | Hold (on the line), lean Underweight | 5.4 | code-set Hold overrides a chain that all leaned Underweight; rating changed from the prior run on identical inputs (the rule arrived between the two runs: one-off); position left outside the loss budget |
Reading (two strikes on MSFT: 5.9 with the size check sent back, 5.6 with it printed only): the size-against-downside line is the common factor. Printed and unanswered it reads as an unresolved breach on every held stock whose downside case exceeds budget / weight; sent back, it bends the rating. The only consistent resolution is that the loss budget sets the SIZE: the parked risk-based-sizing decision. Partly an artefact of the loop's made-up portfolio (5% standard weight with a 1% loss budget fails any stock with a downside case worse than 20%).
The on-the-line label is not shown to help or hurt by these three: its two reports scored 5.9 and 5.4, the untouched one 5.6. STOP building on MSFT until the user decides the sizing question.
Total paid spend to date: about 99 dollars.

### "Hold (on the line)" REMOVED (2026-11-12, same day it was installed)
The user's own DOCN run on the launcher (their real portfolio: DOCN about 39% of it, 15% loss budget) published Hold while the Research Manager said Underweight, the Trader Sell and all three risk analysts reduce; their evaluator scored the decision 5.0 against 8.1 to 8.5 on the three runs before. Cause: the code-set Hold. I had tested it only on a 5% position in the made-up portfolio.
Lessons: (1) the launcher is what the user decides with; nothing goes there on single confirming runs; (2) the loop needed a test portfolio with a large position over its loss limit, now `docs/loop/portfolio.concentrated.json` (select with LOOP_PORTFOLIO); (3) code must not override the chain's rating.

### Clean comparison (fresh runs, 2026-11-12): today's code against a copy with the label and the printed size line switched off
| company, portfolio | today's code | stripped copy |
|---|---|---|
| MSFT, standard made-up portfolio | 6.43 (6.1, 6.6, 6.6) | 6.23 (6.3, 6.2, 6.2) |
| DOCN, concentrated portfolio | 7.5 (one run; label did not trigger at -14.1%) | 7.17 (7.4, 7.1, 7.0); Underweight x3, Research Manager Underweight x3 |
Reading: on fresh runs neither suspect moves MSFT (inside noise); the 5.6 reported earlier came from follow-up runs that continued a history, not from the code. MSFT sits 0.3 to 0.5 under its end-of-loop 6.73, at the edge of noise. The printed size line is neutral on score and is kept; the label is removed because of the real failure above, not because of these scores.
Open: follow-up runs (the way the user really runs) score lower than fresh runs on MSFT (5.4 to 5.9 against 6.1 to 6.6); evaluators name carried cases shown as "accepted", "unusable" and "not adopted" at once. Not yet diagnosed.
Total paid spend to date: about 109 dollars.

### Rollback confirmed on the user's real DOCN run (2026-11-12, launcher at 8072ae71)
Published Underweight, matching the Research Manager, the Trader and the risk analysts. The user's evaluator: decision 8.1 (5.0 with the override; 8.1 to 8.5 on the three runs before), research 9.2. It names as the remaining weakness that the downside case runs out of cash with no funding modelled (the loop's item on DOCN financing). Visible defect to fix on the bench: the Trader's code-written sentence "opening one where none is held; it is not an exit" printed for a held position.

### Bench batch validated on both portfolios (2026-11-12; follow-up runs, three each)
Changes: the Trader's reading no longer speaks of opening a position that is held; a case ending short of cash states the shortfall, the share sale it is equivalent to and what filed investments would cover (no value change; replayed on the user's real DOCN run: 11.1M, 197,952 shares, investments cover it 16 times); the comparison with the last decision reads earnings cases (they were all printed "unusable").
| company, portfolio | before | after (3 follow-up runs) |
|---|---|---|
| MSFT, standard | follow-ups 5.63 (5.6, 5.9, 5.4); same histories fresh 6.23 | 6.70 (6.8, 6.5, 6.8); Underweight x3, each holding its predecessor's rating; 0 "unusable" lines |
| DOCN, concentrated | 7.17 fresh | 7.17 (7.0, 7.3, 7.2); Underweight x3; the wrong Trader sentence gone |
Verdict: KEEP. MSFT follow-ups +1.07 against the earlier follow-ups (which also carried the Hold label on two of three, so not all of the gain is this fix) and level with the end-of-loop 6.73. DOCN unchanged. No loop DOCN run ended short of cash, so the shortfall line is proven by replay only.
Total paid spend to date: about 121 dollars.

## Wider mix, first pass (2026-11-12; user: "go on the default mix")
Six companies of different kinds, none seen before; private store `~/.tradingagents/private/wide-mix-20261112/store`; free offline source checks, then one paid run where open.
| company | kind | open offline | what stops it | reading |
|---|---|---|---|---|
| SNOW | unprofitable growth software | yes, 7 of 7 | - | paid run w13a reached Underweight, but the analyst submitted NO valuation cases ("the capital structure needs updating": notes issued after the balance date), so the rating is opinion only. Not yet scored |
| COP | oil and gas | no | cash spending: no capital-expenditure line under the two tags read (it files its own line) | reading gap, same family as earlier own-line fixes |
| NEE | utility | no | revenue filed as RegulatedAndUnregulatedOperatingRevenue; no capex under the tags read; latest primary filing not matched | reading gaps |
| PLD | property (REIT) | no | spending filed as real-estate acquisition and development; equity and financing reconciliations do not close; latest primary filing not matched | reading gaps; valuation method (funds from operations) is a separate question |
| PGR | insurer | no | unrestricted cash not established (only the cash-including-restricted tag) | financial company: net debt is not the right frame |
| JPM | bank | no | revenue filed as RevenuesNetOfInterestExpense; cash as CashAndDueFromBanks; no capex | financial company: needs its own path |
Reading: 1 of 6 open. The 80 to 90 percent figure held for industrial, technology and consumer filers only. Two groups: reading gaps the present model can absorb (COP, NEE, PLD), and financial companies that need a path without net debt or revenue multiples (JPM, PGR). New failure kind: a company that passes every source check and still gets no valuation because the analyst declines to submit cases (SNOW).
Installed state: staging 9cfd8033 (bench batch), CI green; launcher still at 8072ae71 because a session was open on it.
Total paid spend to date: about 122 dollars.

## Banks and insurers: their own path (user decision 2026-11-12: "yes build it"; bench only, NOT installed)
Built, tests first: a company is recognised as a bank or an insurer from its own filing tags (revenue net of interest expense, deposits; premiums earned, claims liability). For it the obligation and cash-spending checks lower the status when unavailable and no longer stop the run (a failure still does; every other check stays required); bank revenue is read from RevenuesNetOfInterestExpense; the analyst is told to use earnings cases.
Free checks: JPM 5 of 7 and PGR 6 of 7 passing, both now open. The 51 earlier companies are unchanged (31 of 31 and 18 of 20 open); only UNH is recognised as an insurer, correctly, and it passed every check already.
Paid, one run each (standard made-up portfolio):
- JPM x14a: Underweight, three earnings cases priced (base 25.50 x 15). Evaluator: Decision 6.3, Research 6.6. Biggest weakness: the hurdle is anchored on fiscal 2025 EPS while nine-month 2026 EPS is in the evidence; no build from bank drivers, no book-value or return-on-equity cross-check; peer reference unsuited to banks. Credited: net debt and free cash flow explicitly not used; the unheld Sell read as no purchase.
- PGR x14a: stopped at REVIEW, cause unrelated to the path: the claim model allowed a 160-character metric name and the analyst had copied the code's own 190-character fact label. Fixed (limit 400); the saved answer then passes offline. PGR x14b: Underweight, three earnings cases priced (base 16.20 x 12). Not yet scored.
Not done: three runs on both portfolios (the install rule); a book-value or return-on-equity reference for financial companies; bank-suited peers.
Other wider-mix items still open: reading gaps on COP, NEE, PLD; SNOW's analyst submitting no cases.
Total paid spend to date: about 125 dollars.

## Aperture loop, lean version (APPROVED by the user 2026-11-12: "anything, go"; plan `~/Claude/2026-11-12-tradingagents-aperture-loop-plan.md`)
The eight: DOCN, MSFT, WMT, CAT, CVX, JPM, PGR, UNH. No survey (the user's list is "anything" and eight kinds work).
Step 4, confirmation runs on bench head (all reached a valued decision, three priced scenarios each):
| company | portfolio | ratings | Decision (3 runs) |
|---|---|---|---|
| JPM | standard | Underweight, Hold, Underweight | 6.57 (6.3, 6.9, 6.5) |
| JPM | bank as the large position (about 39%, 15% loss budget) | Underweight x3 | 6.70 (6.6, 6.6, 6.9); no CF3 or CF5 |
| PGR | standard | Underweight x3 | 6.87 (7.0, 6.6, 7.0) |
| UNH | standard | Underweight (one run, not scored) | - |
| CVX | standard | Underweight (one run, not scored) | - |
Bank and insurer path verdict: passes the install rule (three runs, both kinds of portfolio); scores sit in the same range as MSFT (6.2 to 6.7) and WMT (7.1).
OBSERVATION for the quality loop: of the eight companies' latest runs, every one rates Underweight except one JPM Hold. A tool that gives one answer to a bank, an insurer, an oil company, a health insurer, a retailer and two technology companies is not telling them apart. Not diagnosed. Candidates: the fixed 9.88% required return, downside-weighted scenario sets, a manager that reads any shortfall against the hurdle as Underweight.
Backlog with cause: COP, NEE, PLD (lines filed under names not read); IBM (financing arm); XOM (new registrant); SNOW (analyst submitted no scenarios, once).
Total paid spend to date: about 134 dollars.

## Quality loop restarted on the eight (user: "yes", 2026-11-12). First target: nearly every company rates Underweight
Free diagnosis from 90 saved runs with accepted scenarios (all eight companies, every batch since the noise baseline):
- Ratings: 60 Underweight, 13 Sell, 6 Hold, 11 Overweight. Every Overweight is MSFT. 81 percent negative.
- Weights are the same shape for every company: base about 0.50, downside about 0.30, upside about 0.18 (CAT 0.51/0.31/0.18; DOCN 0.48/0.36/0.17; MSFT 0.53/0.30/0.17; WMT 0.52/0.28/0.21; JPM 0.52/0.32/0.17; PGR 0.52/0.25/0.23; UNH 0.50/0.30/0.20; CVX 0.62/0.28/0.20). The downside gets about 1.7 times the upside's weight whatever the company.
- Scenario values today against the close, mean: base -2.6 to -15.5 percent for every company but MSFT (+3.6); downside -24 to -48; upside +10 to +42. The central case sits a little under the price once discounted at the 9.88 percent required return, i.e. the analysts' central cases are roughly "the stock goes sideways".
- Weighted value against the close, mean: CAT -10.1, CVX -19.9, DOCN -12.2, UNH -9.3, WMT -13.2, MSFT +0.2. With equal weights: CAT -5.7, CVX -21.8, DOCN -4.2, UNH -5.7, WMT -12.2, MSFT +3.8. So the weights explain about 8 points on DOCN and 4 on CAT and UNH, and almost nothing on WMT and CVX, where the scenarios themselves are low.
- Every base case (68 of 68) applies a lower multiple than the price pays today, on average 20 percent lower. Partly proper (a forward multiple on higher forecast earnings), so not proof of bias on its own.
- Then the rating: anything short of the required return is rated Underweight; there is no middle band (the earlier MSFT finding).
Reading: three things stack in the same direction: central cases anchored near the current price so they miss a 9.88 percent hurdle; a fixed downside tilt in the weights that does not vary by company; and no Hold band. None of this says the ratings are wrong (no outcome has settled), only that the tool is not discriminating.
Not built. Each candidate fix changes what the manager is asked or what a rating means, so they go to the user.

### Equal weights as the starting point (user: "test it"; bench, NOT installed) - partial batch
Check run and batch on bench head; fresh runs. OpenRouter ran out of credit mid-batch (HTTP 402): JPM x3 and WMT x2 failed and are owed. Completed:
| company, portfolio | weights used | weighted value vs close | ratings | Decision before | after |
|---|---|---|---|---|---|
| MSFT, standard | 0.33/0.33/0.33 in 3 of 3 (was about 0.53/0.30/0.17) | -2.4, -0.3, +2.3 | Underweight x3 | 6.2 to 6.4 (fresh) | 6.33 (6.5, 6.3, 6.2) |
| DOCN, concentrated | 0.33/0.33/0.33 in 3 of 3 | -6.9, +1.4, -6.7 | Underweight x3 | 7.17 | 7.17 (7.1, 7.1, 7.3) |
| WMT, standard | 0.33 x3 (one run) | -15.6 | Underweight | 7.07 | not scored |
Reading: the instruction is followed every time, so the habit in the weights is gone. Scores do not move, and neither do the ratings: every run is still Underweight, two of them (MSFT +2.3, DOCN +1.4) with the valuation above the close; the MSFT one drew CF3 for it. So the weights were not what makes everything Underweight. What is left: central cases near today's price against a 9.88 percent hurdle, and no Hold band. Verdict held until the five owed runs are in; nothing to keep or revert on score.
Also built, bench only: the required-return premium can be set in the portfolio file (default unchanged).
Proposed to the user, not built: "Conditional Hold" (within 3 points of the required return; chosen by the manager; code checks consistency only).
Total paid spend to date: about 141 dollars.

## Aperture loop CLOSED (user, 2026-11-12). Improvement loop restarted on a new yardstick
Aperture end state: eight kinds reach a valued decision (DOCN, MSFT, WMT, CAT, CVX, JPM, PGR, UNH); backlog with cause: COP, NEE, PLD, IBM, XOM, SNOW.
Agreed with the user, replacing score-chasing on single evaluator complaints (most fixes moved less than the noise; one company improved in two days and about 141 dollars):
1. Two rating fixes: the caller's own required return in the portfolio file (built), and Conditional Hold.
2. Validate both on both made-up portfolios.
3. Look-back test: run as of past dates on the eight and compare ratings with what the shares then did. First a free check that an as-of run cannot see later information.
4. Choose what to improve next from that.
Blocked for paid runs: the provider account is out of credit (the user's to top up).

### Conditional Hold built (bench, NOT installed) and what the free replay says about it
Built with tests: band of 3 points of yearly return either side of the required return, or the figure in the portfolio file (`hold_band_points`); inside it a Hold is printed as a Conditional Hold with its conditions, any other rating owes a reason other than this valuation (asked once), and code never changes a rating. Suite 4,829.
Free replay over 88 distinct saved runs: only 9 fall inside a 3-point band (7 MSFT, 2 DOCN). Gap to the required return, points, median (min to max): CAT -17.4 (-33 to +12), CVX -19.4, DOCN -8.5 (-57 to +1), MSFT -1.0 (-8 to +10), UNH -9.0, WMT -49 (-71 to -11; the early runs carry the short-period distortion).
Reading: the uniform Underweight is NOT a matter of narrow misses. For every company but MSFT the accepted scenarios return far less than 9.88 percent a year. The Conditional Hold is right for MSFT-like cases and will change little else. The dominant cause is the first one: how the scenarios themselves are built (central cases near today's price; every base case on a lower multiple than the price pays). Whether that bearishness is right is a question about outcomes, not report quality.

### Look-back test, free pre-check (2d-1)
Source acquisition run as of 2026-08-03 for MSFT, DOCN, JPM: no filing dated after the date, no reporting period after it, price session 2026-08-03, latest documents 2026-07-23 to 2026-07-29. The filed data and prices are clean as of a past date.
NOT clean, and no code can fix it: (a) the model itself may know what happened after the date if the date falls inside its training period; (b) news, social and vendor feeds are not all dated (the vendor estimates reader already refuses past dates; StockTwits and headlines return recent items). So a look-back is only meaningful for dates after the model's knowledge cutoff, with the undated feeds switched off or accepted as degraded, and only short horizons (5, 21, 63 sessions) will have matured. The model's cutoff is not known to me and must be established before any paid look-back run.

### Model knowledge cutoff, probed (two calls, a few cents; 2026-11-12)
`openai/gpt-6.1-terra-pro`, asked from memory with no tools, "unknown" allowed: knows MSFT diluted EPS for the quarters ended 2025-03-31 (3.46), 2025-09-30 (3.72) and 2025-12-31 (5.16, reported late January 2026) and the year ended 2025-06-30 (13.64). Says unknown for WMT year ended 2026-01-31 (reported mid-February 2026), DOCN calendar 2025 (February 2026), and everything reported later (MSFT year to 2026-06-30, the 2026 quarters). It did not know DOCN quarterly revenue even for 2025, so small-company figures are a weak probe.
Reading: knowledge ends about late January to early February 2026. A look-back date from 2026-05 onward is outside it with margin.
Look-back design that follows: as-of dates 2026-06-01, 2026-07-01, 2026-08-03 for the eight companies; analysts limited to market and fundamentals (news and social feeds are not dated and would leak); outcomes at 21 and 63 trading sessions against SPY, all matured by 2026-11-11. 24 runs, about 24 dollars. Small and overlapping sample: evidence, not proof.

### Validation batch for equal weights + Conditional Hold (12 fresh runs s17/t17, bench head; NOT scored)
All 12 reached a valued decision; equal weights in 11 of 12 (one DOCN 0.40/0.40/0.20). Ratings: 11 Underweight, 1 Hold (JPM). Conditional Hold printed in 0 of 12.
The finding that matters: the rating no longer follows the valuation at all.
- MSFT, three runs: scenarios return +9.8, +12.0 and +7.3 percent a year against a required 9.98, all inside the 3-point band. All three rated Underweight. The manager's stated reason (s17b): "valuation alone offers little support for an underweight ... The trim instead reflects ... the portfolio's existing NVDA and AAPL exposure."
- DOCN on the concentrated portfolio (t17a): scenarios worth 23.4 percent ABOVE the close, +32.4 percent a year against 9.98. Rated Underweight. Reason: "the Underweight call is not supported by that scenario valuation alone. Preserve a 5% position for upside rather than exit."
Reading: the rating is carrying two different things. One is the view of the stock (is it worth more than its price). The other is what to do with this portfolio's position (it is 39 percent of the book, so reduce it; it sits beside two other technology holdings, so trim). When the position is large or the book is concentrated, the second swamps the first and everything reads Underweight whatever the valuation says. That is the user's parked decision "split the stock view from the position action" (map 2a-5), and it explains the uniform Underweight better than weights, bands or the required return did. The Conditional Hold cannot work while the rating means both.
Not scored: the mechanism is visible in the reports; scoring would cost 12 evaluations to confirm a contradiction the reports state themselves.
Total paid spend to date: about 154 dollars.

## Look-back test, first pass (2026-11-12; user approved; 24 runs as of 2026-06-01, 2026-07-01, 2026-08-03; market and fundamentals analysts only; `scripts/lookback_outcomes.py`)
17 of 24 runs reached a rating. Not rated: DOCN x3 and CVX x3 stopped at REVIEW on all three past dates (DOCN: a debt-like line on the filed balance sheet not classified; CVX: cash spending not established), so coverage depends on the date as well as the company; JPM as of 2026-08-03 failed on the model's context limit.
Price change after the rating, less SPY's over the same sessions:
| rating | count | 21 sessions: mean, share below the market | 63 sessions: mean, share below the market |
|---|---|---|---|
| Overweight | 3 (MSFT x2, PGR) | +8.0, 1 of 3 | +17.4, 0 of 3 |
| Hold | 2 | -2.0, 1 of 2 | -1.6, 1 of 2 |
| Underweight | 12 | +1.3, 6 of 12 | -4.0, 8 of 12 |
Directional calls right: 8 of 15 at 21 sessions, 11 of 15 at 63. Rank correlation between the valuation against the close and the later excess return: 0.40 at 21 sessions, 0.92 at 63 (12 runs with a valuation figure; JPM and PGR carry none in the card).
Reading, with its limits: at about three months the ratings and, more strongly, the valuations pointed the right way. That is the first evidence that the tool's caution is not simply a habit. It is thin: 17 ratings from six companies, windows that overlap, the 0.92 resting largely on MSFT (rose) and CAT (fell) appearing on all three dates, one market period, and a cut-down pipeline (no news or social analyst). At one month there is no signal.
Total paid spend to date: about 178 dollars.

## The split: stock view and position action (user decision 2026-11-12; bench, NOT installed)
Built, tests first (suite 4,838): the manager gives `stock_view` (Attractive, Fair, Unattractive: the stock alone) and the rating becomes the position action. Code prints its own reading of the accepted scenarios beside the view (yearly return against the required return; the 3-point band is Fair) and asks once for a reason when view and reading differ, or when action and view point different ways (then the reason must be about the position or portfolio, and the view is not to be changed to fit). The report opens with the stock view above the rating. Code changes neither. A decision with no stock view is read as before. The Hold-band sentence was taken out of the manager's instructions: "Fair" carries it.
Note: the manager's prompt is at its 70,000-character test limit; one heading line had to be dropped to fit.
Check run (v19a, DOCN on the concentrated portfolio): "Stock view: Attractive (code's reading: Attractive, +19.9% a year against 9.98%)"; "Position action: Underweight ... DOCN is 40.4% of this portfolio, versus the 5% ... reduce concentration while retaining a core." The two answers are now apart and each is stated with its own reason.
Running: measured batch (MSFT x3, WMT x3 standard; DOCN x3 concentrated; JPM x3 bank-concentrated) and the look-back re-run (24 runs, tags ls0601/ls0701/ls0803).

### The split: measured batch and look-back re-run (2026-11-12; bench head; fresh runs)
| company, portfolio | stock view / code's reading | position action | Decision before | after (3 runs) |
|---|---|---|---|---|
| MSFT, standard (held at standard weight) | Fair / Fair x3 | Underweight x3 | 6.33 | 6.10 (6.2, 6.3, 5.8) |
| WMT, standard (not held) | Unattractive / Unattractive x3 | Underweight x3 | 7.07 | 7.03 (7.0, 7.0, 7.1) |
| DOCN, concentrated (39% held) | Attractive, Unattractive, Unattractive (matches the reading each time) | Underweight x3 | 7.17 | 7.13 (7.0, 7.0, 7.4) |
| JPM, bank as the large position | Fair x3 (no reading printed) | Underweight x3 | 6.70 | 6.57 (6.8, 6.5, 6.4) |
Verdict: no score movement (all inside noise). The split does what it was built for: the two answers are apart, the manager's view matched code's reading in every run, and the uniform Underweight is now visibly the position action. What the split exposes on MSFT, and evaluators mark down (CF3 on 3 of 3): the manager trims a position that is at its standard weight on a stock it calls Fair, and its stated reason restates the valuation rather than giving a portfolio reason. That is the next target, and it is the manager's (and the Research Manager's) habit of caution, not a wording problem.
Gaps seen: JPM and PGR cards carry no valuation against the close, so no reading and no position-action line print for them; DOCN's view flips between fresh runs because its scenarios do (carry-forward steadies this in normal use).

Look-back re-run on the split (24 fresh runs, tags ls*; 17 rated; DOCN and CVX again at REVIEW on past dates):
| stock view | count | 21 sessions vs SPY | 63 sessions vs SPY |
|---|---|---|---|
| Attractive | 3 | +8.0 | +17.4, none below the market |
| Unattractive | 14 | +0.8 | -3.7, 9 of 14 below the market |
Directional calls right: 9 of 16 at 21 sessions, 12 of 16 at 63. Rank correlation of valuation with later excess return: 0.27 and 0.83. A second independent set of runs gave the same picture as the first (11 of 15; 0.92), which makes a fluke less likely; the sample limits are unchanged.
Total paid spend to date: about 214 dollars.

### The split INSTALLED (user approved 2026-11-12): staging and launcher at 4eaab08b
Rides with it (all validated or default-off): equal weights as the starting point; required-return premium and Hold band settable in the portfolio file (a file without them behaves as before); look-back tools.
CI note: the first run failed in one of six test jobs (py3.13, UTC) on 12 Yahoo data-feed tests (`tests/test_yahoo_rate_limit.py`, `tests/test_undated_tools_as_of.py`: "DID NOT RAISE VendorUnavailableError") at 00:01 UTC; the same commit passed all seven jobs on re-run, and those tests pass locally on this commit and on bf9f7fff. Not caused by this change; a flaky pre-existing test interaction worth its own look.

### Fair at standard weight (map 2b-13; bench, NOT installed; 2026-11-12)
Built tests first (suite 4,842; `tests/test_fair_at_standard_is_hold.py`): the manager is told a Fair stock held at its standard weight is a Hold; when it still trims or adds it is asked once, whatever reason it gave, for a portfolio reason in words; the card prints a code note that Hold is what the scale gives. Code never changes the action.
Three versions measured (12 paid runs, about 12 dollars): (1) ask only when no reason was given: never fired, because the manager always gives some reason (1 applicable run, valuation restated). (2) ask always, "with its figure": 1 Hold, 1 portfolio reason, 1 reason blanked by the rule that withholds portfolio figures from the published record. (3) ask always, in words: 3 of 3 keep Underweight and name related technology holdings (NVDA, AAPL in the made-up portfolio).
Scores on version 3 (follow-up runs from one Fair starting point): Decision 6.0, 6.0, 6.0 (before: 6.10). CF3 still raised on 3 of 3, now for a different cause: the concentration reason is unmeasured (the app tests one position alone, map 2b-4) and the Research Manager and summary still give valuation as the reason.
Also seen: fresh MSFT runs came out Attractive/Overweight in 2 of 3 (+15.0%, +17.0% a year), Fair in 1; the view depends on the fresh scenarios. DOCN on the concentrated portfolio x3 (version 1): Underweight x3, view matches the reading, unchanged.
Verdict: the stated reason is now a real portfolio reason, but no score gain. Not proposed for install on its own. What would clear CF3 is measuring combined exposure of related holdings (2b-4, parked by the user).
Total paid spend to date: about 226 dollars.

### Related holdings measured together (map 2b-4; user approved plan 2026-11-12, R1 same sector, R2 sector limit enters a run, R3 rides with the Fair-at-standard fix; bench `cafa1196`, NOT installed)
Built tests first (suite 4,850; `tests/test_related_holdings.py`): at the price step the run looks up sector and dated close of each other holding; the Position and sizing block gains one line: the sector group's share now, after the action, against `limits.max_sector_weight` when set, and its loss if the whole group fell as far as this stock's lowest accepted case, against the loss budget. Shown to the manager before it decides (current share only). Code changes no rating or size. Unfound price or sector: left out, named, figure called partial. Kept inside `portfolio_inputs`, so it is never published beyond the block. One offline drill test needed its missing sector source declared (it correctly blocked the new lookups).
Validation, 9 paid runs (about 9 dollars), fresh evaluators:
| company, portfolio | line printed | action | Decision before | after |
|---|---|---|---|---|
| MSFT, standard, from one Fair starting point | 19.4% now, 16.6% after, inside the 30% limit; group stress 5.39% vs 1% budget | Underweight x3 | 6.0 (bench fix alone) / 6.10 | 6.10 (6.3, 6.0, 6.0) |
| DOCN, concentrated | 70.3% now, 36.3% after; stress 15 to 22% vs 15% budget | Underweight x3 | 7.13 | 6.80 (7.0, 6.4, 7.0) |
| JPM, bank-concentrated | none (no other holding in the sector: correct) | Underweight x3 | 6.57 | 6.20 (6.0, 6.3, 6.3) |
Reading: the "other holdings are not measured" complaint (CF5) is gone on MSFT in 2 of 3 and partial in 1. CF3 stays on 3 of 3 for a new, substantive cause: the measured figures show the trim is inside the sector limit, so evaluators call the manager's concentration reason weak; the manager itself now writes "a discretionary portfolio-risk choice". No score gain.
DOCN and JPM are each about 0.35 lower, at the edge of run-to-run noise. Not traced to this change: the JPM path prints nothing new and its fresh scenarios came out Unattractive x3 (earlier set Fair x3); the DOCN 6.4 run is an Attractive view with Underweight where the manager's reason carried portfolio figures and was withheld from the published record (the withholding rule; the split is what asks for that reason, so this is a gap in the installed split, map 2b-15).
Total paid spend to date: about 235 dollars.

### Blanked reason for the position action (map 2b-15; user approved 2026-11-12; bench `576a1b76`)
Fix, test first (suite 4,851): the manager is told to give the reason in words (portfolio figures are not published), and when the action points against the stock view code states where the position stands against its standard weight. Five paid runs (DOCN x3 from an Attractive starting point on the concentrated portfolio, MSFT x2 from a Fair one; about 5 dollars): the portfolio reason is visible in the published report in 5 of 5; actions unchanged (Underweight x5). Not scored; the defect and its fix are read directly off the report.
User approved installing the related-holdings build and this fix together. Total paid spend to date: about 240 dollars.

### INSTALLED (user approved 2026-11-12): staging and launcher at 268ffcf3
Related holdings measured together, Fair-at-standard rule, and the blanked-reason fix. CI green on first run (268ffcf3). Launcher on `claude/installed-268ffcf3`; 98 focused tests pass there; CLI starts. Production unchanged at 55edfd7e.

## 2026-11-13: production promoted; Underweight cause re-read; evening history defect fixed on the bench
- Production promoted on the user's word ("promote it"): `origin/production` fast-forwarded 55edfd7e -> 268ffcf3 (staging tip, CI green).
- The user's portfolio file: `required_return_premium` 0.05, `hold_band_points` 3 and an empty `watchlist` added by script (file not displayed; loads; backup beside it in `~/.tradingagents/private/`).
- Scope decided by the user: US assets and bitcoin only. Bitcoin free check: `BTC-USD` (or `BTCUSD`; plain `BTC` reads as a stock) is recognised, the price record works, the fundamentals analyst is dropped and every valuation step is skipped for a non-stock. So a bitcoin run would publish a rating from market, news and sentiment only, with no valuation, no stock view and no scenarios. Never run in our builds; two upstream test files cover it and pass.
- 2b-9 re-read, CORRECTING what I told the user earlier today ("no price-to-earnings history"): the history exists since 648fec82 (2 to 3 fiscal year-end points) and is printed beside each earnings case. From 232 saved runs, median base multiple against that history and against today's trailing multiple: CAT 24 (14.7 to 30.5; today 44.1), CVX 13 (14.9 to 23.0; 32.2), JPM 14.75 (12.1 to 16.1; 17.1), MSFT 28 (20.8 to 37.9; 29.0), PGR 12 (11.8 to 24.2; 11.7), UNH 20 (22.1 to 32.6; 31.4), WMT 38 (28.8 to 43.6; 46.0). Reading: base multiples mostly sit INSIDE the company's own history; the market today pays at or above the top of that history for CAT, CVX, WMT, UNH and JPM. The uniform Underweight is the analysts assuming the multiple returns to its own history. That is a view, not a defect. The approved fix (supply the history, 9 runs) is therefore NOT built and the 9 dollars are not spent.
- Defect found on the way, reproduced with a failing test and fixed (bench, NOT installed): on the evening of 2026-11-12 the vendor returned the latest daily bar with no close, and `reference_history._project` dropped the whole history, so both own-history references were missing in all 14 runs that evening (MSFT, DOCN, JPM: every validation run of the related-holdings build). Fix: the latest bar with no close and no split is skipped; an empty close anywhere else, or on a split bar, still fails. Suite 4,852.

### Installed 99d5c6ed (user: "install", 2026-11-13)
Staging fast-forwarded 268ffcf3 -> 99d5c6ed, CI green first run (43450168818). Launcher on `claude/installed-99d5c6ed`, 17 focused tests pass, CLI starts. Production stays 268ffcf3 (promotion is asked each time).

### "What each case assumes" line for earnings cases (user: "yes"; bench f1fb9adb, NOT installed)
Card only; nothing sent to any agent. Per earnings case: earnings filed -> forecast and its per-share effect, the multiple the close pays on filed EPS -> the case multiple and its effect, summing exactly to the case value less the close; plus the multiple the close pays on the case's own forecast. No line without a positive filed EPS or when the case is not forecast x multiple. Test first; suite 4,854.
Free replay on the latest saved run per company: CAT base earnings +32.9% (+284.77), multiple 46.0x to 24.0x (-550.13); UNH +36.1% (+136.96), 28.7x to 20.0x (-156.82); WMT +17.2% (+21.73), 46.2x to 38.0x (-26.32); MSFT +11.4% (+59.52), 29.0x to 28.0x (-20.65). JPM and PGR: no line, because their per-case comparison with the close is itself unavailable ("Insufficient split coverage..."), which is item 2b-14.

### Bitcoin, first paid run (user: "yes"; 2026-11-13, bench code, standard made-up portfolio, market+sentiment+news)
First attempt exited before any model call: `loop_run.py` passes `fundamentals`, which the CLI refuses for crypto; rerun with LOOP_ANALYSTS. Second run completed: 0.32 dollars, Underweight, run `logs-btc2/BTC-USD/2026-11-13/081221-e0c72c46`. Not scored.
Read off the report: the chain runs end to end and the position block works. The rating rests on price action (close under the 10, 50 and 200-day averages), three headlines from one publisher, 30 StockTwits messages and two prediction-market prices. No valuation, no stock view, no scenarios ("No fundamental fair-value calculation is published"). Defects visible: a raw internal error is printed in the Evidence section ("1 validation error for EvidencePackage ... input_value=None"); Reddit fetch failed for all three subreddits (no key; L-5); several company-only lines print as "unavailable" (revenue guidance, SEC document search, vendor consensus).
Total paid spend to date: about 240.5 dollars.

### Installed d2054424 (user: "install", 2026-11-13)
Staging fast-forwarded 99d5c6ed -> d2054424 (the "what each case assumes" line), CI green first run (43451764921). Launcher on `claude/installed-d2054424`, 60 focused tests pass, CLI starts. Production stays 268ffcf3.

### Runs move to the user's ChatGPT plan (user, 2026-11-13: "for all runs moving forward i want to use terra/terra from my codex subscription ... not open router")
`scripts/loop_run.py` defaults to provider `chatgpt`, model `gpt-6.1-terra` for both; `LOOP_PROVIDER=openrouter` is the fallback (needs the user's say-so). Cost is "not measured" on the plan. The plan lists GPT-6.1 Terra, not the Terra Pro used on OpenRouter, so scores are not directly comparable with earlier batches.
First run on the plan: MSFT, standard made-up portfolio, fresh (`logs-sub1`), completed. Overweight, stock view Attractive (+16.1% a year against 9.98%). The new block prints: base earnings 17.95 to 20.00 (+11.4%): +59.73; multiple 29.1x to 29.0x: -2.73. Own price-to-earnings history present again (evening fix). One run; not scored.

### Non-company reports (user: "we need to fix those yes"; bench 219dfafd, NOT installed)
Reproduced offline by replaying the saved BTC-USD state through `enforce_publication` (raw pydantic text and company-only lines present), then fixed, tests first (suite 4,857): for any asset type other than stock, the target reason is one plain sentence, the valuation section is one line ("Valuation: not applicable ... research opinion from price action, news and sentiment"), and no document-search block is printed. Stock runs unchanged. One existing test expected the old wording for a crypto report and was updated to the new one. Reddit stays unavailable until the user enters the key (L-5).

### Installed dcf0d7eb (user: "install", 2026-11-13)
Confirming BTC-USD run on the plan (`logs-btc3`): Underweight; none of the six fault strings present; the one "Valuation: not applicable" line prints. Staging fast-forwarded d2054424 -> dcf0d7eb, CI green first run (43453253213). Launcher on `claude/installed-dcf0d7eb`, 18 focused tests pass, CLI starts. Production stays 268ffcf3. Bench is one local ledger commit ahead.

## Top-down reassessment and its three targets (user, 2026-11-13: "build the valuation, make was the rating right step, settle how size is set ... start with a but continue on to do all of it and run b alongside a")
Reassessment: `~/Claude/2026-11-13-tradingagents-loop-reassessment.md`. From 125 evaluations the two lowest factors on every company are D1 (6.15) and R3 (6.24): the valuation is one stated EPS times one chosen multiple. Targets: A build the valuation; B outcome check as a standing step; C settle sizing (needs the user's choice of rule).

### B baseline started
Frozen copy of the installed code in `~/Worktrees/outcome-baseline` (dcf0d7eb). 32 runs on the ChatGPT plan: MSFT WMT CAT UNH JPM PGR DOCN CVX as of 2026-05-01, 06-01, 07-01, 08-03; market and fundamentals analysts; tags `ob<date>`. Read with `scripts/lookback_outcomes.py --prefix logs-ob`. The same set is re-run after A.

### A1 earnings build (bench 25794708) and what the first run showed
`EarningsCase.build` (revenue, net margin, diluted shares, a reason each), optional in the record so saved cases replay. Code computes EPS, carries the filed ratio of EPS to net income per diluted share, refuses a build more than 3% off its stated forecast, prints each input beside the filed year and the three effects on EPS; the card's "what each case assumes" line carries it. Suite 4,862.
First run (MSFT, `logs-a1m1`): the analyst returned NO cases. Cause found by replaying its bounded fact view: annual Net Income and Weighted Average Diluted Shares were not in it (only Revenue and the two EPS figures were prioritised), so it could not start a build and fell back on "use [] if required facts are unavailable". Same gap confirmed for JPM and WMT.
Fix (cbc5d76a): both metrics join the prioritised annual baselines (view stays under its 64,000 cap for MSFT, JPM, WMT, CAT, UNH, PGR); the instruction says never to return [] for a missing baseline.

### A2 dividend in the return (bench cbc5d76a)
New filed fact "Dividends Declared Per Share" (checked live: MSFT 3.64, WMT 0.94, CAT 5.94; JPM filed). The latest filed annual figure, held flat, as a yield on the close, is added to the gap against the required return, so code's reading of the stock includes it; values and the price comparison stay prices; the card and the manager's figures say so. No filed annual dividend: no change. Suite 4,864.
Test runs started from a frozen copy `~/Worktrees/valuation-build-test` (cbc5d76a): MSFT, WMT, CAT on the standard portfolio, JPM on the bank one.

### DEFECT: every run on the ChatGPT plan lost most of its tool calls (found 2026-11-13; fixed on the bench 412bec72, NOT installed)
Found while asking why WMT returned no cases ("the financial-evidence tool failed"). Counted from the saved tool records: on the plan 36 to 38 of about 45 tool calls per run failed with empty arguments (market 15 of 16, news 13 to 15 of 16, fundamentals 8 of 13); on OpenRouter none of about 32. Reproduced in isolation: when gpt-6.1-terra on the plan asks for two tools in one reply, the Responses stream carries no arguments for either; one call per reply arrives whole.
Fix: the plan client sends `parallel_tool_calls: false` whenever tools are bound (plan provider only). Verified live in isolation; suite 4,867.
Consequences: every plan run before this is degraded and is NOT evidence: MSFT `sub1`, BTC `btc3`, the A test runs `a1m1`, `a2m1`, `a2w1`, `a2c1`, `a2j1`, and the B baseline, which was stopped at 22 of 32 runs (`logs-ob*`; discard). The installed launcher (dcf0d7eb) has the fault for anyone choosing the ChatGPT plan; the user's saved preference is OpenRouter.

### A3 peers on earnings and book value (bench 5c8562da)
Each peer and the company also carry price over the latest filed annual diluted EPS, market value over the latest filed stockholders' equity, and filed annual net income over that equity; each only when its filed input exists once and is positive. Reference record version 4; records at 1 to 3 replay to what they retained (checked on saved MSFT, JPM, WMT). Replayed on saved data: MSFT 29.1x earnings, 8.3x book, 28.4% return on equity, peers 21.8x to 37.3x; JPM peers 13.3x and 13.7x earnings, 1.2x and 1.5x book. Suite 4,866.

### Installed c8ad5325: the ChatGPT-plan fix alone (user: "1 install", 2026-11-13)
Confirmed first in two full runs with A (`a3m1` MSFT, `a3w1` WMT): 27 of 27 tool calls succeed in each (was about 8 of 45); builds supplied and checked in all six cases; WMT, which had returned no cases under the fault, gives three. Staging fast-forwarded dcf0d7eb -> c8ad5325 (dcf0d7eb plus the cherry-picked fix), CI green first run (43472800984). Launcher on `claude/installed-c8ad5325`, 20 provider tests pass, CLI starts. Production stays 268ffcf3. NOTE: staging is now on a side line from the bench (the bench carries the same change as 412bec72); merge origin/staging into the bench before the next push.

### C sizing ceilings (user: "2 approve the sizing rule"; bench e18ddef7, NOT installed)
`limit_size`: the size the final rating calls for is cut to the smaller of (loss budget over the fall to the lowest accepted case) and (sector limit less the sector's other holdings), only when that is below it; the block prints "Size after your limits" with which limit bound. Rating and stock view untouched; a limit never raises a size; no budget, no accepted case below the close and no sector limit means no change. Suite 4,870.
Free replay over about 330 saved runs on the made-up portfolios: cut in 32, all MSFT (Hold 5.0% to 3.1% in 7 runs, Overweight 6.2% to 4.0% in 25, bound by the 1% loss budget); never on an Underweight or Sell; no errors.

### Measurement queue (running): 12 runs with A (`a41..a43`, 412bec72) against 12 without (`b41..b43`, c8ad5325), MSFT WMT CAT standard portfolio and JPM bank portfolio; then the B baseline, 32 past-date runs on c8ad5325 (`ob2026*`).

### A measured: 12 runs with the valuation build against 12 without (2026-11-13; ChatGPT plan, gpt-6.1-terra, fresh runs; evaluator Claude helper TAE-1.1, one fresh agent per run)
Runs: `a41..a43` on 412bec72 (A: earnings build, dividend in the return; the peer earnings and book figures are in this commit too) and `b41..b43` on c8ad5325 (installed code plus the plan fix). MSFT, WMT, CAT on the standard made-up portfolio, JPM on the bank one. All 24 completed with zero failed tool calls; a checked or stated build in all 36 cases with A (CAT printed "unchecked" until 8ed6a55e).
| company | Decision without | with | D1 without | with | R3 without | with | D4 without | with |
|---|---|---|---|---|---|---|---|---|
| MSFT | 6.47 (6.9, 6.3, 6.2) | 6.53 (6.6, 6.4, 6.6) | 6.30 | 6.67 | 6.30 | 6.87 | 5.73 | 5.87 |
| WMT | 7.10 (7.0, 7.3, 7.0) | 7.20 (6.9, 7.0, 7.7) | 7.03 | 6.97 | 6.57 | 6.63 | 6.73 | 7.03 |
| CAT | 6.93 (7.0, 6.6, 7.2) | 6.80 (7.0, 6.6, 6.8) | 6.47 | 6.30 | 6.17 | 6.40 | 6.80 | 6.67 |
| JPM | 6.63 (6.6, 6.4, 6.9) | 6.40 (6.6, 6.1, 6.5) | 6.17 | 6.03 | 5.93 | 6.37 | 6.67 | 6.10 |
| all 12 | 6.78 | 6.73 | 6.49 | 6.49 | 6.24 | 6.57 | 6.48 | 6.42 |
Verdict on score: NO measurable gain. Decision is flat (line to beat: 0.5), D1 identical, R3 up 0.33 on every company but well inside its 1.0 line. Ratings: MSFT Overweight x3 with against Hold, Overweight x2 without; WMT Underweight x6; CAT Underweight x3 with against Hold, Underweight x2 without; JPM Underweight x2 and one Overweight-on-Unattractive with, Underweight x3 without.
What did change, read from the evaluators' own top weakness: without A, 7 of 12 lead with the cases being asserted or unbuilt EPS figures; with A, none does. With A the lead complaint is the unsupported multiple and default equal weights (5 of 12), and on MSFT the Overweight size breaking the 1% loss budget (3 of 3 with, 2 of 3 without), which the sizing ceilings (not in these runs) remove. So the build closed the half of the valuation complaint it was aimed at, and the score now rests on the other half: how the multiple and the weights are chosen.
JPM a42: Overweight while calling the stock Unattractive, on a 39% holding; code could not flag it because bank cards carry no comparison with price (map 2b-14).
Baseline for B on c8ad5325, 32 runs as of 2026-05-01, 06-01, 07-01, 08-03 (`logs-ob*`): 23 rated. At 63 sessions against SPY: Attractive +13.2 (4, none below the market), Fair +4.7 (4), Unattractive -4.5 (15, 10 below). Directional calls right 14 of 19 (11 of 19 at 21 sessions); rank correlation of valuation with later excess return 0.77 (0.26 at 21). Third independent set with the same picture. The same 32 with A (`logs-oa*`) are running.

### B with A: the same 32 past-date runs on the valuation build (`logs-oa*`, 8ed6a55e; 2026-11-13)
All 32 exit 0; 23 rated in both sets (DOCN and CVX stop at REVIEW on all four past dates, CAT on 2026-05-01, in both).
| at 63 sessions against SPY | baseline (c8ad5325) | with A |
|---|---|---|
| Attractive | +13.2 (4, none below the market) | +12.6 (5, none below) |
| Fair | +4.7 (4) | -1.6 (2) |
| Unattractive | -4.5 (15, 10 below) | -3.5 (16, 10 below) |
| directional calls right | 14 of 19 | 15 of 21 |
| rank correlation, valuation with later excess return | 0.77 | 0.80 |
At 21 sessions: 11 of 19 and 0.26 without, 12 of 21 and 0.43 with. Views by company are the same except PGR (Attractive 1, Fair 3 without; Attractive 2, Fair 1, Unattractive 1 with).
Verdict on A: neutral on outcomes as on scores. It neither helps nor harms how often the views are right on this sample; what it adds is that each report shows what the earnings figure rests on, the dividend in the return, and peers on earnings and book value. The outcome picture has now held in four independent sets of runs (two on Terra Pro, two on Terra).

### Installed 2fc4f1ec: A and C (user: "1 install 2 yes 3 yes", 2026-11-13)
Bench merged with origin/staging (the plan fix was on a side line), suite 4,871. Staging fast-forwarded c8ad5325 -> 2fc4f1ec, CI green first run (43493200063). Launcher on `claude/installed-2fc4f1ec`, focused tests pass, CLI starts. Production stays 268ffcf3.
Agreed with the user the same day: changes are judged by the outcome check (the fixed 32 past-date runs, `logs-ob*` as baseline) from here, not by the evaluator score. Next targets in order: (1) the bank and insurer card gap, map 2b-14; (2) DOCN and CVX reaching a rating on past dates; (3) a wider outcome check.

### 2b-14 bank and insurer cards (bench 6ce1b765, NOT installed; 2026-11-13)
Cause: with no "Cash and Equivalents" balance filed, the price record was fetched for two weeks, while the earnings case is anchored on its earnings year, so `comparable_quote` refused ("Insufficient split coverage from original capital/share-basis date to quote") and the card carried no value against the price, no reading and no view check. Fix: `price_anchor` uses the latest filed annual diluted EPS year end when no cash balance is filed. Suite 4,873.
Confirmed in three fresh runs on the plan (`logs-c1`, `logs-c2`): JPM x2 on the bank portfolio (view Fair, code's reading Fair, check consistent, gaps +0.1 and +1.3 points; Underweight as the position action, explained) and PGR on the standard one (Unattractive, reading Unattractive, gap -19.3). Comparison available for all nine cases; price coverage from 2025-12-24; the "what each case assumes" block prints. This is what was missing when JPM `a42` rated Overweight on a stock it called Unattractive.

### DOCN and CVX on past dates (diagnosed 2026-11-13; one step on the bench, 6035502b)
Required checks that stop them, from the `logs-ob*` states: DOCN, all four dates: obligation perimeter ("a debt-like face line is not classified: docn:FinanceLeaseLiabilities") and cash-flow perimeter (equipment acquisition payments lack a verified gross acquisition/proceeds bridge). CVX, all four dates: disclosure coverage (0000093410-26-000108: earnings exhibit unavailable). CAT as of 2026-05-01: equity movement, obligation perimeter, cash-flow perimeter.
Done: a filer's own line whose whole name is its finance or operating lease liability is classified as a lease (test first; other own debt-like lines still stop). Suite 4,874. NOT yet shown to clear DOCN's obligation perimeter in a run; the cash-flow perimeter and CVX's exhibit are untouched. Any change that loosens a required check goes to the user first.

### Installed 7d5e39a7 (user: "install", 2026-11-13)
Bank and insurer price-anchor fix and the DOCN lease-label step. Staging fast-forwarded 2fc4f1ec -> 7d5e39a7, CI green first run (43495070648). Launcher on `claude/installed-7d5e39a7`, 16 focused tests pass, CLI starts. Production stays 268ffcf3.

### The outcome check as one command (user: "yes go ahead with 1 and 2", 2026-11-13; bench 96f11cf3, NOT installed)
`scripts/outcome_check.py run --label NAME` and `report --label NAME [--against OTHER]`; fixed set in `docs/loop/outcome_set.json`: 25 companies (the eight plus V PEP MCD NKE DIS VZ BA HON UPS LOW SBUX ADBE CRM NFLX QCOM PFE DE, all known to pass the source checks today) at 2026-05-01, 06-01, 07-01, 08-03; market and fundamentals analysts; standard made-up portfolio; results under `logs-oc-<label>-<date>`; a saved run is not repeated, so the same command resumes. Suite 4,877.
The 32-run with-A set is linked as label `prev` (`logs-oc-prev-*` -> `logs-oa*`).
Wider baseline started: label `base`, 100 runs, 4 at a time, from `~/Worktrees/outcome-baseline` at 96f11cf3 (the installed code plus this script). Read with `report --label base`.

### Wider baseline, label `base` (100 runs, installed code 7d5e39a7 plus the check script; ChatGPT plan; 2026-11-13)
All 100 exit 0, no failed tool calls. 78 of 100 reach a rated view. Not rated: DOCN 4, CVX 4, PFE 4, MCD 3, NKE 2, ADBE 2, CAT 1, BA 1, HON 1.
| against SPY | 21 sessions | 63 sessions |
|---|---|---|
| Attractive (11 views) | +4.4, 4 below the market | +5.0, 4 below |
| Fair (8) | +1.6, 5 below | 0.0, 5 below |
| Unattractive (53) | -1.8, 32 below | -3.7, 35 below |
| direction right | 42 of 68 | 45 of 68 |
| rank correlation, valuation with later excess return | 0.17 | 0.31 |
By date at 63 sessions, Attractive / Unattractive: 05-01 +6.4 (2) / -7.7 (13); 06-01 +4.6 (3) / +0.3 (14); 07-01 +11.2 (3) / -4.9 (15); 08-03 -1.9 (3) / -2.3 (11).
Reading: on three times as many views the picture keeps its direction and loses much of its strength. Direction right 66% (was 74% and 71% on the eight companies); the spread between Attractive and Unattractive is 8.7 points (was about 17); the rank correlation is 0.31 (was 0.77 to 0.80, which rested largely on MSFT and CAT). The August date shows no separation. 74% of views are Unattractive. So the earlier sets overstated the signal; what remains is real-looking but modest.
Repeatability, from the 23 views shared with the earlier sets on nearly the same code: 21 of 23 identical against `prev`, 20 of 23 against `ob`; every difference is PGR. So about one view in ten changes with no change in code.

## Loop on the new footing: cycle 1, re-ranking (user: "yes agree, run the loop", 2026-11-13)
Pass rule agreed: against the `base` label, view by view. PASS: at least 8 views changed and they moved toward what happened at least twice as often as away. FAIL: more moved away than toward. Otherwise NEUTRAL, judged on other merits. The number of rated views must not fall.
Losses ranked from the `base` baseline (100 runs, 63 sessions against SPY):
1. COVERAGE: 28 of 100 give no usable view. 22 stop before a rating: disclosure coverage 9 (ADBE 2, NKE 2, HON 1: "exhibit count limit reached" on one filing; CVX 4: "earnings exhibit unavailable"), obligation or cash-flow perimeter 13 (DOCN 4, PFE 4, MCD 3, BA 1, CAT 1). 6 more are rated Hold with no stock view because the analyst proposed no cases (V x4, HON x2; the Snowflake behaviour, map 1a-5).
2. MILD UNATTRACTIVE CALLS CARRY NO INFORMATION: by gap to the required return, views below -20 points lag by 7.9 (19 views, 74% below the market); between -20 and 0 they average about the market (35 views, +0.3 and -0.7). Tested free on the baseline, split into two halves of companies: widening the Fair band (3, 5, 10, 15, 20 points) does not raise the share of right calls in either half reliably (all: 61%, 61%, 60%, 68%, 65%); it only makes fewer calls. So a wider band is a labelling choice (at 15 points Unattractive falls from 48 views to 22 and lags by 6.9), not an accuracy gain on this evidence.
3. COMPANY-SPECIFIC MISSES: NFLX viewed Attractive or Fair and lagged on all four dates (-7 to -26); CRM, DE, DIS, JPM viewed Unattractive and beat the market on two or three dates. No common cause seen yet.
Recommended target: 1, starting with the exhibit cap (5 runs, one cause) and the no-cases Holds (6), then the perimeter cases.

### Cycle 1, coverage, first fix (bench 3-commit head after 96f11cf3; NOT installed; 2026-11-13)
User: "use a band of 15 and keep going on coverage". The installed app refuses a band over 10 (the portfolio file failed to load at 15; restored from the backup at once and set to 10, which loads). Bench: the limit is 25 in the file model and in `hold_band`, test first. The user's file goes to 15 once this is installed.
Exhibit cap: a results report that also carries other items (ADBE 2.02 with 5.02 and 7.01; HON; NKE) lists three or four exhibits; at two read per report the rest was a critical gap and the run stopped. `_EXHIBITS_PER_8K = 4` (reads more; more than four is still a gap). Verified live: no exhibit gap for ADBE 2026-05-01 and 06-01, NKE 06-01 and 07-01, HON 07-01. Suite 4,878. Five confirming runs started under label `c1`.

### Installed b4c140e7 (user: "install once the runs are clean", 2026-11-13)
Five confirming past-date runs (label `c1`): ADBE 05-01 and 06-01 Overweight, view Attractive; NKE 07-01 and 08-03 Underweight, Unattractive; HON 07-01 Hold with no stock view (no cases proposed; equity movement lowers confidence, run continues). All five were REVIEW in `base`. Staging fast-forwarded 7d5e39a7 -> b4c140e7 (exhibit cap 4, Fair band limit 25, outcome check command), CI green first run (43516238442). Launcher on `claude/installed-b4c140e7`, CLI starts. The user's file is at `hold_band_points` 15 (validated before writing; backup `private/portfolio.json.bak-20261113c`). Production stays 268ffcf3.

### Cycle 1, coverage, second fix: Chevron (bench, NOT installed; 2026-11-13)
Cause: filing 0000093410-26-000108 (2026-04-09) is an Item 2.02 report with its text in the report and no exhibit; the filing's own index lists no other page. It was a critical gap ("earnings exhibit unavailable"). Fix: `_indexed_exhibits` returns None when the index cannot be read and [] when it lists no other page; only the first is a gap. Test first; suite 4,879. Verified live on all four dates, then four runs (label `c1`): Underweight, view Unattractive, on all four (gaps -46.7, -46.7, -22.0, -21.0); all four were REVIEW in `base`.
The six Holds with no view are left alone: Visa files no single per-share figure (several share classes at different conversion rates: no Diluted EPS, diluted shares or shares outstanding fact in the package); Honeywell was separating in 2026 and the analyst declined to value it without stand-alone figures.
Remaining stopped runs, each needing the user before anything is changed: MCD x3 (declared financing sum misses by 1,000,000 on figures filed in millions); DOCN x4 (own combined line `docn:FinanceLeaseLiabilitiesAndEquipmentFinancingObligationsNoncurrent`, then the equipment payments bridge); PFE x4 (face lines do not add up to total liabilities; cause not known); BA x1 (structured data not retrieved that day); CAT x1 (three checks on 2026-05-01).
Coverage so far in cycle 1: 9 of the 22 stopped runs now reach a rating (ADBE 2, NKE 2, HON 1, CVX 4).

### Installed 99eba854: Chevron fix (user: "3 install now", 2026-11-13)
Staging fast-forwarded b4c140e7 -> 99eba854, CI green first run (43522008082). Launcher on `claude/installed-99eba854`, CLI starts. Production stays 268ffcf3.

### Cycle 1, coverage: McDonald's and DOCN (user: "1 yes 2 yes"; bench, NOT installed)
McDonald's: its cash-flow figures are tagged decimals -5 and stated in whole millions; the financing total is -1,225,000,000 and its seven lines sum to -1,226,000,000. `rounding_allowance`: one unit of the unit the figures are really stated in, only when every figure is tagged as rounded (decimals below zero); nothing for figures tagged to the dollar or with no stated precision. Applied in the declared-sum check and where the financing lines are set against the total. Tests first; an existing test with round figures tagged to the dollar still stops, as it should. Read live: seven lines, allowance 1,000,000. Suite 4,883.
DOCN: its own combined line `FinanceLeaseLiabilitiesAndEquipmentFinancingObligations(Current|Noncurrent)` is classified with the leases, so borrowings can be derived from the other lines. Test first. Whether that clears the obligation perimeter, and the equipment payments bridge, are not yet shown.
Confirming runs started (label `c1`): MCD 05-01, 06-01, 07-01; DOCN 06-01; BA 05-01 (re-run of a failed fetch).

### Confirming runs for McDonald's, DOCN, Boeing (label `c1`, 2026-11-13)
MCD 05-01: Underweight, view Unattractive (was REVIEW). MCD 06-01 and 07-01: the rounding stop is gone and the next required check stops them: cash-flow perimeter, "Lease/equipment principal cash-flow coverage unavailable; closing balances do not establish payments during the period". DOCN 06-01: borrowings are now derived, and the run stops on "finance leases, equipment not stated in the 10-Q for 2026-03-31: its filed liabilities list adds up without a separate line ... no figure is assumed", plus the equipment payments bridge. BA 05-01: Underweight, Unattractive (the earlier stop was a failed fetch).
Coverage in cycle 1: 11 of the 22 stopped runs now reach a rating (ADBE 2, NKE 2, HON 1, CVX 4, MCD 1, BA 1). Left: MCD 2, DOCN 4, PFE 4, CAT 1. Each of these needs a required category the filing does not state on its own; clearing them means accepting less, not reading more.

### Installed 1914d4e2: McDonald's rounding allowance and DOCN combined line (user: "install then score the cycle now", 2026-11-13)
Staging fast-forwarded 99eba854 -> 1914d4e2, CI green first run (43524874409). Launcher on `claude/installed-1914d4e2`, CLI starts. Production stays 268ffcf3.
Cycle 1 scoring started: `outcome_check.py run --label cycle1` from `~/Worktrees/outcome-baseline` at 1914d4e2, 100 runs, 4 at a time. Read with `report --label cycle1 --against base` and apply the pass rule. The last 11 stopped runs (MCD 2, DOCN 4, PFE 4, CAT 1) are a named backlog.

### Blocks of five on rotating company lists (user, 2026-11-13: "draw up the second list and operationalize")
Agreed: the loop runs in blocks of 5 changes, each on its own list of 25 companies; within a block a change is checked with targeted runs, and the pass rule is applied to the block's full end run against that block's own baseline. Procedure: `docs/loop/new-set-procedure.md` (what "new list" / "new set of companies" means). `outcome_check.py run --set N` reads `docs/loop/outcome_set_N.json`; test added. Set 2 drawn up (AAPL ORCL CSCO TXN INTU JNJ ABT TMO LLY BAC TRV AXP PG KO COST HD TJX BKNG UNP LMT WM XOM NEE SHW TMUS), not yet run. Bench 1c196866, script and docs only, not installed (the app is unaffected).

### Cycle 1 scored (label `cycle1` at 1914d4e2 against `base`, set 1, 2026-11-13)
Rated runs 87 (base 78); runs with a stock view 78 (base 72). 63 sessions: Attractive +3.9 (14 views), Fair +0.6 (7), Unattractive -3.1 (57); direction right 49 of 74 (base 45 of 68, both 66%); valuation rank 0.16 (base 0.31).
View by view: 5 views changed among runs rated both times (PEP 3, VZ 2): 3 toward what happened, 2 away. Fewer than 8, so NEUTRAL on the pass rule, and about what identical re-runs produce. Rated views did not fall.
New views 9: ADBE 2 (Attractive; 1 right, 1 wrong), BA 1 (right), NKE 2 (right), CVX 4 (Unattractive; 1 right, 3 wrong: Chevron beat the market by 10 to 23 points). 5 right of 9.
Lost views 3: CRM 06-01 (run exited 1; re-run started), HON 08-03 and MCD 05-01 (rated Underweight/Unattractive in base, Hold with no view now).
Reading: cycle 1 did what it set out to (coverage up, nothing made worse) and did not make views more accurate. It was never going to: none of its changes touch how a view is formed.

### Cycle 2, item 1 (how the view is formed): free read of the saved runs (2026-11-13)
User: "start cycle 2 on item 1". Read every rated `base` and `cycle1` run: each base case's earnings growth, multiple, the multiple against price/forecast earnings and against the company's own history, beside the 63-session result.
Finding: no single assumption separates right from wrong Unattractive calls. Size of the gap does not (CAT -40 right, DE -35 and CVX -36 wrong). Assumed earnings growth does not. The cut in the multiple does not. Two weak signals, neither established: (a) views within 10 points of the price are a coin flip (14 of 29 right, mean +1.5), already known; (b) a base multiple set 30% or more below the top of the company's own history is right 20 of 44, against 34 of 40 when 15 to 30% below, but that split is carried by a handful of companies (CRM, DIS, DE, CVX wrong; CAT, BA right).
Limit: 19 companies with a view, four overlapping dates, one market period. Runs of one company move together, so the real sample is about 19, not 150. That is too few to find a cause, and a fix built on it would be tuned to these names.
Step taken: baseline on set 2 started (label `s2base`, `--set 2`, from `~/Worktrees/valuation-build-test` at the bench head; app code identical to installed 1914d4e2). It doubles the companies for diagnosis and is the block-2 baseline in any case. No app change made.
CRM 06-01 re-run completed: Underweight, Unattractive, same as base (wrong, +21.8). Cycle 1 final: 88 rated runs (base 78), direction right at 63 sessions 49 of 75 (65%; base 45 of 68, 66%). Verdict unchanged: NEUTRAL.

### Set 2 baseline (label `s2base`, bench head = installed app code 1914d4e2, 2026-11-13)
100 runs, all exited cleanly. 65 reach a rating and a view; 35 stop at REVIEW. Stopped, every date: AXP, BAC, BKNG, NEE, PG, TJX, TMUS, XOM (4 each) and TMO (3). All are the evidence check ("insufficient"): BKNG no Net Income, NEE and TJX no Revenue at the latest quarter, XOM "no statement evidence filed by" the date, the rest a failed required check not yet read.
63 sessions: Attractive -2.2 (7 views), Fair +7.8 (6), Unattractive +2.2 (52; 19 below the market). Direction right 26 of 63 (41%). Valuation rank 0.16. 21 sessions: direction right 32 of 63.
Against set 1 (cycle1): direction right 49 of 75 (65%). Both lists together: 75 of 138 (54%). Unattractive calls then trailing the market: 38 of 57 on set 1, 19 of 52 on set 2, 57 of 109 (52%) together. 80% of set 2 views are Unattractive.
The weak signal from the free read (base multiple 30%+ below the top of own history) did not carry: on set 2 the Unattractive calls are wrong across every bucket. Views more than 30% below the price were right 5 of 7 (TXN, CSCO, JNJ mix); too few to use.
Reading: set 1's 66% was not skill that carries to new companies. Over three months, in this one period, the view is about a coin flip, and the standing lean to Unattractive (2b-9) cost on set 2. The ranking of companies by valuation is weakly positive on both lists (0.16). Limits: one market period, three-month horizon against cases priced one to two years out.

### Cycle 2: free test of the Unattractive lean (user: "go", 2026-11-13; no runs, no app change)
Script kept as `docs/loop/lean_test_2026-11-13.py.txt`. For each of 140 saved views with earnings cases (75 on set 1 `cycle1`, 65 on set 2 `s2base`; 36 companies) the return gap was recomputed with each case's multiple held at today's multiple on filed earnings, and with half the change, then read with the same band and scored at 63 sessions.
Both lists: as the app computed, Attractive/Fair/Unattractive 30/10/100, direction right 67 of 130 (52%), rank of gap against result +0.10. Half the change: 46/31/63, 54 of 109 (50%), rank 0.00. Multiple held: 71/28/41, 51 of 112 (46%), rank -0.12. Same order on each list separately (set 1: 58, 54, 48%; set 2: 44, 43, 42%).
Finding: removing the assumed fall in the multiple removes the lean (100 Unattractive down to 41) and makes the calls no better, slightly worse. The lean is not what makes the view wrong. The analysts' multiples carry a little information; price-follows-earnings carries none.
What this says about the yardstick: over three months in one period, no version of the view separates winners from losers. A valuation priced one to two years out cannot be tuned on it, and a change to how the view is formed could not be shown to help or hurt.

### Cycle 2, coverage on set 2: free read of the 35 stopped runs (user: "yes", 2026-11-14)
Required checks that stopped each company (every date unless noted), from the saved `evidence_quality` records:
- BKNG (4): core statements, "Missing or incompatible statements: Net Income".
- NEE (4): core statements, Revenue missing; also cash-flow perimeter.
- TJX (4): core statements, Revenue missing (quarter end 2026-05-02).
- XOM (4): "no statement evidence filed by" the date; nothing was read at all.
- AXP (4), BAC (4): obligation perimeter, "unrestricted cash is not established under the tags read"; BAC also cash-flow perimeter.
- PG (4): equity movement does not reconcile (noncontrolling interest, currency translation); lease principal payments.
- TMO (3): lease/equipment principal payments not established (the McDonald's case).
- TMUS (4): borrowings and equipment not established; filed liabilities sum not readable.
Grouping, by my reading and NOT yet reproduced: (1) a line the company files that the app does not read: BKNG, NEE, TJX, XOM, 16 runs; (2) cash for a lender or card company: AXP, BAC, 8 runs, same family as the JPM work; (3) a required category the filing does not state on its own: PG, TMO, TMUS, 11 runs, same family as the set 1 backlog and needing a loosened check.

### Plan for set 2 coverage written (2026-11-14, unapproved)
`~/Claude/2026-11-14-tradingagents-coverage-second-list-plan.md`: groups 1 to 3, decisions C1 to C4. Nothing built.

### Set 2 coverage plan approved (user, 2026-11-14: "use your recomendations for decisions")
C1 yes, C2 yes with its boundary, C3 yes, C4 install once at the end (asked for then). Plan copied to `docs/loop/2026-11-14-coverage-second-list-plan.md`. A goal to run it was written for the user to paste; the build has not started.

## Goal: set 2 coverage plan (started 2026-11-14, predecessor b30a95e4)

### Group 1, Exxon: cause found, NOT fixed, outside the plan (decision for the user)
Reproduced live: `get_financial_evidence("XOM", "2026-06-01")` raises "no statement evidence filed by 2026-06-01". Cause is not a lookup fault. On 2026-07-01 Exxon became a holding company: the ticker XOM now belongs to a new registrant, ExxonMobil Holdings Corp (CIK 0002115436, form 8-K12B filed 2026-07-01), whose first statements were filed 2026-08-03. Everything before that is filed under the old registrant, Exxon Mobil Corp (CIK 0000034088), which no longer carries a ticker. The SEC ticker table, the new registrant's filing index and the 8-K12B header carry no machine-readable link to the old registrant; the link exists only in the prose of the 8-K12B.
Effect: every past-date run stops (4 of 4), and a run today would also stop until the new registrant files its first 10-K (about February 2027), because no annual report exists under the new registrant.
Why not fixed here: reading the old registrant's filings as the same company needs a stated link between two registrants: either a small hand-kept table (successor CIK, predecessor CIK, date) or reading the link out of prose. That is a new commitment about which filings count as a company's own, not "read the line the company files". Recorded for the user's decision; recommendation: a hand-kept table with the 8-K12B accession as its source, one row, checked by test.

### Group 1: Booking, NextEra, TJX (commit 2fc3ae11; tests `tests/test_set2_filed_labels.py`)
Reproduced live against each company's filed data, test first.
- Booking: its 10-Q and 10-K carry no NetIncomeLoss; the income statement line is NetIncomeLossAvailableToCommonStockholdersBasic (Q1 2026 1,083m; FY2025 5,404m, equal to the NetIncomeLoss in its proxy). New derivation `income_available_to_common_without_other_claims_v1`: that income is net income only when the filer has tagged no preferred dividend, no participating-security allocation and no noncontrolling interest in the three years before the date, and states no consolidated profit for the period. A filed NetIncomeLoss is never replaced. Replayed by the lineage check.
- NextEra: revenue line is RegulatedAndUnregulatedOperatingRevenue (Q1 2026 6,701m). TJX: RevenueFromContractWithCustomerIncludingAssessedTax (Q1 14,323m). Both are read only when the usual revenue labels give the filer no revenue at all, one label at a time, the total operating revenue line first (NextEra's contract revenue, 6.1bn, is part of its 6.7bn). Never mixed with a usual label.
- Changed on purpose: `tests/test_peer_revenue_tags.py` asserted the tax-inclusive line was never read outside peer mode. It is now read for a filer with no other revenue line (TJX); beside a usual label it is still never used. The source label stays on the fact.
Confirming runs (label `s2g1`, 2fc3ae11): Booking 4 of 4 pass the evidence check and end Hold with no view: the analyst proposed no cases because Booking's share split makes filed per-share earnings and the price incomparable ("split-incompatible share and earnings bases"). Not fixed here; a split adjustment of filed per-share figures is a separate change. NextEra 4 of 4 now pass core statements and stop only at cash spending (group 3). TJX: see below.

### Group 2: Bank of America, American Express (commit c6507cd9; tests `tests/test_set2_lenders.py`)
Cause was not cash. JPMorgan passes because the app treats a recognised bank's net-debt and cash-spending checks as advisory, and it recognised a bank only by the RevenuesNetOfInterestExpense label on a revenue figure it had read. Bank of America files revenue as Revenues; for American Express the contract-revenue label was read first. The rule already named us-gaap:Deposits as a bank mark, but the deposits line was never read. Fix: the deposits balance is read (no empty row for a filer without one), so both are recognised as banks. Also found and fixed: American Express's revenue was being read as 10.5bn (contract revenue) when its top line is 18.9bn (revenue net of interest expense); a filer that states revenue net of interest expense now has that as its revenue, and the contract line never stands in for it. JPMorgan's figures are unchanged (read live).

### Group 3 rule (commit d3702bbe; tests `tests/test_missing_figure_not_used.py`)
`settle_missing_figures` in the Evidence Check step. A run stopped only because net debt (`obligation_perimeter`) or cash spending (`cash_flow_perimeter`) is unavailable has its valuation cases priced; it continues only when at least one case priced and every priced case is an earnings case. Then the two checks are advisory and the evidence notes say "Net debt / Cash spending is not established and no figure in this decision uses it" with the filing's own gap. A revenue case, no priced case, a contradiction ("fail"), or any other failed check: the run stops as before, and the stop says why. Nothing is estimated. Direct callers of the gate (the screen command) still see the stop; only the full run settles it.
Known limit, recorded: the screen command will still say such a company stops, although a full run may now rate it.
Suite 4,907 passed; ruff clean.
TJX confirming runs (`s2g1`): 4 of 4 reach a rating and a view (Underweight, Unattractive; gaps -15.6, -13.1, -16.5, -6.2).

### Confirming runs for groups 2 and 3 and the first list's backlog (label `s2g3`, d3702bbe, 36 runs, all exited cleanly)
Rated 30 of 36.
- Bank of America 4 of 4 (Overweight, Hold, Underweight, Underweight). American Express 4 of 4 (Underweight, Hold, Hold, Overweight), recognised as banks.
- Under the group 3 rule, every priced case an earnings case: Procter & Gamble 4 of 4, Thermo Fisher 4 of 4 (the 08-03 run needed no rule), T-Mobile 4 of 4, NextEra 3 of 4, Pfizer 4 of 4, Caterpillar 05-01, McDonald's 08-03, DOCN 05-01 (the analyst valued it on earnings that day).
- Still stopped, as the rule requires: DOCN 06-01, 07-01, 08-03 ("a revenue case in this decision rests on it"); McDonald's 06-01 and 07-01 ("no valuation case priced": the analyst's three cases were refused because its revenue, margin and share count did not reproduce its own earnings forecast); NextEra 08-03 (a second check: "Primary filing at latest statement date unavailable").
- The report names the missing figure: the Evidence section prints "Cash spending / Net debt is not established and no figure in this decision uses it: <the filing's gap>", and the body carries "Coverage limit: ...".
Found in these runs and fixed (test first, `tests/test_price_anchor_without_cash.py`): American Express reports had no value against the price. Its last tagged cash balance is 2023-09-30, the price record was asked to reach back to it and could not. A cash balance older than the latest earnings year is no longer the anchor. Suite 4,908; ruff clean.

### Closing proof, first list, one date (label `s1end`, 2026-06-01, 25 runs at 700c63d4, against `cycle1`)
All 25 exited cleanly. Rated 23 (cycle1 22): Pfizer now rated under the group 3 rule. With a view 21 (20). Still stopped: DOCN and McDonald's. Of the 20 companies with a view both times, 3 views moved (Netflix Attractive to Fair, PepsiCo Unattractive to Fair, Verizon Unattractive to Fair); PepsiCo and Verizon also moved between the baseline and cycle 1 with no code change near them. JPMorgan, whose revenue label order changed, is unchanged (Underweight, Unattractive). No rating was lost.

### Closing proof, second list (label `s2end` at 700c63d4 against `s2base`; 100 runs, all exited cleanly)
Rated 95 of 100 (baseline 65). With a view 91 (65). No rating and no view lost.
- Now rated: TJX 4, Bank of America 4, American Express 4, Procter & Gamble 4, Thermo Fisher 4, T-Mobile 4, NextEra 3; Booking 4 as Hold with no view.
- Under the group 3 rule (evidence note printed, every priced case an earnings case): NextEra 05-01, 06-01, 07-01; Procter & Gamble all four; Thermo Fisher 05-01, 06-01, 07-01; T-Mobile all four. 14 runs.
- Still stopped, 5: Exxon all four (registrant succession, not fixed, user's decision); NextEra 08-03 ("Primary filing at latest statement date unavailable", a second required check).
- Already-rated views: 11 of 65 moved (17%). Checked run by run: for all 65 the filed facts, the required-check results and the price record are identical in `s2base` and `s2end`, so no code change reached them; the movement is run-to-run variance. This is the first measure of that variance on the second list (first list: about one in ten).
- Outcomes at 63 sessions: direction right 40 of 83 (48%; baseline 26 of 63, 41%); valuation rank 0.15 (0.16). Coverage work does not make views right, as the plan said.
Final state of the goal. Second list: 35 stopped runs, 30 now rated, 5 stop with recorded reasons. First list backlog (12 runs: the plan's 11 plus McDonald's 08-03): 7 rated (Pfizer 4, Caterpillar 1, McDonald's 08-03, DOCN 05-01), 5 stop (DOCN 3 on a revenue case; McDonald's 2 with no case priced). The first-list backlog was confirmed at d3702bbe; only its 06-01 date was re-run at the final commit.
Deferred, not built: Exxon predecessor link; Booking split adjustment of filed per-share figures; NextEra 08-03 filing lookup; the screen command still reports a stop for companies a full run now rates; the "no figure uses it" note is in the Evidence section, not beside the rating.

### Identical re-run on the second list (label `s2rep` at 700c63d4, the 65 already-rated runs; all exited cleanly)
Run to measure the closing bar "already-rated views must not move more than identical re-runs do", which the closing proof above had asserted without a same-code measure.
- Identical code, `s2end` against `s2rep`: 10 of 65 views moved (15%); 4 ratings moved. Filed facts identical in all 65.
- Code changed, `s2base` against `s2end`: 11 of 65 views moved (17%); 5 ratings moved.
- `s2base` against `s2rep`: 5 of 65 (8%).
The change moves views no more than repeating the same code does (11 against 10), and six of the eleven that moved between baseline and closing moved back on the repeat (Oracle 05-01, Intuit 06-01, Travelers 06-01, Apple 07-01, Costco 08-03, Sherwin-Williams 08-03). The bar is met. No rating or view was lost in the repeat.
Finding for the loop: on this list about one view in seven changes between identical runs, concentrated in a few companies (Eli Lilly on all four dates, Oracle, Lockheed Martin). A single run of those companies is not a stable view.

### Booking: why Hold with no view is the honest result (checked against its filed figures, 2026-11-14)
Booking split its shares 25 for 1 in early 2026. Filed, as of the run dates: FY2025 diluted EPS 165.57 on 32.6m diluted shares (10-K filed 2026-02-18, before the split); Q1 2026 diluted EPS 1.36 on 794m shares (10-Q filed 2026-04-28, after it); cover shares 31.7m then 774.9m. The price record is split-adjusted (close 169.63 on 05-01). The earnings case is anchored on the latest filed annual EPS, 165.57, which is on the old share basis; no restated annual figure is filed by any of the four dates, and the filing carries no tagged split ratio. On 05-01 to 07-01 the analyst proposed no case ("valuation needs a split-consistent baseline"); on 08-03 it proposed one at 9.52 and the existing guard refused it ("outside 0.1x to 10x of the source baseline 165.57; unit scale mismatch suspected").
A valuation would need the annual EPS restated by the split ratio. That figure is not filed, so producing it is an adjustment the plan forbids here ("never fill in, estimate or assume a figure"). The run passes every evidence check and the agents reach Hold on the research; code prints no value against the price. Recorded as rated without a view; the split adjustment stays a separate decision for the user.

### Identical re-run on the first-list date (label `s1rep`, 2026-06-01, 25 runs at 700c63d4; all exited cleanly)
- Identical code, `s1end` against `s1rep`: 3 of 21 views moved (PepsiCo, Pfizer, Verizon); 2 ratings moved. Filed facts identical in all 25. Rated 23 and with a view 21 in both.
- Code changed, `cycle1` against `s1end`: 3 of 20 views moved (Netflix, PepsiCo, Verizon); 1 rating moved.
- `cycle1` against `s1rep`: 1 of 20 (Netflix). PepsiCo and Verizon moved back on the repeat.
The change moves first-list views no more than repeating the same code does (3 against 3). The only company whose filed facts differ between `cycle1` and `s1end` is JPMorgan (the deposits line is now read and its revenue is taken from one label); its rating and view are unchanged in all three runs (Underweight, Unattractive). The bar is met on both lists.

### Installed 42ba23ce: second-list coverage build (user: "Approve those", 2026-11-14)
Staging fast-forwarded 1914d4e2 -> 42ba23ce, CI green first run (43654281879). Launcher on `claude/installed-42ba23ce`; 38 focused tests pass there; CLI starts. Production stays 268ffcf3. Also approved: short plans for the Exxon registrant link and the Booking split restatement (plans first, not built), and block 2 of the loop on view stability, starting with a free read of why Eli Lilly, Oracle and Lockheed Martin flip.

### Block 2, view stability: free read of identical runs (`s2end` against `s2rep`, 65 pairs, 2026-11-14; no runs, no code)
- The return gap itself moves: median 3.1 points between identical runs; more than 5 points in 21 of 65; more than 10 in 9. The test portfolio's Fair band is 5 points and 35 of 65 gaps sit within 10 points of zero, so many runs sit beside a line. Code's own reading flips in 11 of 65.
- Number of cases: when one run prices three cases and the other two (7 pairs; the upside case dropped), the gap moves a median 13.5 points, against 2.7 when the count is the same (58 pairs). Two-case runs are 10 of 156.
- The manager's view against code's reading: differs in 14 of 152 runs, always more negative than the arithmetic (Attractive read as Fair 6, as Unattractive 3; Fair read as Unattractive 5).
- Of the 10 view flips: 4 code's reading changed, 4 the manager's view changed with the same code reading, 2 the case count changed.
- Eli Lilly, Oracle, Lockheed Martin: all three effects. Lilly's base multiple ranges 32 to 40 and its upside earnings 36 to 55 across runs of the same date.
Noted, not checked: Oracle's closes read 172 (05-01), 248 (06-01), 142 (07-01).
Plans written for the user, unapproved: `~/Claude/2026-11-14-tradingagents-exxon-booking-plans.md`.

### Approved 2026-11-14 ("follow your recomendatiosn for 1-3"): Exxon link, Booking restatement, block 2 starts with the dropped upside case
Plan copy: `docs/loop/2026-11-14-exxon-booking-plans.md`. Bench only; nothing installed.

### Exxon registrant link (commit 247cf11e; tests `tests/test_registrant_link.py`)
`tradingagents/dataflows/registrant_links.json`, one row (successor 0002115436, predecessor 0000034088, effective 2026-07-01, source the 8-K12B). `as_registered(cik, as_of)`: before the change date the company is read, whole, from the registrant it then was; used at every registrant lookup (figures, filings, issuer identity, peers). Proof required each time: both registrants file the same total assets and equity at the predecessor's latest year end (448,980m and 259,386m at 2025-12-31, read live). The evidence carries a line naming the predecessor and the source filing.
Runs (label `xom1`): 05-01 and 06-01 now rated (Underweight, Unattractive, gaps -44.8 and -48.6). 07-01 and 08-03 still stop.
NOT done, and larger than the plan's estimate: dates on or after the change, which includes a run today. They need figures and reports from both registrants in one evidence package, and the registrant is fixed into the identity and source checks in about eight places. Until that is built, or until the new registrant files its first annual report (about February 2027), Exxon stops on those dates. For the user's decision.

### Booking split restatement (commits 89688fb4, 2c3b37b5; tests `tests/test_split_restatement.py`)
Detection from the filings: one period's diluted shares filed on two share counts (Q1 2025: 33,093,000 filed 2025-04-29, 827,000,000 filed 2026-04-28). Confirmation: the price record's split between the last old-basis filing and the first new-basis one (25, on 2026-04-06), within half a percent of the filed ratio. Then per-share figures and share counts filed before the first new-basis filing are restated (FY2025 diluted EPS 165.57 to 6.6228; shares 32.639m to 815.975m); the filed figures stay as "(before split)"; net income and balances untouched; lineage replays. An earnings case may rest on a restated annual figure. The price comparison accepts a split after the balance date when it is exactly the one the evidence is restated for and happened before the refiling. Refused, with a note, when the price record does not confirm.
Runs (label `bkng1`, before the comparison fix): 4 of 4 priced cases and reached a view (Underweight/Unattractive three times, Hold/Fair once); no value against the price until 2c3b37b5. Re-run in `up1`.

### Block 2, change 1: the upside case (commit 9506fdc4; test `tests/test_upside_case_asked_for.py`)
Cause read from 221 priced runs: 10 priced two cases; in 9 the analyst submitted a base and a downside and no upside, as its instruction allowed ("an upside case when one is supportable"). Wording changed to ask for all three together, leaving the upside out only when none can be stated, with the reason. One pinned-wording test updated. Suite 4,923; ruff clean.
Measurement started at 2c3b37b5: labels `up1` and `up2`, the 65 rated company-dates of the second list twice on the same code (plus Booking's four in `up1`). To read: two-case runs (10 of 130 before), view flips between the two passes (10 of 65 before), and that no rating or view is lost.

### Measurement of the upside change: cut short by the ChatGPT plan's usage limit (2026-11-14)
`up1` and `up2` at 2c3b37b5. 45 of 134 runs completed; the other 89 exited with "The ChatGPT user has reached their Subscription Sharing usage limit". No run was sent to OpenRouter. The day's use to that point: about 560 runs on the plan.
Completed in both passes: 20 of the 65 pairs, plus Booking's four.
- Booking (`up1`, final code): 4 of 4 with three cases, a view and a value against the price: Underweight/Unattractive (gaps -5.0, -7.9, -10.6) and Hold/Fair (-1.1). Was Hold with no view on all four.
- The 20 pairs, same pairs before and after: two-case runs 2 of 40 before, 0 of 40 after. View flips between identical passes 3 of 20 before, 3 of 20 after. Gap movement between identical passes: median 3.3 points before, 1.6 after; over 5 points 7 before, 3 after. Rated and with a view 20 of 20 in every pass. Views after: 24 Unattractive, 11 Fair, 5 Attractive (before: 31, 4, 5).
Not a verdict: 20 pairs is too few, and the companies that dropped the upside before (Oracle 06-01, Intuit, Johnson & Johnson, Abbott, Texas Instruments, Lockheed 08-03) are mostly among the runs that did not complete. To finish: re-run the 45 missing pairs in each pass once the limit resets (same labels; only the missing ones).

### User decisions 2026-11-14 ("Follow your recommendations 1-4")
1. Finish the upside measurement after the plan's limit resets, re-running only the missing runs; no OpenRouter. A background job probes with one needed run every 30 minutes (at most 30 hours), then runs the rest four at a time.
2. Run volume: the user set no figure. Working ceiling adopted by me until they say otherwise: about 250 runs a day on their plan, so their own use is not crowded out. A full 100-run pass plus targeted runs fits; two full passes in a day does not.
3. Exxon dates from 2026-07-01 on: left until its first annual report under the new registrant (about February 2027).
4. Install waits for the finished measurement, so Booking, Exxon and the upside change go in on one verified commit.

### Upside change measured (labels `up1`, `up2` at 2c3b37b5, 65 pairs twice; finished 2026-11-15 after the plan's limit reset; all 130 runs saved)
Against the same 65 pairs before (`s2end`, `s2rep`). Filed facts identical before and after in all 65.
- Two-case runs: 9 of 130 before, 0 of 130 after. No run without a priced case. No rating or view lost (65 rated, 65 with a view in each pass).
- Movement of the return gap between identical passes: median 3.1 points before, 2.0 after; over 5 points 21 before, 14 after; over 10 points 9 before, 8 after.
- View flips between identical passes: 10 of 65 before, 14 of 65 after. Rating flips 4 before, 7 after. Code's own reading flips 11 before, 10 after.
- Views: Unattractive 105 to 95, Fair 16 to 21, Attractive 9 to 14 (of 130). The manager's view differs from code's reading 14 before, 9 after.
- Direction right at 63 sessions: 24 of 58 and 22 of 56 before; 26 of 55 and 23 of 54 after.
Verdict: the change did what it was aimed at (no lopsided two-case valuation, a steadier gap, a smaller lean to Unattractive) and did NOT make views steadier; flips are no lower, and the difference (10 against 14) is inside what 65 pairs can show. Eleven of the fourteen flips are four companies: Eli Lilly 3, Lockheed Martin 3, Oracle 3, Apple 2. Dropped cases were not the main cause of flips; nearness to the band lines and the spread of the analyst's assumptions for those companies are.

### Installed d0769ae5 (user: "Yea to both", 2026-11-15)
Staging fast-forwarded 42ba23ce -> d0769ae5, CI green first run (43678654435). Launcher on `claude/installed-d0769ae5`; 38 focused tests pass there; CLI starts. Production stays 268ffcf3. In: Booking split restatement, Exxon registrant link (dates before 2026-07-01), the upside-case wording.

### Block 2: free read of the companies that flip (four runs of each of 65 company-dates: `s2end`, `s2rep`, `up1`, `up2`; no new runs)
Flippers (three or more extra views across the four runs): Eli Lilly, Lockheed Martin, Oracle, Apple. Steady (none or one): ten companies.
- Distance of the return gap from the nearest view line: flippers 3.3 points on average, steady 13.7. This is the main difference.
- Spread of the gap across the four runs: flippers 14.1 points, steady 7.1. Base EPS spread 5.3% against 3.4%; base multiple spread 5.6% against 3.1%.
- Assumed EPS growth over the last filed year: flippers +40%, steady +16%. Lilly's filed EPS is 22.95 and its base forecasts run 32 to 43; Lockheed's filed 21.49 is a depressed year and forecasts run 28 to 31. Where the last filed year is a poor guide the forecast is a wide judgement.
- No outside estimates reach the analyst on past dates ("Historical Yahoo expectations unavailable").
Finding about the loop's own set-up: the made-up test portfolio runs with a Fair band of 3 points (the app default), and the user's own file is set to 15. Re-reading the same saved gaps with other bands, code-reading flips between identical runs: band 3, 10 to 11 of 65; band 5, 17 to 19; band 10, 5 to 13; band 15, 5 to 7; band 20, 2. At 15 points about three readings in four are Fair. So the loop has been measuring stability and the lean on a band five times tighter than the one the user decides with.

## Two-loop run (user, 2026-11-15): 10 changes, two lists, delta measured start to end
Plan and rules: `docs/loop/two-loop-run.md`. Set-up before the start measurement: the test portfolio's Fair band is 15 (the user's own; decided by "follow all your recommendations"); set 3 drawn up (`outcome_set_3.json`: NVDA AVGO AMD IBM NOW MRK ABBV AMGN MDT WFC CB MS PM MDLZ CL AMZN TGT RTX GE FDX COP DUK LIN PLD T); `scripts/outcome_until_done.py` repeats the outcome check and waits out the plan's limit. The earlier working ceiling of 250 runs a day is replaced by the user's instruction not to stop; the plan's own limit is the ceiling.

### Loop A, changes A1 to A4 (bench; suite 4,931, ruff clean)
- A1 `e548be1f` NextEra: SEC's companyfacts file ends at March 2026 although the June and September 10-Qs are filed, so 08-03 and any run today stopped ("Primary filing at latest statement date unavailable"). `_with_unindexed_filings`: a 10-Q/10-K in the filer's submissions, filed by the date, with a report date after the newest balance date in companyfacts, has its own undimensioned us-gaap figures read from the filing's XBRL instance (at most three, newest first), each row sourced to the filing. Unreadable filing: nothing added, named. Read live: latest balance 2026-06-30 as of 08-03, 2026-09-30 as of 11-14. Runs `a1`: NEE 07-01, 08-03, 11-13 all Underweight/Unattractive.
- A2 `2c0c51b8` McDonald's: its diluted share count is tagged 716.4 (millions, unscaled). The build check scaled the analyst's correct build (28.2bn x 32% / 711m = 12.69) by filed shares over build shares, got 0.00, and refused all three cases. Where filed net income per filed diluted share is not within half to double the filed EPS, the filed parts are not set beside the build ("untied"); the build is still checked against its own stated forecast. No filed figure altered.
- A3 `0057d5fc` screen command: it called a company "stops" on any non-pass check, although a run rates banks/insurers and companies stopped only by net debt or cash spending. It now uses the run's own rule: pass, "can be analysed on earnings cases only", or stops. One test's expectation changed to match.
- A4 decision card: "Left out of this valuation: ..." printed beside the valuation when the evidence carries a not-established note; unchanged otherwise.
- Oracle's closes (172, 248, 142) verified against the daily record: real. No change.

### Two-loop run: A5 and loop B built (bench; suite 4,942, ruff clean)
Start numbers and the full list are in `docs/loop/two-loop-run.md`. In short:
- A5 `61c56c8e`: the manager was never told the width of the Fair band the caller sets. One sentence now states it and that a missing figure is not by itself evidence against the stock. Found at band 15: on set 3 the manager called 16 of 82 stocks Unattractive where its accepted cases read Fair, all rated Underweight; those then beat the market by 1.6 points on average.
- B1 `992973f0` Chubb: the two-currency dividend tag raised "ambiguous" and no evidence was read (my regression from 2026-11-13). Left out and said.
- B2 `f3ec3873` Morgan Stanley: total equity including outside owners (115,384m) is used when it differs from parent equity (114,286m); the balance closes exactly. Read live; JPM, GS, MSFT, RTX, WMT unchanged.
- B3 (commit before 594ac53a): at band 15, 32 of 51 Fair stocks not held on set 2 and 21 of 33 on set 3 were rated Underweight, with reasons that restated the valuation. Rule added beside "Fair at standard weight is a Hold": a Fair stock that is not held is a Hold unless a portfolio reason is named; told before, asked once, code never changes the rating.
- B4 `446974ea` Duke: document ceiling 16 MB to 24 MB. B5 Target: filing request budget 10 to 16, 90 to 150 seconds.
- For the user, not built: IBM's 1m balance residual (loosens a required check).

### Two-loop run finished: 10 changes, measured start to end (2026-11-15)
Detail and every label in `docs/loop/two-loop-run.md`. Final code `79ae8a49`; suite 4,945; ruff clean; bench only.
Start (`start2`, `start3`, app code = installed d0769ae5, test band 15) to end (`end2` at ad731c1a, `end3` at the final commit), 200 runs each side: rated 180 to 194; with a view 179 to 192; Underweight or Sell 137 to 50; Hold 30 to 131; the manager's view differs from code's reading 39 of 172 to 2 of 189; Fair views rated Underweight 57 to 8; direction right among views that took a side 43 of 91 (47%) to 25 of 50 (50%): 57% to 70% on set 2, 39% to 37% on set 3. No rating lost on either list.
Follow-ups found by the confirming runs and fixed inside the run: Morgan Stanley's 10-Q in an older filing list; Chubb's case dated on a stale cash balance; a regression of A1 on Prologis (a filing for two registrants), fixed so such a filing is skipped and named.
Left open: IBM's 1m balance residual (would loosen the balance-sheet check; the user's decision); Prologis 08-03; Exxon from July 2026; FedEx 05-01 with no view. Accuracy is unchanged within what these samples can show; the six-month re-read in February 2027 remains the test of it.

### Installed db0ee20e (user: "Ok" to "install what's built, and stop the loop until February", 2026-11-15)
Staging fast-forwarded d0769ae5 -> db0ee20e, CI green first run (43726619716). Launcher on `claude/installed-db0ee20e`; 33 focused tests pass there; CLI starts. Production stays 268ffcf3.
The improvement loop is PAUSED until the six-month re-read (the 2026-05-01 runs reach 126 trading sessions in early February 2027). Reason, agreed with the user: three measurements show the view does not predict three-month results, and more coverage or consistency work will not change that.

### Free test: does ranking companies by the app's valuation separate winners from losers? (saved runs only)
Within each date, companies sorted by the app's return gap; cheapest third against dearest third; result against the market over 63 sessions.
- Set 1 (`base`, `cycle1`): cheapest third ahead by 7.1 and 3.0 points; ahead on 4 of 4 and 3 of 4 dates.
- Set 2 (six labels): ahead by 1.1, 5.5, 2.1, -0.2, 4.4, 4.0 points; ahead on 3 or 4 of 4 dates in five of six.
- Set 3 (`start3`, `mid3`, `end3`): -0.3, 0.7, -0.8 points. Nothing.
Rank correlation between gap and result: 0.03 to 0.17 on sets 1 and 2; about zero on set 3.
Reading: a weak tilt on two lists, absent on the third. Not strong enough to act on, and the labels within a list are repeats of the same companies, so this is three observations, not eleven. To be re-read at six months with everything else.

## Loop restarted on a target that can be read in the report (user, 2026-11-15)
Plan: `~/Claude/2026-11-15-tradingagents-valuation-footing-plan.md`, approved the same day ("Yea to everything"), with one change by the user: the weekly logbook run asks for approval before it starts. The pause until February still holds for changes aimed at accuracy; this work is judged by whether a named weakness is gone from the reports and whether identical runs agree more.

### Part 1: weekly logbook (`229d6741`)
`scripts/logbook.py run|skip|status`: this week's list (the three lists take turns by ISO week) as of the last weekday, every analyst, label `fwd`, the made-up portfolio. Entries in `~/.tradingagents/loop/logbook.jsonl`; a week with no entry reads as missed; nothing is back-filled. Read with `outcome_check.py report --label fwd`. `outcome_check.run` takes the analysts as an argument (default unchanged).
Runs from the frozen copy `~/Worktrees/loop-runs` (detached at `229d6741`: app code identical to the installed `db0ee20e`). When a new version is installed, move that copy to the installed commit.
Scheduled task `tradingagents-weekly-logbook`, Saturdays about 09:00 local, in the Claude desktop app: it ASKS first and runs only on a yes; on a no it records the week as skipped. The app must be open.
First week started 2026-11-15 (as of 2026-11-13, list 2).

### Part 2, step 1: free read of the 200 end-of-run reports (`end2`, `end3`) and 12 focused D1 scores
What each earnings case rests on (194 runs, 581 cases):
- The own price-to-earnings record never has more than 3 year ends (2 in 23 runs, none in 8). 45 of 50 companies hold five years of filed annual diluted EPS; the closes were only requested at dates that are also a filed revenue quarter.
- 46 of 49 companies hold diluted EPS for months after the last fiscal year. None of it was set beside a forecast for a later year, and every base case forecasts a later year. "The latest close is N x filed earnings" used the last fiscal year, a median 6 months old (over 9 months in 13%).
- Base multiple below today's multiple in 89% of base cases; below the lowest point of the record in 31%. Base forecast EPS a median 15% over the last filed year; over 30% in 25%.
- No outside estimates on any past date.
Lockheed Martin 2026-08-03 as the worked case: filed 2025 EPS 21.49 (a charge year), first half 2026 filed at 14.38 against 8.75; the last four filed quarters come to 27.12. The report said the close was 27.3 x filed earnings; on the last four quarters it is 21.6 x. The base forecast of 31.41 read as 46% growth; it is 16% over the last four quarters.
Focused D1 (valuation and expected returns), one fresh evaluator per report, TAE-1.1-loop1, set 2 and set 3 at 2026-08-03: LMT 6.8, LLY 6.0, ORCL 6.4, AAPL 7.2, HD 7.0, KO 7.0, NVDA 6.4, MRK 6.4, WFC 6.9, AMZN 6.8, GE 6.3, DUK 6.6. Mean 6.65.
Findings counted by me from the 12 records:
- Case forecasts or multiples with no anchor (newest filed earnings, a longer record, peers or outside estimates): 12 of 12. Of these the stale or distorted starting year is named in 6 (AAPL, LMT, AMZN, GE, KO, MRK).
- Equal one-third scenario weights with no stated reason: 12 of 12.
- The price-alone return gap printed wrongly on the decision card: 10 of 12. REPRODUCED from saved figures: the sentence printed the gap that already includes the dividend (LMT -2.8) and called it the price alone (-5.0).
- A return far from the required return called "close to" it: 6 of 12 (a code-written note from when the band was 3 points; at 15 it described gaps of 9 to 13 points).
- Six-month horizon joined to a 2027 value only by discounting: 11 of 12. Funding outside every case: 9 of 12. Executive summary calls the adopted case "validated": 4 of 12.

### Part 2, steps 2 and 3 built (bench, one commit after `229d6741`; suite 4,962, ruff clean)
- `earnings_anchor.since_last_year`: the longest single-valued stretch of the same metric filed after the base year, the same months a year earlier, and the last four filed quarters (year + those months - the same months a year earlier). Stated only from single filed values; labelled as not adding exactly. Printed beside a case whose forecast is for a later year ("Filed since that year: ..."), and the forecast is set against it.
- `calculate_earnings_history`: `today_trailing` and a summary sentence giving the close as a multiple of the last four filed quarters beside the last filed year. `multiple_reference` prints both.
- `valuation_reference_flow._quarters`: asks for the close at each fiscal year end with filed annual diluted EPS inside five years, beside the revenue quarters, within the vendor bound of 24 dates.
- The analyst is asked to measure its forecast and multiple from the newest filed months as well.
- Two code-written sentences corrected (found by the evaluators, outside the plan's two steps, both wrong statements in the report): the price-alone gap now prints the price-alone figure; the Conditional Hold note states the distance from the required return and the band instead of "close to".
- One existing expectation changed on purpose (`test_earnings_anchor.py`): a later-year forecast now carries the newer filed quarter.
Not built, recorded: scenario weights (12 of 12), the horizon bridge, funding in the cases, "validated" in the executive summary.

### Logbook, first week and a correction (2026-11-15)
Week 2026-W46: 25 of 25 saved (list 2, dated 2026-11-13, every analyst). Ratings Hold 15, Underweight 5, Overweight 4, REVIEW 1; views Fair 18, Unattractive 3, Attractive 2, none 2.
Fault in my set-up: dating the run on the Friday before made every run historical to the app, so all 25 had "Historical Yahoo expectations unavailable". Fixed in `b46f7333`: a logbook run is dated on the day it runs, and `lookback_outcomes.closes_from` starts at the last session on or before the run's date (unchanged for a trading day). Confirmed live: KO as of 2026-11-15 got 8 estimate rows with a retained snapshot, price session 2026-11-13.
Week W46 is left as it is (no outside estimates); recommended to the user, their call whether to redo it.
The frozen copy `~/Worktrees/loop-runs` is on the local branch `claude/logbook-runs` (`772c2b2f` = installed app code + the logbook scripts; no app change). On the next install, rebuild that branch from the installed commit plus the logbook scripts if they are not yet in it.

### Valuation footing: measured against its pass rule (2026-11-15)
Code under test `30f56b62`, run from `~/Worktrees/valuation-build-test`. All on 2026-08-03, 50 companies (lists 2 and 3), two identical passes a side. Before = installed `db0ee20e` (`end2,end3` against `fb2,fb3`); after = `va2,va3` against `vb2,vb3`.

| | Before | After |
|---|---|---|
| Rated | 48 and 48 | 48 and 48 |
| Views (Fair / Unattractive / Attractive / none) | 39/6/3/2 and 41/5/2/2 | 40/6/2/2 and 41/6/1/2 |
| View flips between passes | 2 of 48 (NVDA, TGT) | 5 of 48 (AMD, AVGO, FDX, MRK, NVDA) |
| Rating flips | 5 | 6 |
| Return-gap movement, median / mean | 1.9 / 3.5 points | 2.4 / 4.0 points |
| Moved over 5 / over 10 points | 8 / 4 of 47 | 11 / 3 of 47 |
| Base EPS differs, median | 1.7% | 2.8% |
| Base multiple differs, mean | 3.3% | 2.6% |

Twelve focused D1 evaluations, same companies, fresh unprimed evaluators (LMT, LLY, ORCL, AAPL, HD, KO from `va2`; NVDA, MRK, WFC, AMZN, GE, DUK from `va3`): mean 6.65 to 6.98; ten up, two down (AAPL 7.2 to 6.8, AMZN 6.8 to 6.3). One evaluator per report, so a single score moves by a few tenths on its own.

| Complaint | Before | After |
|---|---|---|
| Inputs (forecast or multiple) with no anchor | 12 | 10 (none in LMT, DUK) |
| of which a stale or distorted starting year is named | 6 | 0 |
| of which the multiple is called asserted or unjustified | not split | 5 (ORCL, HD, MRK, AMZN, GE) |
| Price-alone gap misprinted | 10 | 0 |
| "Close to the required return" for a large gap | 6 | 0 |
| Equal one-third weights unjustified | 12 | 12 |
| Horizon not bridged | 11 | 11 |
| Funding outside the cases | 9 | 9 |

Against the rule: (1) unsupported-multiple or stale-year reports fall by half: NOT MET on the broad count (12 to 10); met for the stale year alone (6 to 0). (2) valuation moves less and views flip no more often: NOT MET (2.4 against 1.9; 5 against 2). The difference is inside what 48 pairs can tell apart, but it is not an improvement. (3) no rating lost: met. (4) not pushed to Fair: met.
Result: the footing change (trailing earnings, five-year record, analyst wording) does not pass and by the rule comes out. The two sentence corrections are separate defect fixes and their complaints are gone (10 to 0, 6 to 0). Nothing is installed; what to keep is the user's decision.

### Footing change taken out; weights read (2026-11-16)
User decided: keep the two sentence fixes only. `7648ecf9` restores the six footing files to their state before `30f56b62` and removes its two tests; suite 4,954 passed, ruff clean. App code against installed `db0ee20e`: `output_validation.py` and `scenario_decision.py` only. Not installed. Logbook week W46 stays as it is (user's decision).
Free read for the next candidate (equal weights, 12 of 12): the manager gave one third each in 192 of 192 runs. On 94 runs with three accepted cases: base 50/25/25 changes 3 views; base only 6; half on the downside 20 (gap about 7 points down); half on the upside 11 (about 7 up). Upside and downside sit evenly round the base (median skew -0.3%). Plan written, unapproved: `~/Claude/2026-11-16-tradingagents-scenario-weights-plan.md`.

### Installed 9ad3caa5; weights change built (2026-11-16)
User approved both. Staging and launcher at `9ad3caa5` (CI green; launcher branch `claude/installed-9ad3caa5`): the two sentence corrections and the logbook scripts. Production `268ffcf3`. The frozen logbook copy `~/Worktrees/loop-runs` (branch `claude/logbook-runs`) now sits at `9ad3caa5`; its old head is kept as `backup/logbook-runs-772c2b2f`.
Weights plan, option A, approved (`~/Claude/2026-11-16-tradingagents-scenario-weights-plan.md`). Built at `9368df42`, suite 4,949, ruff clean:
- No weights are asked for. `view_problems` needs none; one given anyway is ignored. The answer format drops `weight` and `weight_basis`.
- `summarize`: the valuation, value today, yearly return and gap are the accepted base case's (`basis: base_case`); with no accepted base case, the plain average (`basis: average`). The saved keys keep their `weighted_*` names. The range is every accepted case. `case_readings` states what each other case alone would read.
- Report and manager wording follow; the two weight requests in `retry_feedback` are gone; the brief no longer prints or asks to keep weights.
- Larger than the plan's "small": weights reached into 46 older tests and into the six-month event view. Those tests now set each scenario by the base-case price; `test_equal_weights_start.py` and `test_weight_basis.py` are removed with the rules they tested.
- Open for the user: the six-month event view (asked only when an earlier decision left open dated conditions; not_applicable in 73 of 73 loop runs checked) still works on outcome weights, now mixed against an equal count of the cases. It does not yet read from the base case.

### Weights change measured: did NOT pass; taken out (2026-12-02)
Runs stalled 2026-11-16 to 11-20 (ChatGPT plan refused: "Subscription Sharing usage limit"; 18 of 100 saved) and were finished 2026-12-02 from `9368df42`. Labels `wa2,wa3` / `wb2,wb3` at 2026-08-03 against the saved before pair `end2,end3` / `fb2,fb3`. All 50 rated in each pass; 48 read from the base case, 2 with no view, as before.

| Measure (two identical passes) | Before | After |
|---|---|---|
| View flips | 2 of 48 | 5 (TMUS, MRK, TGT, GE, NVDA) |
| Rating flips | 5 | 8 |
| Gap movement, median / mean | 1.9 / 3.5 | 1.8 / 3.4 |
| Gap moves over 5 / over 10 points (of 47) | 8 / 4 | 13 / 1 |
| Views differing before to after | | 2 of 50 (first pass), 3 of 50 (second) |
| Ratings lost | | 0 |

Twelve focused D1 scores (same companies): mean 6.89 (6.65 before the footing work). LMT 7.3, GE 7.2, HD/KO/DUK/WFC/MRK 7.0, ORCL/AMZN 6.8, AAPL 6.6, LLY/NVDA 6.5.
Complaints: unargued equal weights 12 to 0. New "the return is one case with no likelihoods" in 11 of 12 (all but GE), High in AAPL, ORCL, AMZN, MRK. Horizon not bridged 10 of 12; funding outside the cases 9 of 12. Seen in 7 and not checked against before: the report says in one place the values are undiscounted and in another rates on discounted values.
Against the rule: (1) weights complaint 6 or fewer: met (0); single-case complaint in no more than 3: NOT MET (11). (2) views flip no more often: NOT MET (5 against 2; the same 5 the footing change gave, so the before pair's 2 may be a low draw, but it is not an improvement); valuation moves no more: met. (3) no rating lost: met. (4) view shift under 6 of 94: met (5 of 100).
Result: the complaint moved from "weights nobody argued for" to "one case, no likelihoods". By the rule the change comes out: reverted in `53115761` (suite 4,954 passed, ruff clean). App code equals installed `9ad3caa5`. Nothing installed.

### Period-end wording fix (2026-12-13)
User decisions: weights stay as they are (2c-12 closed); fix the discounting contradiction.
Checked first: the contradiction is not from the weights work. Every report of the installed version carries it (100 of 100 across `end2,end3,wa2,wa3`). Three code-printed sentences ("Future values are undiscounted", "Future-period scenario values are not discounted to today", "No automatic near-term target or discounting is inferred") are each true of their own table and read as statements about the whole report, while the decision card rates on values brought back at the required return.
Fix: each sentence now says its values are at the period end, not brought back to today, and that any value today is on the decision card (`shared_valuation.py`, `mechanical_valuation.py`, `schemas.py`). Wording only; no figure, rating or calculation changes. Failing test first: `tests/test_period_end_wording.py` (3 tests, failed before, pass after). Suite 4,957 passed, ruff clean. Not installed; not yet seen in a live report or scored.

### Horizon statement: built, measured, PASSED (2026-12-13)
Plan `~/Claude/2026-12-13-tradingagents-horizon-statement-plan.md`, option A, approved with the horizon defined as the date the decision is due for review. `decision_context.horizon_basis` adds to the card's Horizon line: the horizon is when the decision is due for review, not a period the valuation forecasts; the valuation is a yearly rate from the close to the accepted cases' period end (date printed); no price is forecast for the review date. Printed only with an explicit horizon and a computed yearly return. The card is rendered only in `output_validation` after the manager has decided, so no agent sees it in the run: views cannot change and the 100-run pair was not needed. Tests `tests/test_horizon_statement.py` (4; written with the code, not seen failing first). Suite 4,961 passed, ruff clean.
Measured on twelve fresh runs (`hz2`: LMT LLY ORCL AAPL HD KO; `hz3`: NVDA MRK WFC AMZN GE DUK; 2026-08-03), which also carry the period-end wording fix. All twelve rated; views and gaps inside what identical passes differ by (largest gap move against `wa`: ORCL +13.3, MRK -5.9 crossing to Unattractive at the 15 band).
Twelve focused D1 scores: mean 7.03 (6.89 on `wa`, 6.65 before). LMT 7.4, HD 7.3, AAPL/LLY/WFC 7.2, ORCL/KO/DUK/GE 7.0, MRK/AMZN 6.8, NVDA 6.5.
Complaints: horizon not bridged 10 to 1 (HD, Low: the executive summary still ties the yearly gap to "the six-month horizon"); four reports credit the horizon handling as a strength. Report contradicts itself on discounting 7 to 0. No complaint about the new sentence. Equal weights unjustified back at 12 of 12 (weights left as they are, user's decision). Funding outside the cases 9 of 12. New this round, not acted on: cases anchored on the last full year and not reconciled to filed quarters (7), "validated" in the executive summary for a case whose arithmetic only was checked (6).
Against the rule: horizon 5 or fewer: met (1). New complaint in no more than 3: met (0). No rating lost, views inside normal movement: met. Result: passes. Not installed.

### Installed a8ba502b (2026-12-13)
User approved both installs. GitHub staging and the launcher (branch `claude/installed-a8ba502b`) at `a8ba502b`: the period-end wording fix and the horizon statement. `~/Worktrees/loop-runs` fast-forwarded to the same. Production `268ffcf3`, unchanged.
GitHub created no CI run for either push to staging (`0bb61dc7`, `a8ba502b`; Actions enabled, workflow active, earlier pushes ran within seconds; cause not found). By the user's decision the launcher was switched on the local suite (4,961 passed at `76bc9219`; `a8ba502b` adds this ledger only). Owed: a GitHub check of staging before any production promotion.

### Three plans of 2026-12-14: wording passed; newest quarters and case funding did NOT pass, taken out
User approved all three (`~/Claude/2026-12-14-tradingagents-*-plan.md`), including pricing the assumed share change at the latest close.
Built: `4dcfffe9` summary says "a case whose arithmetic was checked" (11 languages; "no adopted case"); `14bee73d` four-quarter record (`earnings_anchor.since_last_year`, data only) and a decision-card line setting each forecast against it; `3cac2c3d` `case_funding.py`: per case, the assumed share change priced at the close per year against last year's filed buybacks and operating cash less capital spending, on the card only. Suite 4,971 at `3cac2c3d`. Tests for the two card changes were written with the code, not seen failing first. Neither card text reaches an agent (traced: `render` is called only from `decision_context`, after the manager).
Free read for funding: all 576 cases in 200 runs are earnings cases reading "funding unassessed"; filed operating cash 48 of 48 companies, capital spending 40, buybacks 40, debt due within a year 22. On saved cases the statuses would be: within filed buybacks 63, no buyback assumed 55, within filed cash 7, above filed cash 3, cannot be told 13.
Runs at 2026-08-03: `sw1` (HD, wording), `nq2,nq3` (twelve, plans 1+2; line printed in 11, ORCL has nothing filed since its year), `fd2,fd3` (twelve, all three; scored). All rated. Funding statuses recomputed independently from raw filed figures: 36 statements, 0 mismatches.
Twelve focused D1 scores on `fd`: mean 6.88 (7.03 on `hz`). KO/HD 7.3, GE 7.2, LMT/MRK/WFC/DUK 7.0, LLY 6.9, AMZN 6.8, ORCL 6.5, AAPL/NVDA 6.3.
- Wording: "validated case" complaint 6 to 0. PASSED.
- Newest quarters: rule was 7 of 12 down to 3 or fewer. NOT MET: 9 of 12 (AAPL, HD, KO, LLY, LMT, NVDA, WFC, DUK, GE), three High. The complaint changed from "not reconciled" to "the comparison was computed and not put in front of the agents who set and weighted the cases"; the evaluators quote the new line as the evidence. Printing it after the decision does not answer it. Only showing it to the agents would (the plan's option B, with the 100-run pair).
- Case funding: rule was 9 of 12 down to 4 or fewer. NOT MET: 9 of 12 (HD, LLY, LMT, ORCL, AMZN, DUK, MRK, NVDA, WFC). The complaint is that capital spending, debt, acquisitions and their financing are outside the cases; a share-count line does not touch that. One report credits the line as a strength (KO); two Low complaints about it (WFC: counts buybacks already done and a period partly elapsed; GE: the flag changes no weight).
By the rules both come out: reverted in `35ea7ef4` and `5b834f19`; app code equals `4dcfffe9`; suite 4,963, ruff clean. Their code stays in history for a later option B.
