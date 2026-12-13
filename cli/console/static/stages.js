// Mirror of cli/console/tracker.py STAGES (with each stage's report section) and FEEDS,
// and of cli/display.py MessageBuffer.REPORT_SECTIONS (the decision reports the CLI counts).
// tests/test_console_static.py fails if this drifts from the tracker; regenerate from it.
window.CONSOLE_STAGES = [
  {"id": "src", "label": "Source acquisition", "short": "Sources", "tier": "none", "group": null, "section": null},
  {"id": "mkt", "label": "Market analyst", "short": "Market", "tier": "quick", "group": "analysts", "section": "market_report"},
  {"id": "soc", "label": "Sentiment analyst", "short": "Sentiment", "tier": "quick", "group": "analysts", "section": "sentiment_report"},
  {"id": "nws", "label": "News analyst", "short": "News", "tier": "quick", "group": "analysts", "section": "news_report"},
  {"id": "fnd", "label": "Fundamentals analyst", "short": "Fundamentals", "tier": "quick", "group": "analysts", "section": "fundamentals_report"},
  {"id": "evd", "label": "Evidence check", "short": "Evidence", "tier": "none", "group": null, "section": null},
  {"id": "bul", "label": "Bull researcher", "short": "Bull", "tier": "quick", "group": "research", "section": "bull_history"},
  {"id": "ber", "label": "Bear researcher", "short": "Bear", "tier": "quick", "group": "research", "section": "bear_history"},
  {"id": "doc", "label": "Document follow-up", "short": "Documents", "tier": "none", "group": "research", "section": null},
  {"id": "mgr", "label": "Research manager", "short": "Manager", "tier": "deep", "group": "research", "section": "investment_plan"},
  {"id": "trd", "label": "Trader", "short": "Trader", "tier": "quick", "group": "trading", "section": "trader_investment_plan"},
  {"id": "agg", "label": "Aggressive risk analyst", "short": "Aggressive", "tier": "quick", "group": "risk", "section": "aggressive_history"},
  {"id": "con", "label": "Conservative risk analyst", "short": "Conservative", "tier": "quick", "group": "risk", "section": "conservative_history"},
  {"id": "neu", "label": "Neutral risk analyst", "short": "Neutral", "tier": "quick", "group": "risk", "section": "neutral_history"},
  {"id": "aud", "label": "Advisory audit", "short": "Audit", "tier": "audit", "group": "decision", "section": "advisory_audit"},
  {"id": "pm", "label": "Portfolio manager", "short": "Decision", "tier": "deep", "group": "decision", "section": "final_trade_decision"},
  {"id": "rep", "label": "Report publication", "short": "Report", "tier": "none", "group": "decision", "section": null}
];
window.CONSOLE_FEEDS = ["SEC EDGAR filings", "Yahoo Finance prices", "Independent news", "StockTwits, Reddit", "FRED macro", "Polymarket", "Other"];
window.CONSOLE_REPORTS = ["market_report", "sentiment_report", "news_report", "fundamentals_report", "investment_plan", "trader_investment_plan", "final_trade_decision"];
