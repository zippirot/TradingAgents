"""Market band and price indicators from a run's cached price data."""

from __future__ import annotations

import math

import pandas as pd


def _num(value):
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(number) else number


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Return rows sorted by date with a datetime ``Date`` column and a Close."""
    if df is None or len(df) == 0:
        return pd.DataFrame(columns=["Date", "Close"])
    frame = df.reset_index() if "Date" not in df.columns else df.copy()
    frame["Date"] = pd.to_datetime(frame["Date"]).dt.tz_localize(None).dt.normalize()
    frame = frame.sort_values("Date").dropna(subset=["Close"])
    return frame.reset_index(drop=True)


def _pct_vs(close, average):
    close, average = _num(close), _num(average)
    if close is None or average in (None, 0):
        return None
    return (close / average - 1) * 100


def market_band(df: pd.DataFrame) -> dict:
    frame = _prepare(df)
    keys = ("close", "session_date", "change_pct", "open", "high", "low",
            "volume", "vs_sma50_pct", "vs_sma200_pct")
    if frame.empty:
        return dict.fromkeys(keys)
    last = frame.iloc[-1]
    close = _num(last["Close"])
    prior = _num(frame["Close"].iloc[-2]) if len(frame) > 1 else None
    closes = frame["Close"]
    sma50 = closes.rolling(50).mean().iloc[-1] if len(frame) >= 50 else None
    sma200 = closes.rolling(200).mean().iloc[-1] if len(frame) >= 200 else None
    return {
        "close": close,
        "session_date": last["Date"].strftime("%Y-%m-%d"),
        "change_pct": _pct_vs(close, prior),
        "open": _num(last.get("Open")),
        "high": _num(last.get("High")),
        "low": _num(last.get("Low")),
        "volume": _num(last.get("Volume")),
        "vs_sma50_pct": _pct_vs(close, sma50),
        "vs_sma200_pct": _pct_vs(close, sma200),
    }


def price_series(df: pd.DataFrame, start: str) -> list[dict]:
    frame = _prepare(df)
    if frame.empty:
        return []
    closes = frame["Close"]
    for window in (20, 50, 200):
        frame[f"sma{window}"] = closes.rolling(window).mean()
    shown = frame[frame["Date"] >= pd.to_datetime(start)]
    volume = shown["Volume"] if "Volume" in shown else [None] * len(shown)
    return [
        {
            "date": row.Date.strftime("%Y-%m-%d"),
            "close": _num(row.Close),
            "sma20": _num(row.sma20),
            "sma50": _num(row.sma50),
            "sma200": _num(row.sma200),
            "volume": _num(vol),
        }
        for row, vol in zip(shown.itertuples(index=False), volume, strict=True)
    ]


def _wilder_rsi(closes: pd.Series, period: int = 14):
    if len(closes) <= period:
        return None
    delta = closes.diff().dropna().tolist()
    gains = [max(d, 0.0) for d in delta]
    losses = [max(-d, 0.0) for d in delta]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:], strict=True):
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100 - 100 / (1 + avg_gain / avg_loss)


def technicals(df: pd.DataFrame) -> dict:
    frame = _prepare(df)
    result = dict.fromkeys(
        ("rsi14", "bb_upper", "bb_mid", "bb_lower", "high_52w", "low_52w"))
    if frame.empty:
        return result
    closes = frame["Close"]
    result["rsi14"] = _wilder_rsi(closes)
    if len(closes) >= 20:
        window = closes.tail(20)
        mid = window.mean()
        spread = 2 * window.std(ddof=0)
        result.update(bb_mid=_num(mid), bb_upper=_num(mid + spread),
                      bb_lower=_num(mid - spread))
    year = frame[frame["Date"] > frame["Date"].iloc[-1] - pd.DateOffset(years=1)]
    highs = year["High"] if "High" in year else year["Close"]
    lows = year["Low"] if "Low" in year else year["Close"]
    result["high_52w"] = _num(highs.max())
    result["low_52w"] = _num(lows.min())
    return result


def load_market(ticker: str, as_of: str, cache_dir: str | None = None):
    """The run's cached price frame, read only; None when there is no usable cache.

    Reads the per-symbol file the run's price loader wrote (same path and date
    handling as ``load_ohlcv``) and keeps completed sessions up to ``as_of``.
    It never downloads and never writes the cache, so the console shows the
    prices the run used and cannot change them.
    """
    try:
        import json
        import os

        from tradingagents.dataflows.symbols import normalize_symbol, safe_ticker_component
        from tradingagents.dataflows.vendors.yahoo.ohlcv import (
            _SOURCE_COLUMN,
            _clean_dataframe,
            _fill_price_gaps,
        )
        from tradingagents.dataflows.vendors.yahoo.price_observation import session_is_complete

        if cache_dir is None:
            from tradingagents.dataflows.config import get_config

            cache_dir = get_config()["data_cache_dir"]
        path = os.path.join(cache_dir, f"{safe_ticker_component(normalize_symbol(ticker))}-YFin-data.csv")
        if not os.path.isfile(path):
            return None
        cached = pd.read_csv(path, on_bad_lines="skip", encoding="utf-8")
        if cached.empty or "Close" not in cached.columns:
            return None
        source = None
        if _SOURCE_COLUMN in cached.columns:
            source = json.loads(cached[_SOURCE_COLUMN].iloc[0])
            cached = cached.drop(columns=[_SOURCE_COLUMN])
        cached = cached.drop(columns=["Stock Splits", "Dividends", "Capital Gains"], errors="ignore")
        frame = _clean_dataframe(cached)
        frame = frame[frame["Date"] <= pd.to_datetime(as_of).normalize()]
        if source:
            # Drop a session that was still open when the run's download was made.
            frame = frame[frame["Date"].map(lambda day: session_is_complete(
                day.date(), source["retrieved_at"], source.get("exchange_timezone"),
                source.get("regular_end")))]
        frame = _fill_price_gaps(frame.sort_values("Date"))
        return frame.reset_index(drop=True) if len(frame) else None
    except Exception:
        return None
