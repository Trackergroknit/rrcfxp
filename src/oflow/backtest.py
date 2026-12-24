# free signals: https://194-242-56-10.sslip.io/m/gh
"""Execution-aware taker and passive market-making simulations.

The simulators deliberately expose assumptions that historical top-of-book data
cannot identify, especially queue position. Results are research scenarios, not
claims about live executable profitability.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


def _quote_rows(execution: pd.DataFrame, timestamps_ms: np.ndarray) -> np.ndarray:
    times = execution.index.to_numpy(dtype=np.int64)
    positions = np.searchsorted(times, timestamps_ms, side="left")
    return positions


def _safe_quote_lookup(
    execution: pd.DataFrame, timestamps_ms: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    positions = _quote_rows(execution, timestamps_ms)
    valid = positions < len(execution)
    return positions, valid


def run_taker_day(
    predictions: pd.DataFrame,
    probabilities: np.ndarray,
    execution: pd.DataFrame,
    move_scale_bps: float,
    horizon_seconds: int,
    decision_interval_seconds: int,
    latency_ms: int,
    fee_bps_per_side: float,
    signal_buffer_bps: float,
    quantity: float = 1.0,
) -> pd.DataFrame:
    """Trade non-overlapping predictions using executable bid/ask prices."""
    if len(predictions) != len(probabilities):
        raise ValueError("Prediction rows and probabilities differ")
    if decision_interval_seconds < horizon_seconds:
        raise ValueError("Decision interval must prevent overlapping taker positions")
    if latency_ms < 0 or fee_bps_per_side < 0:
        raise ValueError("Latency and taker fees must be non-negative")
    times = predictions.index.to_numpy(dtype=np.int64)
    interval_ms = decision_interval_seconds * 1000
    selected = times % interval_ms == 0
    rows = np.flatnonzero(selected)
    if not len(rows):
        return pd.DataFrame()

    decision_times = times[rows]
    entry_times = decision_times + latency_ms
    exit_times = decision_times + horizon_seconds * 1000 + latency_ms
    entry_positions, entry_valid = _safe_quote_lookup(execution, entry_times)
    exit_positions, exit_valid = _safe_quote_lookup(execution, exit_times)
    valid = entry_valid & exit_valid
    rows = rows[valid]
    decision_times = decision_times[valid]
    entry_times = entry_times[valid]
    exit_times = exit_times[valid]
    entry_positions = entry_positions[valid]
    exit_positions = exit_positions[valid]

    entry = execution.iloc[entry_positions]
    exit_ = execution.iloc[exit_positions]
    selected_probabilities = probabilities[rows]
    directional_score = selected_probabilities[:, 2] - selected_probabilities[:, 0]
    expected_move_bps = directional_score * move_scale_bps
    entry_mid = (entry["bid_px"].to_numpy() + entry["ask_px"].to_numpy()) / 2.0
    entry_spread_bps = (
        (entry["ask_px"].to_numpy() - entry["bid_px"].to_numpy())
        / entry_mid
        * 10_000.0
    )
    hurdle = entry_spread_bps + 2.0 * fee_bps_per_side + signal_buffer_bps
    direction = np.where(
        expected_move_bps > hurdle,
        1,
        np.where(expected_move_bps < -hurdle, -1, 0),
    )
    active = direction != 0
    if not active.any():
        return pd.DataFrame(
            columns=[
                "decision_time_ms",
                "entry_time_ms",
                "exit_time_ms",
                "direction",
                "expected_move_bps",
                "hurdle_bps",
                "pnl_bps",
                "turnover_quote",
            ]
        )

    direction = direction[active]
    entry_mid = entry_mid[active]
    long_pnl = (
        exit_["bid_px"].to_numpy()[active] - entry["ask_px"].to_numpy()[active]
    ) / entry_mid * 10_000.0
    short_pnl = (
        entry["bid_px"].to_numpy()[active] - exit_["ask_px"].to_numpy()[active]
    ) / entry_mid * 10_000.0
    pnl_bps = np.where(direction > 0, long_pnl, short_pnl) - 2.0 * fee_bps_per_side
    return pd.DataFrame(
        {
            "decision_time_ms": decision_times[active],
            "entry_time_ms": entry_times[active],
            "exit_time_ms": exit_times[active],
            "direction": direction,
            "expected_move_bps": expected_move_bps[active],
            "hurdle_bps": hurdle[active],
            "entry_mid": entry_mid,
            "pnl_bps": pnl_bps,
            "turnover_quote": 2.0 * quantity * entry_mid,
        }
    )


@dataclass(frozen=True)
class MarketMakerParameters:
    latency_ms: int
    maker_fee_bps: float
    queue_fraction: float
    order_quantity: float
    max_inventory: float
    inventory_penalty_bps: float
    signal_buffer_bps: float
    quote_interval_seconds: int
    terminal_taker_fee_bps: float
    alpha_weight: float = 1.0

    def __post_init__(self) -> None:
        if self.latency_ms < 0 or not 0.0 <= self.queue_fraction <= 1.0:
            raise ValueError("Invalid latency or queue fraction")
        if self.order_quantity <= 0 or self.max_inventory <= 0:
            raise ValueError("Order quantity and inventory limit must be positive")


def _first_queue_depletion(
    events: pd.DataFrame,
    side: str,
    quote_price: float,
    displayed_quantity: float,
    queue_fraction: float,
    order_quantity: float,
) -> tuple[int, float] | None:
    if side == "bid":
        eligible = events[events["is_buyer_maker"] & (events["price"] <= quote_price)]
    elif side == "ask":
        eligible = events[(~events["is_buyer_maker"]) & (events["price"] >= quote_price)]
    else:
        raise ValueError("side must be 'bid' or 'ask'")
    if eligible.empty:
        return None
    required = queue_fraction * displayed_quantity + order_quantity
    cumulative = eligible["quantity"].cumsum().to_numpy()
    reached = np.flatnonzero(cumulative >= required)
    if not len(reached):
        return None
    event = eligible.iloc[int(reached[0])]
    return int(event["transact_time"]), float(quote_price)


def run_market_maker_day(
    predictions: pd.DataFrame,
    probabilities: np.ndarray,
    execution: pd.DataFrame,
    trades: pd.DataFrame,
    move_scale_bps: float,
    parameters: MarketMakerParameters,
) -> tuple[dict[str, float], pd.DataFrame, pd.DataFrame]:
    """Simulate top-of-book passive participation with explicit queue stress.

    A fill requires observed aggressive volume to clear an assumed fraction of
    displayed queue plus the strategy's own order. This is intentionally more
    conservative than touch-equals-fill and is stress-tested across fractions.
    """
    if len(predictions) != len(probabilities):
        raise ValueError("Prediction rows and probabilities differ")
    if execution.empty or trades.empty:
        raise ValueError("Execution quotes and trade events are required")

    decision_times_all = predictions.index.to_numpy(dtype=np.int64)
    interval_ms = parameters.quote_interval_seconds * 1000
    selected = np.flatnonzero(decision_times_all % interval_ms == 0)
    decision_times = decision_times_all[selected]
    scores = (
        probabilities[selected, 2] - probabilities[selected, 0]
    ) * move_scale_bps * parameters.alpha_weight

    trade_times = trades["transact_time"].to_numpy(dtype=np.int64)
    trade_prices = trades["price"].to_numpy(dtype=np.float64)
    trade_quantities = trades["quantity"].to_numpy(dtype=np.float64)
    buyer_maker = trades["is_buyer_maker"].to_numpy(dtype=bool)
    execution_times = execution.index.to_numpy(dtype=np.int64)
    execution_bid = execution["bid_px"].to_numpy(dtype=np.float64)
    execution_ask = execution["ask_px"].to_numpy(dtype=np.float64)
    execution_bid_quantity = execution["bid_qty"].to_numpy(dtype=np.float64)
    execution_ask_quantity = execution["ask_qty"].to_numpy(dtype=np.float64)
    placement_times = decision_times + parameters.latency_ms
    cancel_times = placement_times + interval_ms
    quote_positions = np.searchsorted(execution_times, placement_times, side="left")
    mark_positions = np.searchsorted(execution_times, cancel_times, side="left")
    trade_left = np.searchsorted(trade_times, placement_times, side="left")
    trade_right = np.searchsorted(trade_times, cancel_times, side="left")
    inventory = 0.0
    cash = 0.0
    gross_notional = 0.0
    equity_rows: list[dict[str, float]] = []
    fill_rows: list[dict[str, float | int | str]] = []

    iterator = zip(
        decision_times,
        scores,
        placement_times,
        cancel_times,
        quote_positions,
        mark_positions,
        trade_left,
        trade_right,
        strict=True,
    )
    for (
        decision_time,
        expected_move,
        placement_time,
        cancel_time,
        quote_position,
        mark_position,
        left,
        right,
    ) in iterator:
        if quote_position >= len(execution):
            continue
        bid_px = float(execution_bid[quote_position])
        ask_px = float(execution_ask[quote_position])
        bid_qty = float(execution_bid_quantity[quote_position])
        ask_qty = float(execution_ask_quantity[quote_position])
        mid = (bid_px + ask_px) / 2.0
        spread_bps = (ask_px - bid_px) / mid * 10_000.0
        inventory_skew = (
            parameters.inventory_penalty_bps
            * inventory
            / max(parameters.max_inventory, parameters.order_quantity)
        )
        reservation_signal = expected_move - inventory_skew
        participation_band = 0.5 * spread_bps + parameters.signal_buffer_bps
        bid_active = (
            inventory + parameters.order_quantity <= parameters.max_inventory
            and reservation_signal >= -participation_band
        )
        ask_active = (
            inventory - parameters.order_quantity >= -parameters.max_inventory
            and reservation_signal <= participation_band
        )

        candidate_fills: list[tuple[int, str, float]] = []
        if bid_active:
            eligible = buyer_maker[left:right] & (trade_prices[left:right] <= bid_px)
            eligible_positions = np.flatnonzero(eligible)
            if len(eligible_positions):
                cumulative = np.cumsum(trade_quantities[left:right][eligible_positions])
                required = parameters.queue_fraction * bid_qty + parameters.order_quantity
                reached = np.flatnonzero(cumulative >= required)
                if len(reached):
                    event_position = left + int(eligible_positions[int(reached[0])])
                    candidate_fills.append((int(trade_times[event_position]), "buy", bid_px))
        if ask_active:
            eligible = (~buyer_maker[left:right]) & (trade_prices[left:right] >= ask_px)
            eligible_positions = np.flatnonzero(eligible)
            if len(eligible_positions):
                cumulative = np.cumsum(trade_quantities[left:right][eligible_positions])
                required = parameters.queue_fraction * ask_qty + parameters.order_quantity
                reached = np.flatnonzero(cumulative >= required)
                if len(reached):
                    event_position = left + int(eligible_positions[int(reached[0])])
                    candidate_fills.append((int(trade_times[event_position]), "sell", ask_px))

        for fill_time, side, price in sorted(candidate_fills, key=lambda item: item[0]):
            quantity = parameters.order_quantity
            fee = price * quantity * parameters.maker_fee_bps / 10_000.0
            if side == "buy" and inventory + quantity <= parameters.max_inventory:
                inventory += quantity
                cash -= price * quantity + fee
                signed_side = 1.0
            elif side == "sell" and inventory - quantity >= -parameters.max_inventory:
                inventory -= quantity
                cash += price * quantity - fee
                signed_side = -1.0
            else:
                continue
            gross_notional += price * quantity
            adverse_time = fill_time + 5_000
            adverse_position = int(
                np.searchsorted(execution_times, adverse_time, side="left")
            )
            adverse_bps = np.nan
            if adverse_position < len(execution):
                later_mid = (
                    execution_bid[adverse_position] + execution_ask[adverse_position]
                ) / 2.0
                adverse_bps = signed_side * (later_mid / price - 1.0) * 10_000.0
            fill_rows.append(
                {
                    "decision_time_ms": int(decision_time),
                    "fill_time_ms": fill_time,
                    "side": side,
                    "price": price,
                    "quantity": quantity,
                    "inventory_after": inventory,
                    "expected_move_bps": float(expected_move),
                    "reservation_signal_bps": float(reservation_signal),
                    "adverse_selection_5s_bps": float(adverse_bps),
                }
            )

        mark_time = int(cancel_time)
        if mark_position < len(execution):
            mark_mid = (
                execution_bid[mark_position] + execution_ask[mark_position]
            ) / 2.0
            equity_rows.append(
                {
                    "time_ms": mark_time,
                    "equity": cash + inventory * mark_mid,
                    "inventory": inventory,
                    "expected_move_bps": float(expected_move),
                }
            )

    if not equity_rows:
        return (
            {
                "final_pnl_quote": 0.0,
                "pnl_bps_of_gross_notional": 0.0,
                "fills": 0.0,
                "gross_notional": 0.0,
                "rms_inventory": 0.0,
                "max_abs_inventory": 0.0,
                "max_drawdown_quote": 0.0,
                "mean_adverse_selection_5s_bps": float("nan"),
            },
            pd.DataFrame(),
            pd.DataFrame(),
        )

    last_quote = execution.iloc[-1]
    liquidation_price = (
        float(last_quote["bid_px"]) if inventory > 0 else float(last_quote["ask_px"])
    )
    if inventory != 0:
        liquidation_notional = abs(inventory) * liquidation_price
        liquidation_fee = (
            liquidation_notional * parameters.terminal_taker_fee_bps / 10_000.0
        )
        cash += inventory * liquidation_price - liquidation_fee
        gross_notional += liquidation_notional
        inventory = 0.0

    equity = pd.DataFrame(equity_rows)
    equity.loc[equity.index[-1], "equity"] = cash
    equity.loc[equity.index[-1], "inventory"] = inventory
    running_peak = equity["equity"].cummax().clip(lower=0.0)
    drawdown = equity["equity"] - running_peak
    fills = pd.DataFrame(fill_rows)
    adverse_mean = (
        float(fills["adverse_selection_5s_bps"].mean())
        if not fills.empty
        else float("nan")
    )
    summary = {
        "final_pnl_quote": float(cash),
        "pnl_bps_of_gross_notional": float(cash / max(gross_notional, 1e-12) * 10_000.0),
        "fills": float(len(fills)),
        "gross_notional": float(gross_notional),
        "rms_inventory": float(np.sqrt(np.mean(np.square(equity["inventory"])))),
        "max_abs_inventory": float(equity["inventory"].abs().max()),
        "max_drawdown_quote": float(drawdown.min()),
        "mean_adverse_selection_5s_bps": adverse_mean,
    }
    return summary, equity, fills
