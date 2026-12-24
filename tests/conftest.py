# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def research_day() -> pd.DataFrame:
    n = 720
    start = int(pd.Timestamp("2024-01-09", tz="UTC").timestamp() * 1000)
    index = start + np.arange(1, n + 1, dtype=np.int64) * 1_000
    wave = np.sin(np.arange(n) / 20.0)
    mid = 300.0 + 0.02 * wave + np.arange(n) * 0.0002
    spread = 0.02 + 0.002 * (1.0 + np.cos(np.arange(n) / 13.0))
    bid_qty = 10.0 + 2.0 * np.sin(np.arange(n) / 7.0)
    ask_qty = 10.0 - 2.0 * np.sin(np.arange(n) / 7.0)
    return pd.DataFrame(
        {
            "bid_px": mid - spread / 2.0,
            "bid_qty": bid_qty,
            "ask_px": mid + spread / 2.0,
            "ask_qty": ask_qty,
            "event_time_last": index - 5,
            "quote_updates": np.full(n, 4.0),
            "feed_latency_mean": np.full(n, 2.0),
            "feed_latency_max": np.full(n, 4.0),
            "ofi": np.sin(np.arange(n) / 9.0) * 3.0,
            "bid_revisions": np.ones(n),
            "ask_revisions": np.ones(n),
            "bid_close_change": np.zeros(n),
            "ask_close_change": np.zeros(n),
            "quote_age_ms": np.full(n, 5.0),
            "timestamp": pd.to_datetime(index, unit="ms", utc=True),
            "trade_count": np.full(n, 2.0),
            "trade_quantity": np.full(n, 3.0),
            "signed_trade_quantity": np.sin(np.arange(n) / 5.0),
            "buy_quantity": np.full(n, 1.5),
            "sell_quantity": np.full(n, 1.5),
            "trade_notional": mid * 3.0,
            "last_trade_price": mid,
            "trade_vwap": mid,
            "depth_imbalance_1pct": wave * 0.2,
            "log_depth_total_1pct": np.full(n, 7.0),
            "depth_imbalance_2pct": wave * 0.15,
            "log_depth_total_2pct": np.full(n, 7.5),
            "depth_imbalance_5pct": wave * 0.1,
            "log_depth_total_5pct": np.full(n, 8.0),
            "symbol": "BNBUSDT",
            "date": "2024-01-09",
        },
        index=pd.Index(index, name="decision_time_ms"),
    )
