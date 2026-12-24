# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Interpretable and boosted probability models with held-out calibration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from .calibration import TemperatureScaler


def class_sample_weights(y: np.ndarray) -> np.ndarray:
    counts = np.bincount(y, minlength=3).astype(float)
    if np.any(counts == 0):
        raise ValueError(f"All classes must occur in training data; counts={counts.tolist()}")
    weights = len(y) / (3.0 * counts)
    return weights[y]


@dataclass
class PriorProbabilityModel:
    probabilities: np.ndarray

    @classmethod
    def fit(cls, y: np.ndarray) -> "PriorProbabilityModel":
        counts = np.bincount(y, minlength=3).astype(float)
        probabilities = (counts + 1.0) / (counts.sum() + 3.0)
        return cls(probabilities=probabilities)

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        return np.tile(self.probabilities, (len(x), 1))


@dataclass
class CalibratedProbabilityModel:
    estimator: Any
    feature_indices: np.ndarray
    scaler: TemperatureScaler

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        raw = self.estimator.predict_proba(x[:, self.feature_indices])
        return self.scaler.transform(raw)


def fit_tabular_models(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_validation: np.ndarray,
    y_validation: np.ndarray,
    feature_names: list[str],
    logistic_c: float,
    xgb_estimators: int,
    xgb_depth: int,
    xgb_learning_rate: float,
    seed: int,
) -> dict[str, PriorProbabilityModel | CalibratedProbabilityModel]:
    """Fit nested baselines and one nonlinear tabular model."""
    prior = PriorProbabilityModel.fit(y_train)
    queue_names = [
        "queue_imbalance",
        "microprice_deviation_bps",
        "ofi_5s_normalized",
        "trade_imbalance_5s",
    ]
    queue_indices = np.array([feature_names.index(name) for name in queue_names])
    all_indices = np.arange(x_train.shape[1], dtype=np.int64)

    queue_estimator = Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "model",
                LogisticRegression(
                    C=logistic_c,
                    class_weight="balanced",
                    max_iter=500,
                    solver="lbfgs",
                    random_state=seed,
                ),
            ),
        ]
    )
    queue_estimator.fit(x_train[:, queue_indices], y_train)
    queue_scaler = TemperatureScaler().fit(
        queue_estimator.predict_proba(x_validation[:, queue_indices]), y_validation
    )

    logistic_estimator = Pipeline(
        [
            ("scale", StandardScaler()),
            (
                "model",
                LogisticRegression(
                    C=logistic_c,
                    class_weight="balanced",
                    max_iter=500,
                    solver="lbfgs",
                    random_state=seed,
                ),
            ),
        ]
    )
    logistic_estimator.fit(x_train, y_train)
    logistic_scaler = TemperatureScaler().fit(
        logistic_estimator.predict_proba(x_validation), y_validation
    )

    boosted_estimator = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        n_estimators=xgb_estimators,
        max_depth=xgb_depth,
        learning_rate=xgb_learning_rate,
        min_child_weight=20,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.05,
        reg_lambda=2.0,
        max_bin=256,
        tree_method="hist",
        eval_metric="mlogloss",
        early_stopping_rounds=40,
        n_jobs=6,
        random_state=seed,
    )
    boosted_estimator.fit(
        x_train,
        y_train,
        sample_weight=class_sample_weights(y_train),
        eval_set=[(x_validation, y_validation)],
        verbose=False,
    )
    boosted_scaler = TemperatureScaler().fit(
        boosted_estimator.predict_proba(x_validation), y_validation
    )

    return {
        "class_prior": prior,
        "queue_logit": CalibratedProbabilityModel(
            queue_estimator, queue_indices, queue_scaler
        ),
        "regularized_logit": CalibratedProbabilityModel(
            logistic_estimator, all_indices, logistic_scaler
        ),
        "xgboost": CalibratedProbabilityModel(
            boosted_estimator, all_indices, boosted_scaler
        ),
    }


def fit_xgboost_model(
    x_train: np.ndarray,
    y_train: np.ndarray,
    x_validation: np.ndarray,
    y_validation: np.ndarray,
    feature_indices: np.ndarray,
    n_estimators: int,
    max_depth: int,
    learning_rate: float,
    seed: int,
) -> CalibratedProbabilityModel:
    """Fit one calibrated boosted model, used for controlled feature ablations."""
    estimator = XGBClassifier(
        objective="multi:softprob",
        num_class=3,
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        min_child_weight=20,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.05,
        reg_lambda=2.0,
        tree_method="hist",
        eval_metric="mlogloss",
        early_stopping_rounds=30,
        n_jobs=6,
        random_state=seed,
    )
    estimator.fit(
        x_train[:, feature_indices],
        y_train,
        sample_weight=class_sample_weights(y_train),
        eval_set=[(x_validation[:, feature_indices], y_validation)],
        verbose=False,
    )
    scaler = TemperatureScaler().fit(
        estimator.predict_proba(x_validation[:, feature_indices]), y_validation
    )
    return CalibratedProbabilityModel(estimator, feature_indices, scaler)


def xgboost_feature_importance(
    model: CalibratedProbabilityModel, feature_names: list[str]
) -> dict[str, float]:
    if not isinstance(model.estimator, XGBClassifier):
        raise TypeError("Feature importance requires an XGBClassifier")
    values = model.estimator.feature_importances_
    return {
        name: float(value)
        for name, value in sorted(
            zip(feature_names, values, strict=True), key=lambda item: item[1], reverse=True
        )
    }
