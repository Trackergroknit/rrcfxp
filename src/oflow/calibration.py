# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Held-out temperature scaling for multiclass probabilities."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.metrics import log_loss


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(axis=1, keepdims=True)
    exponent = np.exp(shifted)
    return exponent / exponent.sum(axis=1, keepdims=True)


@dataclass
class TemperatureScaler:
    temperature: float = 1.0

    def fit(self, probabilities: np.ndarray, y_true: np.ndarray) -> "TemperatureScaler":
        clipped = np.clip(np.asarray(probabilities, dtype=float), 1e-12, 1.0)
        logits = np.log(clipped)

        def objective(log_temperature: float) -> float:
            temperature = np.exp(log_temperature)
            calibrated = _softmax(logits / temperature)
            return float(log_loss(y_true, calibrated, labels=[0, 1, 2]))

        result = minimize_scalar(
            objective,
            bounds=(np.log(0.15), np.log(8.0)),
            method="bounded",
            options={"xatol": 1e-4},
        )
        if not result.success:
            raise RuntimeError(f"Temperature optimization failed: {result.message}")
        self.temperature = float(np.exp(result.x))
        return self

    def transform(self, probabilities: np.ndarray) -> np.ndarray:
        clipped = np.clip(np.asarray(probabilities, dtype=float), 1e-12, 1.0)
        return _softmax(np.log(clipped) / self.temperature)

    def fit_transform(
        self, probabilities: np.ndarray, y_true: np.ndarray
    ) -> np.ndarray:
        return self.fit(probabilities, y_true).transform(probabilities)
