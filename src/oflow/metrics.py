# free signals: https://194-242-56-10.sslip.io/m/gh
"""Forecast and strategy metrics with dependence-aware uncertainty."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    log_loss,
)


def multiclass_brier(y_true: np.ndarray, probabilities: np.ndarray) -> float:
    one_hot = np.eye(probabilities.shape[1], dtype=float)[y_true]
    return float(np.mean(np.sum((probabilities - one_hot) ** 2, axis=1)))


def expected_calibration_error(
    y_true: np.ndarray, probabilities: np.ndarray, bins: int = 15
) -> float:
    confidence = probabilities.max(axis=1)
    prediction = probabilities.argmax(axis=1)
    correct = (prediction == y_true).astype(float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    value = 0.0
    for lower, upper in zip(edges[:-1], edges[1:], strict=True):
        selected = (confidence > lower) & (confidence <= upper)
        if selected.any():
            value += selected.mean() * abs(
                correct[selected].mean() - confidence[selected].mean()
            )
    return float(value)


def forecast_metrics(
    y_true: np.ndarray,
    probabilities: np.ndarray,
    forward_returns_bps: np.ndarray,
) -> dict[str, float | list[list[int]]]:
    if probabilities.shape != (len(y_true), 3):
        raise ValueError("Expected three-class probabilities")
    if not np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-5):
        raise ValueError("Probabilities do not sum to one")
    prediction = probabilities.argmax(axis=1)
    score = probabilities[:, 2] - probabilities[:, 0]
    if np.nanstd(score) <= np.finfo(float).eps:
        # A class-prior forecast has no cross-sectional ordering by design.
        correlation = np.nan
    else:
        correlation = spearmanr(
            score, forward_returns_bps, nan_policy="omit"
        ).statistic
    active = y_true != 1
    directional_accuracy = (
        float((prediction[active] == y_true[active]).mean()) if active.any() else np.nan
    )
    return {
        "accuracy": float(accuracy_score(y_true, prediction)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, prediction)),
        "macro_f1": float(f1_score(y_true, prediction, average="macro", zero_division=0)),
        "log_loss": float(log_loss(y_true, probabilities, labels=[0, 1, 2])),
        "brier": multiclass_brier(y_true, probabilities),
        "ece": expected_calibration_error(y_true, probabilities),
        "rank_ic": float(correlation),
        "directional_accuracy_nonflat": directional_accuracy,
        "confusion_matrix": confusion_matrix(y_true, prediction, labels=[0, 1, 2]).tolist(),
    }


def stationary_bootstrap_indices(
    n: int, expected_block_length: int, rng: np.random.Generator
) -> np.ndarray:
    if n <= 0 or expected_block_length <= 0:
        raise ValueError("n and expected_block_length must be positive")
    restart_probability = 1.0 / expected_block_length
    indices = np.empty(n, dtype=np.int64)
    cursor = 0
    while cursor < n:
        length = min(int(rng.geometric(restart_probability)), n - cursor)
        start = int(rng.integers(0, n))
        indices[cursor : cursor + length] = (
            start + np.arange(length, dtype=np.int64)
        ) % n
        cursor += length
    return indices


def stationary_bootstrap_ci(
    values: np.ndarray,
    statistic: Callable[[np.ndarray], float] = np.mean,
    expected_block_length: int = 60,
    repetitions: int = 1_000,
    confidence: float = 0.95,
    seed: int = 20260117,
) -> tuple[float, float, float]:
    clean = np.asarray(values, dtype=float)
    clean = clean[np.isfinite(clean)]
    if len(clean) < 2:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    estimates = np.empty(repetitions, dtype=float)
    for repetition in range(repetitions):
        indices = stationary_bootstrap_indices(len(clean), expected_block_length, rng)
        estimates[repetition] = statistic(clean[indices])
    alpha = (1.0 - confidence) / 2.0
    return (
        float(statistic(clean)),
        float(np.quantile(estimates, alpha)),
        float(np.quantile(estimates, 1.0 - alpha)),
    )


def paired_log_loss_difference_ci(
    y_true: np.ndarray,
    probabilities_a: np.ndarray,
    probabilities_b: np.ndarray,
    expected_block_length: int = 60,
    repetitions: int = 1_000,
    seed: int = 20260117,
) -> tuple[float, float, float]:
    row = np.arange(len(y_true))
    losses_a = -np.log(np.clip(probabilities_a[row, y_true], 1e-12, 1.0))
    losses_b = -np.log(np.clip(probabilities_b[row, y_true], 1e-12, 1.0))
    return stationary_bootstrap_ci(
        losses_a - losses_b,
        expected_block_length=expected_block_length,
        repetitions=repetitions,
        seed=seed,
    )


def strategy_summary(pnl: np.ndarray, turnover: np.ndarray) -> dict[str, float]:
    pnl = np.asarray(pnl, dtype=float)
    turnover = np.asarray(turnover, dtype=float)
    finite = np.isfinite(pnl)
    pnl = pnl[finite]
    turnover = turnover[finite]
    if not len(pnl):
        return {
            "observations": 0,
            "total_pnl": 0.0,
            "mean_pnl": 0.0,
            "hit_rate": float("nan"),
            "turnover": 0.0,
            "max_drawdown": 0.0,
        }
    cumulative = np.cumsum(pnl)
    drawdown = cumulative - np.maximum.accumulate(np.r_[0.0, cumulative])[-len(cumulative) :]
    return {
        "observations": int(len(pnl)),
        "total_pnl": float(pnl.sum()),
        "mean_pnl": float(pnl.mean()),
        "hit_rate": float((pnl > 0).mean()),
        "turnover": float(turnover.sum()),
        "max_drawdown": float(drawdown.min(initial=0.0)),
    }
