# Local Run Console Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a person watch a TradingAgents run live in a local browser console, read the finished report there, and download the whole console and full report as one paginated PDF, matching the approved "Desk grade v2" mockup.

**Architecture:** A stage tracker turns graph task events, messages, tool calls and stats into a numbered event log. A standard-library HTTP server on 127.0.0.1 streams that log as Server-Sent Events and serves the saved report folder. Plain HTML, CSS and JavaScript render the five tabs from the event log, `console_data.json` and the existing `complete_report.html`. The analysis itself is untouched.

**Tech Stack:** Python 3.11 standard library (`http.server`, `threading`, `json`), pandas (already a dependency) for indicators, pytest. Vanilla JavaScript with no build step. IBM Plex fonts with system fallbacks.

**Spec:** `docs/superpowers/specs/2026-11-07-run-console-design.md`

## Delivery estimate

- Build size: **large**.
- Recommended model: **GPT-6 Sol (`gpt-6-sol`)**, reasoning effort **medium**. Feature integration with clear contracts and credible tests; no analysis, data-integrity or financial-decision behavior changes, so Astra is not warranted.
- Active implementation and verification: **19–31 hours**. That covers about 9–14 h for the Python pieces and tests, 6–9 h for the front end and visual checks, 3–5 h for the PDF export and page checks, and 1–3 h for the independent review and a bounded fix pass. It assumes the existing environment and tests run, and excludes waiting for approval of the paid live run.
- Codex credits: not credibly estimable; there is no measured credit baseline for comparable front-end work in this repository.

## Global Constraints

- No new runtime or dev dependency. `pyproject.toml` changes only `[tool.setuptools.package-data]`.
- No change to prompts, models, model-call counts, data acquisition, calculations, validation, memory, checkpoints, publication records or report contents. `stream_run` keeps its current yield shape; the new hook is optional.
- Without `--web`, CLI behavior and output are unchanged.
- The server binds to `127.0.0.1`, uses port 0 unless `--port` is given, and rejects any request whose `Host` is not `127.0.0.1:<port>` or `localhost:<port>`.
- Files served from a report folder must resolve inside it.
- Times on the map and ledger use `m.ss` (minutes.seconds, for example `4.32`), shown as `✓ (4.32)` when finished.
- Copy rules: model text is labeled "unvalidated"; the trader's action is labeled "provisional"; the rating's meaning comes from the same definitions the report uses; numbers use tabular figures; no all-caps labels.
- Product name comes from one constant, `PRODUCT_NAME` in `cli/console/__init__.py`, set to `"TradingAgents"` (confirmed 2026-11-07).
- Setup questions stay in the terminal; the browser opens after setup (confirmed 2026-11-07).
- Execution: subagent-driven (confirmed 2026-11-07).
- Respect `prefers-reduced-motion`: no sweep or dash animation.
- Isolated worktree from the integration baseline that contains commit `878d9a8c` (executive summary). Preserve the existing untracked `y/` folder and plan files. Commit only on the isolated branch; no push, merge or install.

## Review Focus

- **Browser opened late or reloaded mid-run:** the console must show every earlier stage and message, then continue live. Owned by Task 4 (`test_events_replay_from_last_event_id`).
- **Run fails mid-stream:** the console must show the failure and stop the elapsed clock, and the terminal must still raise. Owned by Task 6 (`test_web_run_failure_emits_run_failed_and_reraises`).
- **Run resumes from a checkpoint:** stages that finished before the resume must not show `✓` times from this process. They show "Resumed" instead. Owned by Task 2 (`test_resumed_run_marks_prior_stages_resumed`).
- **Ticker with no price file or a short history** (new listing, crypto): the band shows "—" and the 200-day comparison is omitted, without errors. Owned by Task 3 (`test_short_history_leaves_long_averages_empty`).
- **A module taller than a page in the PDF** (the 26-row evidence check list, a long messages log, a wide report table): it must split only between rows with its header repeated, never mid-row. Charts and the process map never split; they print as single scaled images. Owned by Task 9 (Step 5 page check, `test_every_figure_prints_as_one_image`, `test_print_css_keeps_modules_whole`).
- **Path traversal or a hostile Host header** against the local server: 404 or 403, never a file outside the report folder. Owned by Task 4 (`test_report_path_outside_folder_is_404`, `test_wrong_host_is_403`).

---

