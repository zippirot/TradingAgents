"""Turn a run's task and message stream into console events."""

from __future__ import annotations

import math
import threading
from dataclasses import dataclass

from cli.display import classify_message_type
from tradingagents.graph.analyst_execution import ANALYST_NODE_SPECS

from .events import EventLog


@dataclass(frozen=True)
class StageSpec:
    id: str
    node: str
    label: str
    short: str
    tier: str  # "quick", "deep", "audit" or "none"
    group: str | None


_ANALYSTS = ANALYST_NODE_SPECS
STAGES: tuple[StageSpec, ...] = (
    StageSpec("src", "Source Acquisition", "Source acquisition", "Sources", "none", None),
    StageSpec("mkt", _ANALYSTS["market"].agent_node, "Market analyst", "Market", "quick", "analysts"),
    StageSpec("soc", _ANALYSTS["social"].agent_node, "Sentiment analyst", "Sentiment", "quick", "analysts"),
    StageSpec("nws", _ANALYSTS["news"].agent_node, "News analyst", "News", "quick", "analysts"),
    StageSpec("fnd", _ANALYSTS["fundamentals"].agent_node, "Fundamentals analyst", "Fundamentals", "quick", "analysts"),
    StageSpec("evd", "Evidence Check", "Evidence check", "Evidence", "none", None),
    StageSpec("bul", "Bull Researcher", "Bull researcher", "Bull", "quick", "research"),
    StageSpec("ber", "Bear Researcher", "Bear researcher", "Bear", "quick", "research"),
    StageSpec("doc", "Document Followup", "Document follow-up", "Documents", "none", "research"),
    StageSpec("mgr", "Research Manager", "Research manager", "Manager", "deep", "research"),
    StageSpec("trd", "Trader", "Trader", "Trader", "quick", "trading"),
    StageSpec("agg", "Aggressive Analyst", "Aggressive risk analyst", "Aggressive", "quick", "risk"),
    StageSpec("con", "Conservative Analyst", "Conservative risk analyst", "Conservative", "quick", "risk"),
    StageSpec("neu", "Neutral Analyst", "Neutral risk analyst", "Neutral", "quick", "risk"),
    StageSpec("aud", "Advisory Audit", "Advisory audit", "Audit", "audit", "decision"),
    StageSpec("pm", "Portfolio Manager", "Portfolio manager", "Decision", "deep", "decision"),
    StageSpec("rep", "", "Report publication", "Report", "none", "decision"),  # synthetic
)
_BY_ID = {s.id: s for s in STAGES}
_BY_NODE = {s.node: s for s in STAGES if s.node}
_ORDER = {s.id: i for i, s in enumerate(STAGES)}
_ANALYST_STAGE = {"market": "mkt", "social": "soc", "news": "nws", "fundamentals": "fnd"}

# Stages that take turns. Each waits ("between") while another has its turn,
# and is done once a stage after the loop starts.
_LOOPS = {"debate": ("bul", "ber"), "risk": ("agg", "con", "neu")}

# Stage -> (state key, optional key inside that state) of its report section.
_SECTIONS = {
    "mkt": ("market_report", None),
    "soc": ("sentiment_report", None),
    "nws": ("news_report", None),
    "fnd": ("fundamentals_report", None),
    "bul": ("investment_debate_state", "bull_history"),
    "ber": ("investment_debate_state", "bear_history"),
    "mgr": ("investment_plan", None),
    "trd": ("trader_investment_plan", None),
    "agg": ("risk_debate_state", "aggressive_history"),
    "con": ("risk_debate_state", "conservative_history"),
    "neu": ("risk_debate_state", "neutral_history"),
    "aud": ("advisory_audit", None),
    "pm": ("final_trade_decision", None),
}

# Stages with no report section, and the state key each one writes.
_OUTPUTS = {"src": "evidence_acquisition", "evd": "evidence_quality", "doc": "document_followups"}

FEEDS: dict[str, str] = {
    "get_filing_evidence": "SEC EDGAR filings",
    "get_financial_evidence": "SEC EDGAR filings",
    "search_documents": "SEC EDGAR filings",
    "get_fundamentals": "SEC EDGAR filings",
    "get_balance_sheet": "SEC EDGAR filings",
    "get_cashflow": "SEC EDGAR filings",
    "get_income_statement": "SEC EDGAR filings",
    "get_insider_transactions": "SEC EDGAR filings",
    "get_stock_data": "Yahoo Finance prices",
    "get_indicators": "Yahoo Finance prices",
    "get_verified_market_snapshot": "Yahoo Finance prices",
    "get_news": "Independent news",
    "get_global_news": "Independent news",
    "prefetched_news": "Independent news",
    "prefetched_stocktwits": "StockTwits, Reddit",
    "prefetched_reddit": "StockTwits, Reddit",
    "get_macro_indicators": "FRED macro",
    "get_prediction_markets": "Polymarket",
}
OTHER_FEED = "Other"

