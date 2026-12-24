# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""End-to-end model estimation, evaluation, ablation, and inference artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr

from .config import ProjectConfig
from .features import feature_matrix, model_feature_names
from .metrics import forecast_metrics, paired_log_loss_difference_ci
from .models import (
    CalibratedProbabilityModel,
    PriorProbabilityModel,
    fit_tabular_models,
    fit_xgboost_model,
    xgboost_feature_importance,
)
from .tcn import TCNBundle, fit_tcn, valid_sequence_endpoints
from .validation import assert_strict_chronology, deterministic_subsample
from .workflow import load_feature_days


ProbabilityModel = PriorProbabilityModel | CalibratedProbabilityModel


def _evaluate(
    frame: pd.DataFrame,
    x: np.ndarray,
    y: np.ndarray,
    tabular: dict[str, ProbabilityModel],
    tcn: TCNBundle,
    split: str,
    instrument: str,
) -> tuple[list[dict[str, object]], pd.DataFrame, dict[str, np.ndarray]]:
    groups = frame["segment_id"].to_numpy()
    endpoints = valid_sequence_endpoints(groups, tcn.sequence_length)
    if not len(endpoints):
        raise ValueError(f"No valid temporal sequences in {instrument} {split}")
    probabilities: dict[str, np.ndarray] = {
        name: model.predict_proba(x)[endpoints] for name, model in tabular.items()
    }
    tcn_endpoints, tcn_probabilities = tcn.predict_proba(x, y, groups)
    if not np.array_equal(endpoints, tcn_endpoints):
        raise AssertionError("Temporal and tabular evaluation rows are misaligned")
    probabilities["tcn"] = tcn_probabilities

    selected = frame.iloc[endpoints].copy()
    metrics: list[dict[str, object]] = []
    y_selected = y[endpoints]
    returns = selected["forward_return_bps"].to_numpy()
    for name, values in probabilities.items():
        row = forecast_metrics(y_selected, values, returns)
        row.update(
            {
                "split": split,
                "instrument": instrument,
                "model": name,
                "observations": len(selected),
            }
        )
        metrics.append(row)
        selected[f"p_down__{name}"] = values[:, 0]
        selected[f"p_flat__{name}"] = values[:, 1]
        selected[f"p_up__{name}"] = values[:, 2]
        selected[f"score__{name}"] = values[:, 2] - values[:, 0]
    return metrics, selected, probabilities


def _signal_decay(predictions: pd.DataFrame, models: list[str]) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for segment, day in predictions.groupby("segment_id", sort=True):
        for horizon in (1, 5, 10, 20, 60):
            future_return = np.log(day["mid"].shift(-horizon) / day["mid"]) * 10_000.0
            valid = future_return.notna()
            for model in models:
                score = day[f"score__{model}"]
                if score[valid].std() <= np.finfo(float).eps:
                    rank_ic = np.nan
                else:
                    rank_ic = spearmanr(
                        score[valid], future_return[valid], nan_policy="omit"
                    ).statistic
                rows.append(
                    {
                        "segment_id": segment,
                        "model": model,
                        "horizon_seconds": horizon,
                        "rank_ic": float(rank_ic),
                        "mean_signed_return_bps": float(
                            (np.sign(score[valid]) * future_return[valid]).mean()
                        ),
                        "observations": int(valid.sum()),
                    }
                )
    return pd.DataFrame(rows)


def _regime_metrics(predictions: pd.DataFrame, model: str) -> pd.DataFrame:
    frame = predictions.copy()
    frame["volatility_regime"] = pd.qcut(
        frame["volatility_60s_bps"],
        q=3,
        labels=["low", "medium", "high"],
        duplicates="drop",
    )
    spread_median = frame["spread_bps"].median()
    frame["spread_regime"] = np.where(
        frame["spread_bps"] <= spread_median, "tight", "wide"
    )
    rows: list[dict[str, object]] = []
    probability_columns = [
        f"p_down__{model}",
        f"p_flat__{model}",
        f"p_up__{model}",
    ]
    for regime_type in ("volatility_regime", "spread_regime"):
        for regime, group in frame.groupby(regime_type, observed=True):
            values = forecast_metrics(
                group["target_class"].to_numpy(np.int64),
                group[probability_columns].to_numpy(),
                group["forward_return_bps"].to_numpy(),
            )
            rows.append(
                {
                    "model": model,
                    "regime_type": regime_type,
                    "regime": str(regime),
                    "observations": len(group),
                    "macro_f1": values["macro_f1"],
                    "log_loss": values["log_loss"],
                    "rank_ic": values["rank_ic"],
                }
            )
    return pd.DataFrame(rows)