### Task 1: Optional task-event hook on `stream_run`

**Files:**
- Modify: `tradingagents/graph/trading_graph.py:747-775` (`stream_run`)
- Test: `tests/test_stream_task_events.py`

**Interfaces:**
- Produces: `TradingAgentsGraph.stream_run(graph_input, *, on_task: Callable[[str, str, str | None], None] | None = None, **args)`. For each top-level (empty-namespace) `tasks` event it calls `on_task(node_name, phase, error)`, where `phase` is `"start"` or `"finish"` and `error` is the task's error type name or None. The yielded `(messages, state)` pairs are unchanged.

- [ ] **Step 1: Write the failing tests** with a fake compiled graph whose `stream` yields `((), "tasks", {"id": "1", "name": "Trader", "input": {}, "triggers": []})`, `((), "tasks", {"id": "1", "name": "Trader", "result": {}, "error": None})` and one `((), "values", {...})`:
  - `test_on_task_receives_start_and_finish_in_order`: asserts the calls are `[("Trader", "start", None), ("Trader", "finish", None)]`.
  - `test_yields_are_unchanged_with_and_without_hook`: asserts the yielded lists are equal.
  - `test_hook_exception_does_not_stop_the_run`: a hook that raises still yields every pair.
- [ ] **Step 2:** Run `.venv/bin/pytest tests/test_stream_task_events.py -v`. Expected: FAIL (unexpected keyword `on_task`).
- [ ] **Step 3: Implement.** Pop `on_task` before building `args`. In the loop, when `namespace` is empty and `mode == "tasks"`, call the hook inside `try/except Exception` and log at debug level. A start event has `"input"`; a finish event has `"result"` or `"error"`.
- [ ] **Step 4:** Run the new tests plus `tests/test_cli_display.py tests/test_cli_headless.py`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: report top-level task start and finish to an optional stream hook`

### Task 2: Event log and stage tracker

**Files:**
- Create: `cli/console/__init__.py` (`PRODUCT_NAME = "TradingAgents"`), `cli/console/events.py`, `cli/console/tracker.py`
- Test: `tests/test_console_tracker.py`

**Interfaces:**
- Consumes: Task 1's `on_task` callback signature; `cli.display.classify_message_type`; `StatsCallbackHandler.get_stats()`.
- Produces:
  - `class EventLog`: `append(kind: str, data: dict) -> int` (returns the 1-based id), `since(after_id: int) -> list[dict]`, `wait(after_id: int, timeout: float) -> list[dict]`, `close()`, `write_jsonl(path: Path) -> None`, `@classmethod read_jsonl(path) -> EventLog`. Each event is `{"id", "t" (seconds since start, float), "kind", "data"}`. It is thread-safe and waits on a `threading.Condition`.
  - `STAGES: tuple[StageSpec, ...]` with `StageSpec(id: str, node: str, label: str, short: str, tier: str, group: str | None)`. Ids: `src, mkt, soc, nws, fnd, evd, bul, ber, doc, mgr, trd, agg, con, neu, aud, pm, rep`. Nodes are the names from `tradingagents/graph/setup.py`; `rep` is synthetic. Analyst nodes come from `ANALYST_NODE_SPECS`. Groups (one filled team backdrop each): `analysts` for mkt/soc/nws/fnd; `research` for bul/ber/doc/mgr, with bul/ber also forming the `debate` loop inside it; `trading` for trd; `risk` for agg/con/neu; `decision` for aud/pm/rep. `src` and `evd` sit outside any backdrop, on the line between them.
  - `class StageTracker(log: EventLog, selected_analysts: list[str], resumed: bool = False)` with `on_task(node, phase, error)`, `on_stream(messages, state)`, `on_stats(stats: dict)`, `finish(decision_id: str | None)`, `fail(error_type: str)`.
  - Event kinds: `stage` `{stage, status: "running"|"between"|"done"|"resumed"|"failed", seconds}`, `segment` `{stage, start, end}`, `round` `{debate: "research"|"risk", round, of}`, `message` `{type, text}`, `tool` `{name, args, feed}`, `tool_error` `{name, feed}`, `report` `{section}`, `stats` `{llm_calls, tool_calls, tokens_in, tokens_out}`, `run` `{status: "running"|"complete"|"failed"|"review", ...}`.
  - `FEEDS: dict[str, str]` mapping tool names to feeds: "SEC EDGAR filings", "Yahoo Finance prices", "Independent news", "FRED macro", "Polymarket", "StockTwits, Reddit", "Analyst consensus". Unknown tools go to "Other".
- [ ] **Step 1: Write the failing tests:**
  - `test_task_start_finish_produce_running_then_done_with_seconds`
  - `test_parallel_analysts_overlap_and_each_get_their_own_time`
  - `test_debate_alternation_marks_waiting_side_between` (bull start→finish, bear start: bull status `between`)
  - `test_round_events_follow_debate_counts` (`investment_debate_state.count` 1..6 with 3 rounds gives rounds 1, 1, 2, 2, 3, 3 of 3)
  - `test_tool_error_message_counts_as_feed_failure`
  - `test_resumed_run_marks_prior_stages_resumed`
  - `test_stats_events_carry_handler_totals`
  - `test_eventlog_jsonl_round_trip`
  - `test_since_and_wait_return_only_newer_events`
- [ ] **Step 2:** Run `.venv/bin/pytest tests/test_console_tracker.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3: Implement.** Use `time.monotonic()` for timing. A stage's displayed seconds are the sum of its segments. With `resumed=True`, stages whose report already exists in the first streamed state are marked `resumed` and get no seconds.
- [ ] **Step 4:** Run the tests again. Expected: PASS.
- [ ] **Step 5: Commit** `feat: track run stages, turns, feeds and stats as a replayable event log`

