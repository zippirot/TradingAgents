# Local run console: design

Date: 2026-11-07
Status: Design approved as a mockup; implementation not started.
Mockup: https://claude.ai/artifact/3wxCyXNzeDnqteCDpQ1eND, page "Round 4: desk grade v2" (private to the owner). The boards `Desk2`, `Desk2Sheet`, `Desk2Record` and `Desk2Full` are the approved screens. Rounds 1–3 and the removed infographic are not in scope.

## Outcome

A person runs an analysis and watches it in a browser on the same Mac, then reads the finished report there. Five tabs: **Run monitor**, **Tear sheet**, **Research note**, **Full report**, **Audit record**, plus a **Download PDF** of all of them. Two themes: **Terminal dark** and **Research light**. A saved run can be reopened later in the same console.

The analysis itself does not change: no prompt, model, call-count, data, calculation, validation, memory or publication change. The console only observes a run and reads its saved outputs.

## Delivery estimate

- Build size: **large**.
- Recommended model: **GPT-6 Sol (`gpt-6-sol`)**, reasoning effort **medium**. This is feature integration across a stream hook, a small local server, a data projection and a static front end. The contracts can be inspected and tested, and the console never writes to analysis state, so Astra's criteria do not apply.

## How it works

1. `tradingagents --web` asks the existing setup questions in the terminal (or takes the existing flags), starts a local server on `127.0.0.1`, prints the address and opens the browser.
2. While the run streams, a **stage tracker** turns graph task start/finish events, agent messages, tool calls and the existing `StatsCallbackHandler` totals into a numbered **event log**. The browser receives it as Server-Sent Events and can reconnect and replay from any event.
3. When the run finishes, the run is saved as today (forced on under `--web`, with the HTML page). Two files are added to the report folder: `console_data.json` (the tear sheet, research note and audit record data) and `console_events.jsonl` (the event log). The report tabs read those files. The Full report tab shows the existing `complete_report.html` restyled in the console theme.
4. `tradingagents console <report folder>` reopens a saved run with no model calls. The Run monitor then shows the finished run from `console_events.jsonl`.

No new dependency: Python standard library `http.server` with threads, and plain HTML, CSS and JavaScript with no build step. Fonts are IBM Plex (Sans, Serif, Mono), and the page falls back to system fonts offline.

## Screens and their sources

| Mockup element | Source |
|---|---|
| Header: ticker, company, as-of date, tabs | Run selections; `issuer_identity` |
| Row 1: elapsed, stages, reports, model calls, tool calls, tokens in and out | Stage tracker and `StatsCallbackHandler.get_stats()`; after the run, `run_metrics` |
| Row 2: completed close, session change, open/high/low, volume, vs 50-day, vs 200-day, evidence, audit, rating | Close, change, OHLC, volume and moving averages calculated from `load_ohlcv(ticker, analysis_date)`; evidence from `decision_context.coverage`; audit from `advisory_audit`; rating from `decision_context.rating` |
| Process map with every stage bucketed in a filled, labeled team backdrop: Analysts, Research debate (bull/bear loop, Document follow-up, Research manager), Trading, Risk debate, Decision (Advisory audit, Portfolio manager, Report), as in the round 2 map; flat Desk 2 styling; `✓ (m.ss)` per finished stage | Graph task events (exact start and finish); debate rounds from `investment_debate_state.count` and `risk_debate_state.count` |
| Selected stage output | The stage's report section from streamed state |
| Data feeds | Tool calls grouped by tool into feeds; a feed fails when a tool message has status `error` |
| Stage ledger: model tier, result, timeline bars, time | Stage tracker; tier fixed per stage (below) |
| Messages and tools | The message stream the CLI already classifies |
| Pinned footer: status, models, provider, debate rounds, data, build | `run_settings` |
| Tear sheet | `decision_context`, OHLCV series with 20/50/200-day averages, RSI(14) and Bollinger(20, 2), quarterly facts from `financial_evidence.facts`, `price_implied_valuation`, `financial_calculations`, `valuation_reference.own_history`, `shared_valuation_scenarios`, `decision_context.conditions`, source references |
| Research note | `executive_summary.json` (process paragraph, sentences, body items with their sections); contents with word counts per report section |
| Full report | The saved `complete_report.html`, with jumps by its existing anchors |
| Audit record | `publication_record`, `run_settings`, `run_metrics`, `evidence_quality.checks`, `advisory_audit.findings`, `document_followups`, `filing_evidence.documents`, `outcome_summary` |

Model tier per stage, from `tradingagents/graph/setup.py`: Quick for the four analysts, bull, bear, trader and the three risk analysts. Deep for research manager and portfolio manager. Audit model (deep by default) for advisory audit. None for source acquisition, evidence check, document follow-up and report publication.

## Changes from the mockup

- **Research note committee record:** the mockup's hand-written one-line summaries per stage have no source in a run. They are replaced by the executive summary's `body_items`, which already carry their sections. When the summary is unavailable, the table lists each stage's structured result (rating, provisional action, rounds) instead.
- **Tear sheet price references:** the trader's levels (for example the $78.40–78.50 sale zone) exist only as model text, so they are left off. Calculated levels (20/50/200-day averages, Bollinger bands, 52-week high and low) and the conditional scenarios take their place.
- **Mockup-only elements are dropped:** illustrative clock times, replay controls and the "mockup replay" note.

## Download as PDF

When the run is finished, a **Download PDF** button builds one print version of the whole console and opens the browser's print dialog, where "Save as PDF" saves it. The order is a cover, Run monitor (finished), Tear sheet, Research note, Audit record and the Full report as real text. It always uses the Research light theme, on US Letter pages; the dashboard tabs are landscape where the browser supports it.

Page breaks follow the modules, not the paper:
- the process map and the stage timeline (the Gantt-style chart) each print as one whole image on their own landscape page, and every other chart prints as one whole image with its title;
- each tab starts a new page, and no panel, card or table row is ever cut;
- only text tables taller than a page (a long log or list) may split, and only between rows, with the header repeated;
- each major Full report section starts a new page, headings stay with their text, and paragraphs keep at least three lines together.

No PDF library or new dependency is added. The browser's own print engine does the work.

**Alternative, not in this plan:** a true one-click download that writes the PDF file directly. That would drive a locally installed Chrome or Edge in the background. It avoids the print dialog, but depends on that browser being installed and adds a server-side step. Recommended only if the print dialog proves annoying in use.

## Safety and failure behavior

- The server listens on `127.0.0.1` only, and rejects requests whose `Host` header is not that address and port. Served report files must resolve inside the report folder.
- A failed run shows a failure banner with the error type. The terminal still raises the error as today.
- When nothing could be graded, the run is still saved, and every tab shows the REVIEW state from `run_rating`.
- If the browser is closed and reopened, the console replays the whole event log, then continues live.
- Without `--web`, the terminal experience is byte-for-byte unchanged.

## Decisions (confirmed by the user, 2026-11-07)

1. **Product name:** the console shows "TradingAgents", from one constant, until the Kairo branding plan lands.
2. **Setup questions:** they stay in the terminal for this version. The browser opens after setup, just before the run starts.
3. **PDF:** "Download PDF" uses the browser's print dialog ("Save as PDF"). A one-click file download is not in scope.
4. **Execution:** subagent-driven, with a fresh implementer and reviewer per task, then a whole-branch review.
