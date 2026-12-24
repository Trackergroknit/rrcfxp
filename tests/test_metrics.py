# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import numpy as np
import pytest

from oflow.calibration import TemperatureScaler
from oflow.metrics import (
    expected_calibration_error,
    multiclass_brier,
    stationary_bootstrap_ci,
    stationary_bootstrap_indices,
    strategy_summary,
)


def test_proper_scoring_rules_are_zero_for_perfect_forecast() -> None:
    y = np.array([0, 1, 2])
    probability = np.eye(3)
    assert multiclass_brier(y, probability) == pytest.approx(0.0)
    assert expected_calibration_error(y, probability) == pytest.approx(0.0)


def test_temperature_scaler_outputs_probabilities() -> None:
    raw = np.array([[0.8, 0.1, 0.1], [0.2, 0.7, 0.1], [0.1, 0.2, 0.7]])
    scaler = TemperatureScaler().fit(raw, np.array([0, 1, 2]))
    calibrated = scaler.transform(raw)
    np.testing.assert_allclose(calibrated.sum(axis=1), 1.0)
    assert np.all(calibrated > 0)


def test_stationary_bootstrap_is_seed_reproducible() -> None:
    rng_a = np.random.default_rng(12)
    rng_b = np.random.default_rng(12)
    np.testing.assert_array_equal(
        stationary_bootstrap_indices(50, 7, rng_a),
        stationary_bootstrap_indices(50, 7, rng_b),
    )
    left = stationary_bootstrap_ci(np.arange(30.0), repetitions=40, seed=9)
    right = stationary_bootstrap_ci(np.arange(30.0), repetitions=40, seed=9)
    assert left == right


def test_strategy_summary_drawdown() -> None:
    summary = strategy_summary(np.array([2.0, -5.0, 1.0]), np.ones(3))
    assert summary["total_pnl"] == pytest.approx(-2.0)
    assert summary["max_drawdown"] == pytest.approx(-5.0)