### Task 3: Market band and price series from the run's price data

**Files:**
- Create: `cli/console/market.py`
- Test: `tests/test_console_market.py`

**Interfaces:**
- Consumes: `tradingagents.dataflows.vendors.yahoo.ohlcv.load_ohlcv(symbol, as_of_date)`.
- Produces:
  - `market_band(df: pandas.DataFrame) -> dict` with keys `close, session_date, change_pct, open, high, low, volume, vs_sma50_pct, vs_sma200_pct`. Missing values are None.
  - `price_series(df, start: str) -> list[dict]` with keys `date, close, sma20, sma50, sma200, volume`.
  - `technicals(df) -> dict` with keys `rsi14, bb_upper, bb_mid, bb_lower, high_52w, low_52w`.
  - `load_market(ticker: str, as_of: str) -> pandas.DataFrame | None` returns None on any loader error.
- [ ] **Step 1: Write the failing tests** on a synthetic 260-row frame:
  - `test_band_uses_last_completed_row_and_prior_close_for_change`
  - `test_rows_after_analysis_date_are_ignored`
  - `test_short_history_leaves_long_averages_empty` (60 rows: sma200 and vs_sma200_pct are None)
  - `test_rsi_matches_reference_values` (hand-computed Wilder RSI on a 20-row fixture, to 2 decimals)
- [ ] **Step 2:** Run `.venv/bin/pytest tests/test_console_market.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** with pandas rolling means. RSI uses Wilder smoothing over 14 periods. Bollinger uses a 20-day mean ± 2 population standard deviations.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5: Commit** `feat: calculate the console market band and indicators from cached prices`

### Task 4: Local console server

**Files:**
- Create: `cli/console/server.py`
- Test: `tests/test_console_server.py`

**Interfaces:**
- Consumes: Task 2's `EventLog`.
- Produces: `class ConsoleServer(log: EventLog, static_dir: Path, report_dir: Path | None = None, port: int = 0)` with `start() -> str` (returns `http://127.0.0.1:<port>/`), `set_report_dir(path: Path)` and `stop()`. Routes:
  - `GET /` and `GET /static/<file>`: the front end.
  - `GET /events`: `text/event-stream`. It honors `Last-Event-ID` or `?after=`, and sends `id:` lines and a `: keepalive` comment every 15 s.
  - `GET /api/state`: `{"product", "events_after": n}`.
  - `GET /report/<path>`: a file inside the report folder, or 404 before it is set.
  The server runs on a daemon `ThreadingHTTPServer` thread.
- [ ] **Step 1: Write the failing tests** against a real server on port 0, using `urllib` and `http.client`:
  - `test_index_and_static_served`
  - `test_events_stream_delivers_appended_events_in_order`
  - `test_events_replay_from_last_event_id`
  - `test_report_path_outside_folder_is_404` (`/report/../pyproject.toml` and an encoded `%2e%2e`)
  - `test_wrong_host_is_403`
  - `test_report_404_until_report_dir_set`