def _ablation_families(feature_names: list[str]) -> dict[str, list[int]]:
    rules = {
        "order_flow": lambda name: any(
            token in name for token in ("ofi_", "trade_", "queue_", "microprice")
        ),
        "liquidity_context": lambda name: any(
            token in name
            for token in ("spread", "depth_", "quote_", "latency", "age")
        ),
        "price_volatility": lambda name: name.startswith("return_")
        or name.startswith("volatility_"),
        "clock": lambda name: name.startswith("hour_"),
    }
    return {
        family: [index for index, name in enumerate(feature_names) if rule(name)]
        for family, rule in rules.items()
    }


def run_research(
    cfg: ProjectConfig,
    processed_dir: str | Path,
    model_dir: str | Path,
    results_dir: str | Path,
) -> dict[str, object]:
    processed = Path(processed_dir)
    models_out = Path(model_dir)
    results = Path(results_dir)
    tables = results / "tables"
    predictions_dir = results / "predictions"
    models_out.mkdir(parents=True, exist_ok=True)
    tables.mkdir(parents=True, exist_ok=True)
    predictions_dir.mkdir(parents=True, exist_ok=True)

    train = load_feature_days(
        processed, cfg.data.primary_symbol, cfg.data.train_dates
    )
    validation = load_feature_days(
        processed, cfg.data.primary_symbol, cfg.data.validation_dates
    )
    test = load_feature_days(processed, cfg.data.primary_symbol, cfg.data.test_dates)
    transfer = load_feature_days(
        processed, cfg.data.transfer_symbol, cfg.data.test_dates
    )
    assert_strict_chronology(train, validation, test)

    windows = cfg.features.rolling_windows_seconds
    x_train, y_train, feature_names = feature_matrix(train, windows)
    x_validation, y_validation, _ = feature_matrix(validation, windows)
    x_test, y_test, _ = feature_matrix(test, windows)
    x_transfer, y_transfer, _ = feature_matrix(transfer, windows)
    train_indices = deterministic_subsample(
        len(train), cfg.models.max_train_rows, cfg.seed
    )
    validation_indices = deterministic_subsample(
        len(validation), cfg.models.max_validation_rows, cfg.seed + 1
    )
    train_x_fit, train_y_fit = x_train[train_indices], y_train[train_indices]
    validation_x_fit, validation_y_fit = (
        x_validation[validation_indices],
        y_validation[validation_indices],
    )

    tabular = fit_tabular_models(
        train_x_fit,
        train_y_fit,
        validation_x_fit,
        validation_y_fit,
        feature_names,
        logistic_c=cfg.models.logistic_c,
        xgb_estimators=cfg.models.xgb_estimators,
        xgb_depth=cfg.models.xgb_depth,
        xgb_learning_rate=cfg.models.xgb_learning_rate,
        seed=cfg.seed,
    )
    tcn, history = fit_tcn(
        x_train,
        y_train,
        train["segment_id"].to_numpy(),
        x_validation,
        y_validation,
        validation["segment_id"].to_numpy(),
        sequence_length=cfg.features.sequence_length,
        channels=cfg.models.tcn_channels,
        dropout=cfg.models.tcn_dropout,
        epochs=cfg.models.tcn_epochs,
        batch_size=cfg.models.tcn_batch_size,
        patience=cfg.models.patience,
        max_train_sequences=cfg.models.max_train_rows,
        max_validation_sequences=cfg.models.max_validation_rows,
        seed=cfg.seed,
    )
    joblib.dump(tabular, models_out / "tabular_models.joblib", compress=3)
    torch.save(
        {
            "state_dict": tcn.model.state_dict(),
            "mean": tcn.mean,
            "scale": tcn.scale,
            "sequence_length": tcn.sequence_length,
            "temperature": tcn.calibration.temperature,
            "feature_names": feature_names,
        },
        models_out / "tcn_state.pt",
    )
    pd.DataFrame(history).to_csv(tables / "tcn_training_history.csv", index=False)

    all_metrics: list[dict[str, object]] = []
    validation_metrics, validation_predictions, _ = _evaluate(
        validation,
        x_validation,
        y_validation,
        tabular,
        tcn,
        split="validation",
        instrument=cfg.data.primary_symbol,
    )
    test_metrics, test_predictions, test_probabilities = _evaluate(
        test,
        x_test,
        y_test,
        tabular,
        tcn,
        split="test",
        instrument=cfg.data.primary_symbol,
    )
    transfer_metrics, transfer_predictions, _ = _evaluate(
        transfer,
        x_transfer,
        y_transfer,
        tabular,
        tcn,
        split="cross_asset_test",
        instrument=cfg.data.transfer_symbol,
    )
    all_metrics.extend(validation_metrics + test_metrics + transfer_metrics)
    metrics_frame = pd.DataFrame(all_metrics)
    scalar_columns = [
        column for column in metrics_frame.columns if column != "confusion_matrix"
    ]
    metrics_frame[scalar_columns].to_csv(tables / "forecast_metrics.csv", index=False)
    confusion = metrics_frame[
        ["split", "instrument", "model", "confusion_matrix"]
    ].copy()
    confusion["confusion_matrix"] = confusion["confusion_matrix"].map(json.dumps)
    confusion.to_csv(tables / "confusion_matrices.csv", index=False)

    test_predictions.to_parquet(
        predictions_dir / f"predictions-{cfg.data.primary_symbol}-test.parquet"
    )
    transfer_predictions.to_parquet(
        predictions_dir / f"predictions-{cfg.data.transfer_symbol}-test.parquet"
    )
    validation_predictions.to_parquet(
        predictions_dir / f"predictions-{cfg.data.primary_symbol}-validation.parquet"
    )

    importance = xgboost_feature_importance(tabular["xgboost"], feature_names)
    pd.DataFrame(
        {"feature": list(importance), "importance": list(importance.values())}
    ).to_csv(tables / "xgboost_feature_importance.csv", index=False)

    test_endpoints = valid_sequence_endpoints(
        test["segment_id"].to_numpy(), cfg.features.sequence_length
    )
    ablation_rows: list[dict[str, object]] = []
    full_test_log_loss = next(
        row["log_loss"]
        for row in test_metrics
        if row["model"] == "xgboost"
    )
    families = _ablation_families(feature_names)
    all_feature_indices = np.arange(len(feature_names), dtype=np.int64)
    for ablation_number, (family, removed) in enumerate(families.items(), start=1):
        retained = np.setdiff1d(all_feature_indices, np.asarray(removed, dtype=np.int64))
        ablated = fit_xgboost_model(
            train_x_fit,
            train_y_fit,
            validation_x_fit,
            validation_y_fit,
            retained,
            n_estimators=max(220, cfg.models.xgb_estimators // 2),
            max_depth=cfg.models.xgb_depth,
            learning_rate=cfg.models.xgb_learning_rate,
            seed=cfg.seed + ablation_number,
        )
        probability = ablated.predict_proba(x_test)[test_endpoints]
        metric = forecast_metrics(
            y_test[test_endpoints],
            probability,
            test.iloc[test_endpoints]["forward_return_bps"].to_numpy(),
        )
        ablation_rows.append(
            {
                "removed_family": family,
                "removed_features": len(removed),
                "retained_features": len(retained),
                "test_log_loss": metric["log_loss"],
                "delta_log_loss_vs_full": float(metric["log_loss"] - full_test_log_loss),
                "test_macro_f1": metric["macro_f1"],
                "test_rank_ic": metric["rank_ic"],
            }
        )
    pd.DataFrame(ablation_rows).to_csv(tables / "feature_ablations.csv", index=False)

    model_names = list(test_probabilities)
    decay = _signal_decay(test_predictions, model_names)
    decay.to_csv(tables / "signal_decay.csv", index=False)
    regimes = _regime_metrics(test_predictions, "xgboost")
    regimes.to_csv(tables / "regime_metrics.csv", index=False)

    y_selected = y_test[test_endpoints]
    comparison_rows = []
    for left, right in (
        ("xgboost", "class_prior"),
        ("xgboost", "regularized_logit"),
        ("tcn", "xgboost"),
    ):
        estimate, lower, upper = paired_log_loss_difference_ci(
            y_selected,
            test_probabilities[left],
            test_probabilities[right],
            expected_block_length=300,
            repetitions=400,
            seed=cfg.seed,
        )
        comparison_rows.append(
            {
                "loss_model_a": left,
                "loss_model_b": right,
                "mean_log_loss_a_minus_b": estimate,
                "ci_95_lower": lower,
                "ci_95_upper": upper,
                "block_length_seconds": 300,
                "bootstrap_repetitions": 400,
            }
        )
    pd.DataFrame(comparison_rows).to_csv(
        tables / "paired_bootstrap_comparisons.csv", index=False
    )

    nonflat = train["target_class"] != 1
    move_scale_bps = float(
        train.loc[nonflat, "forward_return_bps"].abs().median()
    )
    temperatures = {
        name: (
            float(model.scaler.temperature)
            if isinstance(model, CalibratedProbabilityModel)
            else 1.0
        )
        for name, model in tabular.items()
    }
    temperatures["tcn"] = float(tcn.calibration.temperature)
    manifest = {
        "seed": cfg.seed,
        "feature_names": feature_names,
        "prediction_horizon_seconds": cfg.features.horizon_seconds,
        "sequence_length": cfg.features.sequence_length,
        "train_dates": list(cfg.data.train_dates),
        "validation_dates": list(cfg.data.validation_dates),
        "test_dates": list(cfg.data.test_dates),
        "primary_symbol": cfg.data.primary_symbol,
        "transfer_symbol": cfg.data.transfer_symbol,
        "training_rows": len(train),
        "tabular_fit_rows": len(train_indices),
        "validation_rows": len(validation),
        "test_rows": len(test_predictions),
        "transfer_rows": len(transfer_predictions),
        "move_scale_bps": move_scale_bps,
        "temperatures": temperatures,
        "test_was_not_used_for_fitting_or_calibration": True,
    }
    (results / "experiment_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest
