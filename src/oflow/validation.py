# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Chronological and purged validation utilities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import numpy as np
import pandas as pd


def assert_strict_chronology(
    train: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame
) -> None:
    for name, frame in (
        ("train", train),
        ("validation", validation),
        ("test", test),
    ):
        if frame.empty:
            raise ValueError(f"{name} split is empty")
        if not frame.index.is_monotonic_increasing:
            raise ValueError(f"{name} split is not chronologically ordered")
    if train.index.max() >= validation.index.min():
        raise ValueError("Training reaches into validation")
    if validation.index.max() >= test.index.min():
        raise ValueError("Validation reaches into test")


@dataclass(frozen=True)
class PurgedWalkForwardSplit:
    """Expanding-window splits with label-horizon purging and an embargo."""

    n_splits: int = 5
    purge: int = 5
    embargo: int = 5
    minimum_train_size: int = 1_000

    def split(self, n_samples: int) -> Iterator[tuple[np.ndarray, np.ndarray]]:
        if n_samples <= self.minimum_train_size + self.n_splits:
            raise ValueError("Not enough observations for requested walk-forward split")
        remaining = n_samples - self.minimum_train_size
        fold_size = remaining // self.n_splits
        if fold_size <= self.purge + self.embargo:
            raise ValueError("Fold is too short for purge and embargo")
        for fold in range(self.n_splits):
            validation_start = self.minimum_train_size + fold * fold_size
            validation_end = (
                n_samples
                if fold == self.n_splits - 1
                else validation_start + fold_size
            )
            train_end = max(0, validation_start - self.purge)
            test_start = min(validation_end, validation_start + self.embargo)
            train_idx = np.arange(0, train_end, dtype=np.int64)
            validation_idx = np.arange(test_start, validation_end, dtype=np.int64)
            if len(train_idx) and len(validation_idx):
                yield train_idx, validation_idx


def deterministic_subsample(
    n_rows: int, max_rows: int, seed: int
) -> np.ndarray:
    """Sample training rows deterministically without altering evaluation rows."""
    if max_rows <= 0:
        raise ValueError("max_rows must be positive")
    if n_rows <= max_rows:
        return np.arange(n_rows, dtype=np.int64)
    rng = np.random.default_rng(seed)
    return np.sort(rng.choice(n_rows, size=max_rows, replace=False))