- [ ] **Step 2:** Run `.venv/bin/pytest tests/test_console_server.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** Check containment with `resolved.is_relative_to(report_dir.resolve())`. Set content types for `.html, .css, .js, .json, .jsonl, .md, .svg`. Send `Cache-Control: no-store`.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5: Commit** `feat: serve the console and stream run events on localhost`

### Task 5: Console report data

**Files:**
- Create: `cli/console/report_data.py`
- Test: `tests/test_console_report_data.py`, fixture `tests/fixtures/console_final_state.json` (a trimmed final state: decision_context, price_observation, run_settings, run_metrics, advisory_audit, evidence_quality, financial_calculations, price_implied_valuation, valuation_reference.own_history, shared_valuation_scenarios, financial_evidence with about 30 quarterly facts, filing_evidence.documents, document_followups, publication_record, outcome_summary)

**Interfaces:**
- Consumes: Task 3's `load_market`, `price_series` and `technicals`; `tradingagents.reporting.prepare_report_state`, `historical_anchors` and `report_sections`; `tradingagents.agents.rating.run_rating`.
- Produces: `build_console_data(final_state: dict, report_dir: Path, market: pandas.DataFrame | None) -> dict` with `schema_version: 1` and these keys:
  - `header`, `verdict`
  - `tear_sheet`: `price_history, quarterly, references, capital, ev_by_perimeter, guidance, valuation_history, technicals, scenarios, conditions, sources`
  - `research_note`: `summary, contents`, where each entry is `{title, anchor, words}`, and `committee`
  - `audit_record`: `publication, configuration, metrics, checks, findings, questions, filings, history`
  - `anchors`: stage id → report anchor
  Also `write_console_data(report_dir: Path, data: dict) -> Path`, which writes `console_data.json`.
  Every block is `{"status": "available", ...}` or `{"status": "unavailable", "reason": str}`. Quarterly facts use metrics `Revenue`, `Gross Profit`, `Operating Income (Loss)` and `Net Income (Loss)` (check the exact metric names against `financial_evidence.facts[].metric` before coding) for the last 5 quarterly durations.
- [ ] **Step 1: Write the failing tests:**
  - `test_verdict_uses_canonical_rating_and_definition`
  - `test_review_run_marks_verdict_review_and_keeps_audit`
  - `test_scenarios_unavailable_reason_is_kept` (`shared_valuation_scenarios.status == "unavailable"`)
  - `test_contents_word_counts_match_report_sections`
  - `test_committee_uses_summary_body_items_when_completed_else_structured_results`
  - `test_anchors_match_complete_report_html_ids` (render with `write_report_tree` into `tmp_path`; every anchor id appears in the HTML)
  - `test_no_market_data_leaves_price_blocks_unavailable`
- [ ] **Step 2:** Run `.venv/bin/pytest tests/test_console_report_data.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** Read only from the given state and files, with no network and no model calls. Leave decimal strings as floats rounded only at display time in the front end.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5: Commit** `feat: project a finished run into console report data`

### Task 6: CLI wiring

**Files:**
- Modify: `cli/main.py` (`analyze` options; new `console` command), `cli/run.py` (`run_analysis` and `_offer_reports`)
- Create: `cli/console/session.py`
- Modify: `pyproject.toml` package-data: `cli = ["static/*", "console/static/*"]`
- Test: `tests/test_console_cli.py`

**Interfaces:**
- Consumes: Tasks 1–5.
- Produces:
  - `analyze(..., web: bool = typer.Option(False, "--web"), port: int = typer.Option(0, "--port"))`.
  - `console(path: Path, port: int = 0)` command: opens a saved report folder, reads `console_events.jsonl`, and serves until Ctrl+C. A missing folder or missing `console_data.json` exits 1 with a plain message.
  - `class WebSession(selections, config, stats_handler)` with `start() -> str`, `on_task`, `on_stream`, `finish(final_state, report_dir)` (writes `console_data.json` and `console_events.jsonl`, then sets the report folder), `fail(exc)` and `serve_until_interrupted()`.
