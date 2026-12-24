from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from oflow.backtest import (
    MarketMakerParameters,
    _first_queue_depletion,
    run_market_maker_day,
    run_taker_day,
)


def _quotes() -> pd.DataFrame:
    index = np.arange(0, 21_000, 100, dtype=np.int64)
    mid = 100.0 + index / 1_000_000.0
    return pd.DataFrame(
        {"bid_px": mid - 0.01, "ask_px": mid + 0.01, "bid_qty": 2.0, "ask_qty": 2.0},
        index=index,
    )


def test_taker_uses_post_latency_executable_quotes() -> None:
    predictions = pd.DataFrame(index=pd.Index([5_000, 10_000], dtype=np.int64))
    probabilities = np.array([[0.01, 0.01, 0.98], [0.98, 0.01, 0.01]])
    trades = run_taker_day(
        predictions,
        probabilities,
        _quotes(),
        move_scale_bps=20.0,
        horizon_seconds=5,
        decision_interval_seconds=5,
        latency_ms=100,
        fee_bps_per_side=1.0,
        signal_buffer_bps=0.0,
    )
    assert list(trades.entry_time_ms) == [5_100, 10_100]
    assert list(trades.exit_time_ms) == [10_100, 15_100]
    assert set(trades.direction) == {-1, 1}
    assert np.isfinite(trades.pnl_bps).all()


def test_taker_refuses_overlapping_positions() -> None:
    with pytest.raises(ValueError, match="overlapping"):
        run_taker_day(
            pd.DataFrame(index=[5_000]),
            np.array([[0.1, 0.1, 0.8]]),
            _quotes(),
            move_scale_bps=10,
            horizon_seconds=5,
            decision_interval_seconds=1,
            latency_ms=0,
            fee_bps_per_side=0,
            signal_buffer_bps=0,
        )


def test_queue_depletion_requires_queue_ahead_plus_own_order() -> None:
    events = pd.DataFrame(
        {
            "transact_time": [1, 2, 3],
            "price": [100.0, 100.0, 100.0],
            "quantity": [0.5, 0.7, 1.0],
            "is_buyer_maker": [True, True, True],
        }
    )
    assert _first_queue_depletion(events, "bid", 100.0, 2.0, 0.5, 1.0) == (3, 100.0)
    assert _first_queue_depletion(events.iloc[:2], "bid", 100.0, 2.0, 0.5, 1.0) is None


def test_market_maker_respects_inventory_bound() -> None:
    predictions = pd.DataFrame(index=pd.Index([5_000, 10_000, 15_000]))
    probabilities = np.tile(np.array([[0.0, 1.0, 0.0]]), (3, 1))
    events = pd.DataFrame(
        {
            "transact_time": [5_100, 5_200, 10_100, 10_200, 15_100, 15_200],
            "price": [99.99, 100.01] * 3,
            "quantity": [5.0] * 6,
            "is_buyer_maker": [True, False] * 3,
            "agg_trade_id": np.arange(6),
        }
    )
    parameters = MarketMakerParameters(
        latency_ms=0,
        maker_fee_bps=0,
        queue_fraction=0,
        order_quantity=1,
        max_inventory=1,
        inventory_penalty_bps=0.3,
        signal_buffer_bps=0,
        quote_interval_seconds=5,
        terminal_taker_fee_bps=0,
    )
    summary, equity, fills = run_market_maker_day(
        predictions, probabilities, _quotes(), events, 5.0, parameters
    )
    assert summary["fills"] == len(fills)
    assert equity.inventory.abs().max() <= 1.0