# Longest stage text carried in one ``report`` event; the Full report has the rest.
REPORT_TEXT_LIMIT = 20_000
TRUNCATED_NOTE = "(truncated; full text in the Full report)"


def feed_for(tool_name: str) -> str:
    return FEEDS.get(tool_name, OTHER_FEED)


def _clip_report(text: str) -> tuple[str, bool]:
    if len(text) <= REPORT_TEXT_LIMIT:
        return text, False
    return text[:REPORT_TEXT_LIMIT], True


def _section(state, stage_id):
    key, inner = _SECTIONS[stage_id]
    value = state.get(key)
    if inner is not None:
        value = value.get(inner) if isinstance(value, dict) else None
    return value


class StageTracker:
    """Feeds an EventLog from ``on_task``, ``on_stream`` and ``on_stats``.

    ``research_rounds`` and ``risk_rounds`` are the configured
    ``max_debate_rounds`` and ``max_risk_discuss_rounds``. ``run_info`` (what
    is being analyzed and with which settings) is added to the first ``run`` event.
    """

    def __init__(self, log: EventLog, selected_analysts: list[str], resumed: bool = False,
                 research_rounds: int = 1, risk_rounds: int = 1, run_info: dict | None = None):
        self.log = log
        self.resumed = resumed
        self._rounds = {"research": max(1, research_rounds), "risk": max(1, risk_rounds)}
        analysts = {_ANALYST_STAGE[k] for k in selected_analysts if k in _ANALYST_STAGE}
        self.stage_ids = [s.id for s in STAGES if s.group != "analysts" or s.id in analysts]
        self._lock = threading.RLock()
        self._status: dict[str, str] = {}
        self._open: dict[str, float] = {}
        self._segments: dict[str, list[tuple[float, float]]] = {i: [] for i in self.stage_ids}
        self._seen_messages: set = set()
        self._reported: dict[str, object] = {}   # stage -> section value last sent
        self._counts = {"research": 0, "risk": 0}
        self._first_state = True
        self._last_stats = None
        self._band_sent: set[str] = set()
        self.log.append("run", {**(run_info or {}), "status": "running", "stages": list(self.stage_ids)})

    # ---- helpers

    def _seconds(self, stage_id) -> float:
        return round(sum(end - start for start, end in self._segments[stage_id]), 2)

    def _set(self, stage_id, status, seconds="total"):
        self._status[stage_id] = status
        if seconds == "total":
            seconds = self._seconds(stage_id)
        self.log.append("stage", {"stage": stage_id, "status": status, "seconds": seconds})

    def _close_segment(self, stage_id):
        start = self._open.pop(stage_id, None)
        if start is None:
            return
        end = self.log.now()
        self._segments[stage_id].append((start, end))
        self.log.append("segment", {"stage": stage_id, "start": round(start, 2), "end": round(end, 2)})

    def _finish_loops_before(self, stage_id):
        for members in _LOOPS.values():
            if _ORDER[stage_id] > max(_ORDER[m] for m in members) and stage_id not in members:
                for m in members:
                    if self._status.get(m) == "between":
                        self._set(m, "done")

    # ---- hooks

    def on_task(self, node, phase, error=None):
        spec = _BY_NODE.get(node)
        if spec is None or spec.id not in self._segments:
            return
        sid = spec.id
        with self._lock:
            if phase == "start":
                if sid in self._open:
                    return
                self._finish_loops_before(sid)
                self._open[sid] = self.log.now()
                self._set(sid, "running")
            elif phase == "finish":
                if sid not in self._open:
                    return
                self._close_segment(sid)
                if error:
                    self._set(sid, "failed")
                elif any(sid in members for members in _LOOPS.values()):
                    self._set(sid, "between")
                else:
                    self._set(sid, "done")
                    if sid == "pm":
                        self._open["rep"] = self.log.now()
                        self._set("rep", "running")

    def on_stream(self, messages, state):
        with self._lock:
            for message in messages or ():
                self._on_message(message)
            if state is not None:
                self._on_state(state)

    def _on_message(self, message):
        msg_id = getattr(message, "id", None)
        if msg_id is not None:
            if msg_id in self._seen_messages:
                return
            self._seen_messages.add(msg_id)
        msg_type, text = classify_message_type(message)
        if text and text.strip():
            self.log.append("message", {"type": msg_type, "text": text})
        for call in getattr(message, "tool_calls", None) or ():
            name = call["name"] if isinstance(call, dict) else call.name
            args = call["args"] if isinstance(call, dict) else call.args
            self.log.append("tool", {"name": name, "args": args, "feed": feed_for(name)})
        if msg_type == "Data" and getattr(message, "status", None) == "error":
            name = getattr(message, "name", None) or ""
            self.log.append("tool_error", {"name": name, "feed": feed_for(name)})

    def _on_state(self, state):
        if self._first_state:
            self._first_state = False
            if self.resumed:
                self._mark_resumed(state)
        for sid in self.stage_ids:
            if sid in _SECTIONS:
                self._report(sid, _section(state, sid))
        self._band(state)
        for debate, key, per_round in (("research", "investment_debate_state", 2),
                                       ("risk", "risk_debate_state", 3)):
            sub = state.get(key)
            count = sub.get("count") if isinstance(sub, dict) else None
            if type(count) is int and count > 0 and count != self._counts[debate]:
                self._counts[debate] = count
                of = self._rounds[debate]
                self.log.append("round", {"debate": debate,
                                          "round": min(math.ceil(count / per_round), of), "of": of})

    def _report(self, sid, value):
        """A ``report`` event each time a stage's section is filed or grows, with its text as streamed.

        Debate histories accumulate; the event carries that side's latest turn.
        Non-text sections (the advisory audit) are sent once, without text.
        """
        if not value:
            return
        previous = self._reported.get(sid)
        if value == previous or (previous is not None and not isinstance(value, str)):
            return
        self._reported[sid] = value
        key, inner = _SECTIONS[sid]
        data = {"section": inner or key, "stage": sid}
        if isinstance(value, str):
            text = value
            if inner is not None and isinstance(previous, str) and value.startswith(previous):
                text = value[len(previous):]   # the turn this side just added
            text, truncated = _clip_report(text.strip())
            if not text:
                return
            data["text"] = text
            if truncated:
                data["truncated"] = True
        self.log.append("report", data)

    def _send_band(self, key, value):
        self._band_sent.add(key)
        self.log.append("band", {key: value})

    def _band(self, state):
        """Evidence, audit and rating for the market band, each once, as soon as the state has it."""
        context = state.get("decision_context") if isinstance(state.get("decision_context"), dict) else {}
        if "evidence" not in self._band_sent:
            quality = state.get("evidence_quality")
            coverage = context.get("coverage") if isinstance(context.get("coverage"), dict) else {}
            status = coverage.get("status") or (quality.get("status") if isinstance(quality, dict) else None)
            if status:
                counts = coverage.get("counts")
                if not isinstance(counts, dict):
                    counts = {}
                    for check in (quality or {}).get("checks") or ():
                        if isinstance(check, dict) and check.get("status"):
                            counts[check["status"]] = counts.get(check["status"], 0) + 1
                self._send_band("evidence", {"status": status, "counts": counts})
        audit = state.get("advisory_audit")
        if "audit" not in self._band_sent and isinstance(audit, dict) and audit.get("status"):
            types = audit.get("counts_by_type")
            findings = (sum(n for n in types.values() if type(n) is int)
                        if isinstance(types, dict) else None)
            self._send_band("audit", {"status": audit["status"], "findings": findings})
        rating = context.get("rating")
        if "rating" not in self._band_sent and isinstance(rating, str) and rating:
            self._send_band("rating", rating)

    def _mark_resumed(self, state):
        done = {sid for sid in self.stage_ids if sid in _SECTIONS and _section(state, sid)}
        done |= {sid for sid, key in _OUTPUTS.items() if sid in self.stage_ids and state.get(key)}
        # Stages with no report of their own count as resumed when a later one is.
        for sid in self.stage_ids:
            if sid in _SECTIONS or sid == "rep":
                continue
            if any(_ORDER[d] > _ORDER[sid] for d in done):
                done.add(sid)
        for sid in self.stage_ids:
            if sid in done and sid not in self._status:
                self._set(sid, "resumed", None)

    def on_stats(self, stats):
        with self._lock:
            data = {k: stats.get(k, 0) for k in ("llm_calls", "tool_calls", "tokens_in", "tokens_out")}
            if data != self._last_stats:
                self._last_stats = data
                self.log.append("stats", data)

    def finish(self, decision_id):
        with self._lock:
            for sid in list(self._open):
                self._close_segment(sid)
                self._set(sid, "done")
            for sid in self.stage_ids:
                if self._status.get(sid) == "between":
                    self._set(sid, "done")
            self.log.append("run", {"status": "complete", "decision_id": decision_id})

    def fail(self, error_type):
        with self._lock:
            for sid in list(self._open):
                self._close_segment(sid)
                self._set(sid, "failed")
            self.log.append("run", {"status": "failed", "error": error_type})