- [ ] **Step 1: Write the failing tests** with a fake graph, in the style of the existing `tests/test_cli_headless.py` fakes:
  - `test_without_web_flag_no_server_is_started`
  - `test_web_run_saves_report_with_html_and_console_files`
  - `test_web_run_failure_emits_run_failed_and_reraises`
  - `test_console_command_rejects_folder_without_console_data`
  - `test_url_is_printed_when_no_graphical_browser` (`SSH_CONNECTION` set)
- [ ] **Step 2:** Run `.venv/bin/pytest tests/test_console_cli.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement.** Under `--web`, `run_analysis` creates a `WebSession` and passes `on_task` to `graph.stream_run`. It feeds each `(messages, chunk)` to `on_stream` beside the existing display code, and posts stats from a 1-second daemon timer. After a successful run it calls `_offer_reports(save=True, html=True, show=False)`. If the run raised, it calls `fail` before re-raising. The browser opens with the existing `_graphical_browser()`. The Rich live view stays as it is.
- [ ] **Step 4:** Run the new tests plus `tests/test_cli_commands.py tests/test_cli_headless.py tests/test_cli_display.py`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: add --web live console and console command for saved runs`

### Task 7: Run monitor front end

**Files:**
- Create: `cli/console/static/index.html`, `cli/console/static/console.css`, `cli/console/static/console.js`
- Test: `tests/test_console_static.py`

**Interfaces:**
- Consumes: the `/events` event kinds (Task 2), `/api/state`, `/report/console_data.json` (Task 5) and the `STAGES` ids and groups.
- Produces: `index.html` with the header (product, ticker, company, as-of, tabs), a `#view-run` container, report tab containers `#view-sheet, #view-note, #view-full, #view-record`, and a pinned `<footer>`. `console.js` exposes `window.RunConsole = { applyEvent(e), render() }` for the static test hook.
- [ ] **Step 1: Write the failing test** `test_static_files_reference_existing_ids_and_are_packaged`. It parses `index.html` for the ids above and asserts that `console.js` contains every event kind name from Task 2. It also builds a wheel with `.venv/bin/python -m build --wheel` if `build` is already installed (skip otherwise) and asserts the three files are inside.
- [ ] **Step 2:** Run it. Expected: FAIL.
- [ ] **Step 3: Implement, matching the mockup's Desk2 board.** Theme tokens are `--bg, --panel, --panel2, --ink, --muted, --line, --accent, --on-accent, --ok, --run, --wire, --idle`, with these values:
  - `dark`: `#0A0F1A #0F1726 #172133 #E6EBF2 #9AA8BC #2A3950 #E0AC4A #0A0F1A #5CC29A #E0AC4A #6F819B #39495F`
  - `light`: `#EEF0F3 #FFFFFF #F3F5F8 #10203A #55647A #CFD6E0 #0B3C7D #FFFFFF #14734F #A65F08 #55647A #C3CBD7`

  The theme choice is stored in `localStorage` inside try/catch. Row 1 is the run totals and row 2 is the market band, with a 6 px gap above, between and below. The map is an inline SVG with 128×48 stage boxes. Stages are bucketed into five filled team backdrops, as in the round 2 map the user preferred for clarity: Analysts, Research debate (bull and bear loop, Document follow-up, Research manager), Trading, Risk debate (the three-analyst loop) and Decision (Advisory audit, Portfolio manager, Report). Each backdrop is a rounded panel tinted with its team color at about 7% opacity, with a 1 px border in the same color at about 28% and its name in the team color. Sources and memory and Evidence check sit on the line outside the backdrops. Lines and stage boxes take the team color once finished. The Desk 2 flat styling and motion rules stay: no glow, shading or 3D markers. Team colors, which pass the dataviz palette check: dark `#3E9BE6, #D07B1E, #169A7E, #9B78F0` (analysts, research, trading, risk), light `#2F6BFF, #E8553D, #0B9A9A, #8A3FD1`; Decision uses `--muted`. The live wire is dashed and animated, and a finished stage shows `✓ (m.ss)`. Below the map: the selected-stage panel, the data feeds table, the stage ledger with 5-minute ticks, and the newest-first messages and tools list. The pinned footer shows status, models, provider, debate rounds, data and build. The client reconnects on error with the last seen id.
- [ ] **Step 4:** Run the test. Expected: PASS.
- [ ] **Step 5: Visual check without a paid run.** Run `tradingagents console <fixture report folder>` built from the Task 5 fixture plus a recorded `console_events.jsonl` (generate it by replaying the Task 2 test sequence). Screenshot both themes at 1440×1000 and at 390 px width. Compare against the mockup board `Desk2`. Expected: no overlapping labels, map scrolls horizontally at narrow widths, and the footer stays visible.
- [ ] **Step 6: Commit** `feat: run monitor console view`

