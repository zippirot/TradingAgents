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


# --- load_market: a read-only view of the run's cache -------------------------

def _write_cache(cache_dir, retrieved_at, days=("2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13"),
                 regular_end=None):
    import json

    from tradingagents.dataflows.vendors.yahoo.ohlcv import _SOURCE_COLUMN

    meta = {"ticker": "DOCN", "retrieved_at": retrieved_at, "exchange_timezone": "America/New_York",
            "currency": "USD", "regular_end": regular_end, "adjustment_basis": "split_adjusted_ohlc",
            "actions_requested": True, "source_id": "yahoo-ohlcv-test"}
    closes = [20.0 + i for i in range(len(days))]
    df = pd.DataFrame({"Date": [d + " 00:00:00-05:00" for d in days], "Open": closes, "High": closes,
                       "Low": closes, "Close": closes, "Volume": [100] * len(days),
                       "Dividends": 0.0, "Stock Splits": 0.0, _SOURCE_COLUMN: json.dumps(meta)})
    path = cache_dir / "DOCN-YFin-data.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def no_download(monkeypatch):
    """Any download or cache write fails the test."""
    import tradingagents.dataflows.vendors.yahoo.ohlcv as ohlcv

    def refuse(*a, **k):
        raise AssertionError("load_market tried to download or write the price cache")

    for name in ("load_ohlcv", "yf_retry", "recorded_history", "replace_file"):
        monkeypatch.setattr(ohlcv, name, refuse)


def test_load_market_reads_a_stale_cache_without_fetching_or_writing(tmp_path, no_download):
    import os
    import time

    from tradingagents.dataflows.vendors.yahoo.ohlcv import _cache_is_fresh

    # Written two days ago: load_ohlcv would call it stale and download again.
    path = _write_cache(tmp_path, "2026-11-14T15:00:00+00:00")
    old = time.time() - 2 * 86400
    os.utime(path, (old, old))
    assert not _cache_is_fresh(path, pd.Timestamp("2026-11-13"), pd.Timestamp.today())
    before = (path.stat().st_mtime, path.read_bytes())
    got = market.load_market("DOCN", "2026-11-13", str(tmp_path))
    assert (path.stat().st_mtime, path.read_bytes()) == before
    assert got is not None
    assert got["Date"].dt.strftime("%Y-%m-%d").tolist() == ["2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13"]
    assert "Stock Splits" not in got.columns and "Dividends" not in got.columns
    assert market_band(got)["close"] == 23.0


def test_load_market_keeps_rows_up_to_the_analysis_date(tmp_path, no_download):
    _write_cache(tmp_path, "2026-11-14T15:00:00+00:00")
    got = market.load_market("DOCN", "2026-11-11", str(tmp_path))
    assert got["Date"].max().strftime("%Y-%m-%d") == "2026-11-11"


def test_load_market_drops_a_session_still_open_when_the_run_downloaded(tmp_path, no_download):
    # Retrieved at 11:00 New York on the 13th, before that session's close.
    _write_cache(tmp_path, "2026-11-13T16:00:00+00:00", regular_end="2026-11-13T21:00:00+00:00")
    got = market.load_market("DOCN", "2026-11-13", str(tmp_path))
    assert got["Date"].max().strftime("%Y-%m-%d") == "2026-11-12"


def test_load_market_is_none_without_a_usable_cache(tmp_path, no_download):
    assert market.load_market("DOCN", "2026-11-13", str(tmp_path)) is None   # no file
    (tmp_path / "DOCN-YFin-data.csv").write_text("not,a\nprice,file\n", encoding="utf-8")
    assert market.load_market("DOCN", "2026-11-13", str(tmp_path)) is None   # no Close column
    assert market.load_market("../x", "2026-11-13", str(tmp_path)) is None   # unsafe ticker
    assert list(tmp_path.iterdir()) == [tmp_path / "DOCN-YFin-data.csv"]    # nothing written
