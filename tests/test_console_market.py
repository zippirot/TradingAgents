import pandas as pd
import pytest

from cli.console import market
from cli.console.market import market_band, price_series, technicals


def frame(n=260, start="2025-01-01"):
    dates = pd.bdate_range(start, periods=n)
    close = [100 + i * 0.5 for i in range(n)]
    return pd.DataFrame({
        "Date": dates, "Open": [c - 1 for c in close], "High": [c + 2 for c in close],
        "Low": [c - 2 for c in close], "Close": close,
        "Adj Close": [c * 0.9 for c in close], "Volume": [1000 + i for i in range(n)],
    })


def test_band_uses_last_completed_row_and_prior_close_for_change():
    df = frame()
    band = market_band(df)
    last, prior = df["Close"].iloc[-1], df["Close"].iloc[-2]
    assert band["close"] == last
    assert band["session_date"] == df["Date"].iloc[-1].strftime("%Y-%m-%d")
    assert band["change_pct"] == pytest.approx((last / prior - 1) * 100)
    assert band["open"] == last - 1 and band["high"] == last + 2 and band["low"] == last - 2
    assert band["volume"] == 1259
    assert band["vs_sma50_pct"] == pytest.approx((last / df["Close"].tail(50).mean() - 1) * 100)
    assert band["vs_sma200_pct"] == pytest.approx((last / df["Close"].tail(200).mean() - 1) * 100)


def test_rows_after_analysis_date_are_ignored():
    df = frame()
    cutoff = df["Date"].iloc[-6]
    kept = df[df["Date"] <= cutoff]
    band = market_band(kept)
    assert band["session_date"] == cutoff.strftime("%Y-%m-%d")
    assert band["close"] == kept["Close"].iloc[-1]
    assert price_series(kept, "2025-01-01")[-1]["date"] == cutoff.strftime("%Y-%m-%d")


def test_short_history_leaves_long_averages_empty():
    df = frame(60)
    band = market_band(df)
    assert band["vs_sma200_pct"] is None
    assert band["vs_sma50_pct"] is not None
    series = price_series(df, "2025-01-01")
    assert series[-1]["sma200"] is None and series[-1]["sma50"] is not None
    assert series[0]["sma20"] is None and series[-1]["sma20"] is not None


def test_price_series_starts_at_start_but_averages_use_earlier_rows():
    df = frame()
    start = df["Date"].iloc[100].strftime("%Y-%m-%d")
    series = price_series(df, start)
    assert series[0]["date"] == start and len(series) == 160
    assert series[0]["sma50"] == pytest.approx(df["Close"].iloc[51:101].mean())


CLOSES = [44, 44.34, 44.09, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08,
          45.89, 46.03, 45.61, 46.28, 46.28, 46.00, 46.03, 46.41, 46.22, 45.64]


def test_rsi_matches_reference_values():
    # Wilder: seed with the simple mean of the first 14 changes, then smooth.
    # First 14 changes: gains sum 3.62, losses sum 1.34 -> RSI 100*3.62/4.96 = 72.98 (hand).
    def df_of(closes):
        return pd.DataFrame({"Date": pd.bdate_range("2026-01-01", periods=len(closes)),
                             "Close": closes})
    assert technicals(df_of(CLOSES[:15]))["rsi14"] == pytest.approx(72.98, abs=0.005)
    # Four further smoothing steps (hand-computed): 60.14.
    assert technicals(df_of(CLOSES))["rsi14"] == pytest.approx(60.14, abs=0.005)
    assert technicals(df_of(CLOSES[:10]))["rsi14"] is None


def test_bollinger_and_52_week_range():
    df = frame()
    t = technicals(df)
    window = df["Close"].tail(20)
    assert t["bb_mid"] == pytest.approx(window.mean())
    assert t["bb_upper"] - t["bb_mid"] == pytest.approx(2 * window.std(ddof=0))
    assert t["bb_mid"] - t["bb_lower"] == pytest.approx(2 * window.std(ddof=0))
    assert t["high_52w"] == df["High"].iloc[-1]
    assert t["low_52w"] == df[df["Date"] > df["Date"].iloc[-1] - pd.DateOffset(years=1)]["Low"].min()


def test_empty_frame_gives_none_values():
    empty = pd.DataFrame(columns=["Date", "Close"])
    assert market_band(empty)["close"] is None
    assert price_series(empty, "2026-01-01") == []
    assert technicals(empty)["rsi14"] is None


def test_load_market_returns_none_on_loader_error(monkeypatch):
    import tradingagents.dataflows.vendors.yahoo.ohlcv as ohlcv

    def boom(*a, **k):
        raise RuntimeError("offline")

    monkeypatch.setattr(ohlcv, "load_ohlcv", boom)
    assert market.load_market("AAPL", "2026-01-01") is None