### Task 8: Report tabs front end

**Files:**
- Modify: `cli/console/static/console.js`, `cli/console/static/console.css`
- Create: `cli/console/static/report-theme.css`
- Test: extend `tests/test_console_static.py`

**Interfaces:**
- Consumes: `console_data.json` (Task 5), `/report/complete_report.html`.
- Produces:
  - The Tear sheet, Research note and Audit record views, rendered from `console_data.json` with the mockup's panel layouts (`Desk2Sheet`, the note in `Desk2`, `Desk2Record`).
  - The Full report view: an `<iframe src="/report/complete_report.html">`. On load it appends `report-theme.css` to the same-origin document with the current theme's tokens.
  - `openReportAt(anchor: string)`, used by every "Open in full report" and contents link. It switches to Full report, then calls `scrollIntoView` on that id inside the iframe.

  An unavailable block shows "Unavailable for this run" and its reason, in the panel's normal place.
- [ ] **Step 1: Write the failing tests.** `test_report_theme_overrides_report_tokens_only` asserts that `report-theme.css` only contains rules scoped to `body.run-console`. `test_every_data_block_has_a_renderer` cross-checks the Task 5 key list against renderer names in `console.js`.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3: Implement.** Tear sheet charts are inline SVG: price history with the 50/200-day lines, quarterly bars and a range track for valuation. Value text uses ink tokens, never series colors.
- [ ] **Step 4:** Run the tests, then repeat Task 7's visual check for all four report tabs in both themes. Expected: the anchor jump lands on the heading, and the REVIEW fixture shows REVIEW on every tab.
- [ ] **Step 5: Commit** `feat: tear sheet, research note, full report and audit record views`

### Task 9: Download the report as a PDF

**Files:**
- Create: `cli/console/static/print.css`, `cli/console/static/print.js`, `cli/console/static/figures.js`
- Modify: `cli/console/static/index.html` (a "Download PDF" button in the header, enabled only once the run is finished and `console_data.json` has loaded), `cli/console/static/console.js` (expose `renderTab(tab: string, theme: "light"): HTMLElement` so print reuses the same renderers)
- Test: extend `tests/test_console_static.py`

**Interfaces:**
- Consumes: Task 7 and 8 renderers, `/report/console_data.json`, `/report/complete_report.html`, `/report/console_events.jsonl`.
- Produces: `FIGURES` in `figures.js`: one function per visual, each `(data, theme: "light") => SVGSVGElement` drawing a complete standalone SVG. Ids: `process-map` (stage boxes, wires, the five team backdrops and `✓ (m.ss)` times), `stage-timeline` (the Gantt-style stage ledger: one bar row per stage on a shared minute axis with tier and time columns), `price-history`, `quarterly-results`, `price-references`, `capital-structure`, `ev-by-debt`, `valuation-history`. The live views in Tasks 7–8 use the same functions, so screen and PDF draw the same picture.
- Produces: `buildPrintDocument(): Promise<void>` in `print.js`. It builds one print-only document and then calls `window.print()`. The document holds a cover block, then Run monitor (finished state), Tear sheet, Research note, Audit record and Full report, in that order, always in the Research light theme. The Full report is fetched from `complete_report.html`, and its `.page` content is inserted with scripts removed; no iframe, because iframes do not paginate. While printing, `document.title` is set to `"<TICKER> <analysis date> <PRODUCT_NAME> report"`, so "Save as PDF" suggests that file name, and it is restored after `afterprint`.

