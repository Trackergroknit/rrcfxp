# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Causal market-microstructure features and economic labels."""

from __future__ import annotations

import numpy as np
import pandas as pd

BASE_FEATURES = [
    "spread_bps",
    "queue_imbalance",
    "microprice_deviation_bps",
    "quote_age_ms",
    "feed_latency_mean",
    "feed_latency_max",
    "depth_imbalance_1pct",
    "depth_imbalance_2pct",
    "depth_imbalance_5pct",
    "log_depth_total_1pct",
    "log_depth_total_2pct",
    "log_depth_total_5pct",
    "hour_sin",
    "hour_cos",
]


def model_feature_names(windows: tuple[int, ...] = (5, 20, 60, 300)) -> list[str]:
    names = list(BASE_FEATURES)
    for window in windows:
        names.extend(
            [
                f"return_{window}s_bps",
                f"volatility_{window}s_bps",
                f"ofi_{window}s_normalized",
                f"trade_imbalance_{window}s",
                f"trade_intensity_{window}s",
                f"quote_intensity_{window}s",
                f"queue_imbalance_mean_{window}s",
                f"queue_imbalance_std_{window}s",
            ]
        )
    return names


def build_features(
    frame: pd.DataFrame,
    horizon_seconds: int = 5,
    windows: tuple[int, ...] = (5, 20, 60, 300),
    flat_threshold_spreads: float = 0.5,
) -> pd.DataFrame:
    """Create features using information observable at each decision timestamp.

    The input must contain exactly one symbol-day. Keeping days separate prevents
    rolling windows and forward labels from crossing daily boundaries.
    """
    if frame.empty:
        raise ValueError("Cannot build features from an empty frame")
    if frame.index.has_duplicates:
        raise ValueError("Decision timestamps must be unique")
    output = frame.sort_index(kind="stable").copy()
    if output["symbol"].nunique() != 1 or output["date"].nunique() != 1:
        raise ValueError("build_features expects exactly one symbol-day")

    output["mid"] = (output["bid_px"] + output["ask_px"]) / 2.0
    output["spread"] = output["ask_px"] - output["bid_px"]
    if (output["spread"] <= 0).any():
        raise ValueError("Non-positive spreads survived data validation")
    output["spread_bps"] = output["spread"] / output["mid"] * 10_000.0

    top_depth = output["bid_qty"] + output["ask_qty"]
    output["queue_imbalance"] = (
        output["bid_qty"] - output["ask_qty"]
    ) / top_depth.clip(lower=1e-12)
    output["microprice"] = (
        output["ask_px"] * output["bid_qty"]
        + output["bid_px"] * output["ask_qty"]
    ) / top_depth.clip(lower=1e-12)
    output["microprice_deviation_bps"] = (
        output["microprice"] / output["mid"] - 1.0
    ) * 10_000.0
    output["return_1s_bps"] = np.log(output["mid"]).diff() * 10_000.0

    timestamp = pd.to_datetime(output["timestamp"], utc=True)
    seconds = (
        timestamp.dt.hour * 3600 + timestamp.dt.minute * 60 + timestamp.dt.second
    )
    angle = 2.0 * np.pi * seconds / 86_400.0
    output["hour_sin"] = np.sin(angle)
    output["hour_cos"] = np.cos(angle)

    for window in windows:
        min_periods = max(2, window // 2)
        output[f"return_{window}s_bps"] = (
            np.log(output["mid"]).diff(window) * 10_000.0
        )
        output[f"volatility_{window}s_bps"] = output["return_1s_bps"].rolling(
            window, min_periods=min_periods
        ).std()
        depth_scale = top_depth.rolling(window, min_periods=min_periods).mean()
        output[f"ofi_{window}s_normalized"] = output["ofi"].rolling(
            window, min_periods=min_periods
        ).sum() / depth_scale.clip(lower=1e-12)
        signed_flow = output["signed_trade_quantity"].rolling(
            window, min_periods=min_periods
        ).sum()
        total_flow = output["trade_quantity"].rolling(
            window, min_periods=min_periods
        ).sum()
        output[f"trade_imbalance_{window}s"] = signed_flow / total_flow.clip(
            lower=1e-12
        )
        output[f"trade_intensity_{window}s"] = output["trade_count"].rolling(
            window, min_periods=min_periods
        ).sum() / window
        output[f"quote_intensity_{window}s"] = output["quote_updates"].rolling(
            window, min_periods=min_periods
        ).sum() / window
        output[f"queue_imbalance_mean_{window}s"] = output[
            "queue_imbalance"
        ].rolling(window, min_periods=min_periods).mean()
        output[f"queue_imbalance_std_{window}s"] = output[
            "queue_imbalance"
        ].rolling(window, min_periods=min_periods).std()

    output["forward_return_bps"] = (
        np.log(output["mid"].shift(-horizon_seconds) / output["mid"]) * 10_000.0
    )
    threshold = flat_threshold_spreads * output["spread_bps"]
    output["target_class"] = np.select(
        [
            output["forward_return_bps"] < -threshold,
            output["forward_return_bps"] > threshold,
        ],
        [0, 2],
        default=1,
    ).astype(np.int8)
    output["segment_id"] = output["symbol"].astype(str) + "-" + output[
        "date"
    ].astype(str)

    features = model_feature_names(windows)
    missing = sorted(set(features) - set(output.columns))
    if missing:
        raise ValueError(f"Missing required features: {missing}")
    output = output.iloc[:-horizon_seconds].copy()
    output = output.replace([np.inf, -np.inf], np.nan)
    output = output.dropna(subset=features + ["forward_return_bps"])
    output["target_class"] = output["target_class"].astype(np.int8)
    return output


def feature_matrix(
    frame: pd.DataFrame, windows: tuple[int, ...] = (5, 20, 60, 300)
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    names = model_feature_names(windows)
    x = frame[names].to_numpy(dtype=np.float32, copy=True)
    y = frame["target_class"].to_numpy(dtype=np.int64, copy=True)
    if not np.isfinite(x).all():
        raise ValueError("Feature matrix contains non-finite values")
    return x, y, names
