# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Typed configuration loading with explicit validation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class DataConfig:
    venue: str
    primary_symbol: str
    transfer_symbol: str
    train_dates: tuple[str, ...]
    validation_dates: tuple[str, ...]
    test_dates: tuple[str, ...]
    feature_grid_ms: int
    execution_grid_ms: int
    kinds: tuple[str, ...]


@dataclass(frozen=True)
class FeatureConfig:
    horizon_seconds: int
    sequence_length: int
    rolling_windows_seconds: tuple[int, ...]
    flat_threshold_spreads: float


@dataclass(frozen=True)
class ModelConfig:
    max_train_rows: int
    max_validation_rows: int
    logistic_c: float
    xgb_estimators: int
    xgb_depth: int
    xgb_learning_rate: float
    tcn_epochs: int
    tcn_batch_size: int
    tcn_channels: int
    tcn_dropout: float
    patience: int


@dataclass(frozen=True)
class StrategyConfig:
    decision_interval_seconds: int
    position_horizon_seconds: int
    signal_buffer_bps: float
    taker_fee_bps: tuple[float, ...]
    maker_fee_bps: tuple[float, ...]
    latency_ms: tuple[int, ...]
    queue_fraction: tuple[float, ...]
    order_quantity: float
    max_inventory: float
    inventory_penalty_bps: float
    quote_interval_seconds: int
    terminal_taker_fee_bps: float


@dataclass(frozen=True)
class ProjectConfig:
    title: str
    author: str
    seed: int
    data: DataConfig
    features: FeatureConfig
    models: ModelConfig
    strategies: StrategyConfig


def _tuple(values: list[Any]) -> tuple[Any, ...]:
    return tuple(values)


def load_config(path: str | Path) -> ProjectConfig:
    """Load and validate the capstone YAML configuration."""
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as stream:
        raw = yaml.safe_load(stream)

    project = raw["project"]
    data = raw["data"]
    features = raw["features"]
    models = raw["models"]
    strategies = raw["strategies"]

    cfg = ProjectConfig(
        title=str(project["title"]),
        author=str(project["author"]),
        seed=int(project["seed"]),
        data=DataConfig(
            venue=str(data["venue"]),
            primary_symbol=str(data["primary_symbol"]),
            transfer_symbol=str(data["transfer_symbol"]),
            train_dates=_tuple(data["train_dates"]),
            validation_dates=_tuple(data["validation_dates"]),
            test_dates=_tuple(data["test_dates"]),
            feature_grid_ms=int(data["feature_grid_ms"]),
            execution_grid_ms=int(data["execution_grid_ms"]),
            kinds=_tuple(data["kinds"]),
        ),
        features=FeatureConfig(
            horizon_seconds=int(features["horizon_seconds"]),
            sequence_length=int(features["sequence_length"]),
            rolling_windows_seconds=tuple(
                int(value) for value in features["rolling_windows_seconds"]
            ),
            flat_threshold_spreads=float(features["flat_threshold_spreads"]),
        ),
        models=ModelConfig(**models),
        strategies=StrategyConfig(
            decision_interval_seconds=int(strategies["decision_interval_seconds"]),
            position_horizon_seconds=int(strategies["position_horizon_seconds"]),
            signal_buffer_bps=float(strategies["signal_buffer_bps"]),
            taker_fee_bps=tuple(float(x) for x in strategies["taker_fee_bps"]),
            maker_fee_bps=tuple(float(x) for x in strategies["maker_fee_bps"]),
            latency_ms=tuple(int(x) for x in strategies["latency_ms"]),
            queue_fraction=tuple(float(x) for x in strategies["queue_fraction"]),
            order_quantity=float(strategies["order_quantity"]),
            max_inventory=float(strategies["max_inventory"]),
            inventory_penalty_bps=float(strategies["inventory_penalty_bps"]),
            quote_interval_seconds=int(strategies["quote_interval_seconds"]),
            terminal_taker_fee_bps=float(strategies["terminal_taker_fee_bps"]),
        ),
    )
    _validate(cfg)
    return cfg


def _validate(cfg: ProjectConfig) -> None:
    if cfg.data.feature_grid_ms <= 0 or cfg.data.execution_grid_ms <= 0:
        raise ValueError("Grid widths must be positive")
    if cfg.data.feature_grid_ms % cfg.data.execution_grid_ms:
        raise ValueError("Feature grid must be an integer multiple of execution grid")
    if set(cfg.data.train_dates) & set(cfg.data.validation_dates):
        raise ValueError("Training and validation dates overlap")
    if set(cfg.data.train_dates) & set(cfg.data.test_dates):
        raise ValueError("Training and test dates overlap")
    if set(cfg.data.validation_dates) & set(cfg.data.test_dates):
        raise ValueError("Validation and test dates overlap")
    ordered = [*cfg.data.train_dates, *cfg.data.validation_dates, *cfg.data.test_dates]
    if ordered != sorted(ordered):
        raise ValueError("Dates must form one strictly chronological protocol")
    if cfg.features.horizon_seconds <= 0:
        raise ValueError("Prediction horizon must be positive")
    if cfg.strategies.max_inventory <= 0 or cfg.strategies.order_quantity <= 0:
        raise ValueError("Inventory and order size must be positive")
    if not 0.0 <= min(cfg.strategies.queue_fraction) <= max(
        cfg.strategies.queue_fraction
    ) <= 1.0:
        raise ValueError("Queue fractions must lie in [0, 1]")