Page rules in `print.css`, which must hold on every page:
- Pages are US Letter with 12 mm margins. Run monitor and Tear sheet use a named landscape page (`@page wide { size: letter landscape }`); the rest are portrait. Browsers without named pages fall back to portrait with modules scaled to the page width.
- Each tab starts on a new page (`break-before: page`). The tab title stays with its first module (`break-after: avoid`).
- Every visual prints as one image. `print.js` replaces each figure with an `<img>` whose source is the serialized SVG from `FIGURES`, with CSS variables resolved to literal colors and system font fallbacks, so the image needs nothing from the page. Each image is vector, scaled to fit inside one page's content box (`max-width: 100%; max-height: 180mm` landscape, `230mm` portrait), and kept together with its title in a `<figure>` with `break-inside: avoid`. The process map and the stage timeline each get a full landscape page.
- A module never splits: every panel, stat row and card has `break-inside: avoid`.
- Only text tables may run past one page, and they split only between rows, never inside a row. These are messages and tools, evidence checks, retained filings, advisory findings and long report tables. The stage ledger is not one of these: it prints as the `stage-timeline` image. Table headers repeat on each page (`thead { display: table-header-group }`, rows `break-inside: avoid`).
- In the Full report, each major section (`h2`) starts a new page. Headings stay with the following text (`h2, h3, h4 { break-after: avoid }`), paragraphs keep at least 3 lines together (`orphans: 3; widows: 3`), and tables shorter than a page stay whole.
- The header tabs, buttons, the pinned footer and hover-only elements are hidden. Links print their text only. Animations are off.
- Every page has a running footer with ticker, analysis date and "Page N of M" through `@page` margin boxes. Browsers without margin boxes simply omit it.

- [ ] **Step 1: Write the failing tests:**
  - `test_every_figure_prints_as_one_image` asserts that `figures.js` defines every id listed above, and that `print.js` swaps each into an `<img>` inside a `<figure>`.
  - `test_print_css_keeps_modules_whole` asserts that `print.css` gives `break-inside: avoid` to the module, chart and table-row selectors used by Tasks 7–8, and `break-before: page` to the tab wrapper.
  - `test_print_order_and_light_theme` asserts that `print.js` lists the tabs in the order above and requests the `light` theme.
  - `test_download_button_disabled_until_report_ready` asserts that `index.html` renders the button `disabled` by default.
- [ ] **Step 2:** Run `.venv/bin/pytest tests/test_console_static.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** the print document and stylesheet. Do not add a PDF library or server-side rendering.
- [ ] **Step 4:** Run the tests. Expected: PASS.
- [ ] **Step 5: Page check, the acceptance proof.** For the fixture run and for the REVIEW fixture, produce the PDF with the locally installed Chrome, used only for verification: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --print-to-pdf=<out>.pdf "<console URL>?print=1"`. The `?print=1` URL builds the print document on load without opening the dialog. Then view every page. Expected:
  - the process map and the stage timeline each appear whole as one image on their own landscape page;
  - every other chart appears whole as one image beside its title;
  - no panel, card or table row is cut across a page;
  - every tab starts on its own page;
  - every Full report major section starts on its own page;
  - no blank pages;
  - text is readable at 100%.

  Also check one page range in Safari's print preview. Record the page count and any page that needed a fix in the evidence file.
- [ ] **Step 6: Commit** `feat: download the console and full report as one paginated PDF`

### Task 10: Documentation, full verification and independent review

**Files:**
- Modify: `README.md` and `LOCAL_SETUP.md` (a short "Watch a run in your browser" section: `tradingagents --web`, `tradingagents console <folder>`, localhost only, and "Download PDF" saves through the browser's print dialog)
- Create: `docs/superpowers/evidence/2026-11-07-run-console-verification.md`

- [ ] **Step 1:** Run `.venv/bin/ruff check cli tradingagents tests` and `git diff --check`. Expected: clean.
- [ ] **Step 2:** Run `.venv/bin/pytest -q`. Expected: all pass. Record the counts and duration in the evidence file.
- [ ] **Step 3: Paid live smoke run, only after the user approves it in chat.** Run `tradingagents --web --ticker DOCN --date <approved date> --analysts market,social,news,fundamentals` with the user's configured models. Record the URL, screenshots of each tab mid-run and after the run, the downloaded PDF's page count, reconnect behavior (reload during the research debate), and that the terminal output matches a non-web run's prompts. If the run is not approved, record it as not run.
- [ ] **Step 4: Independent review** of the full branch diff against this plan and the spec, by a fresh reviewer on the most capable available model. Focus on the Review Focus items, Host and path checks, and the "analysis unchanged" constraint (diff of `tradingagents/` limited to `stream_run`). Close confirmed in-scope findings with the smallest fix, rerun affected tests, and record each disposition in the evidence file.
- [ ] **Step 5: Commit** `docs: document the run console and record verification`. Report the final commit, the test results, whether the live smoke ran, and any deferred findings. No push, merge or install.
