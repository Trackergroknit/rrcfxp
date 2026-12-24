from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from oflow.tcn import valid_sequence_endpoints
from oflow.validation import PurgedWalkForwardSplit, deterministic_subsample


def test_sequences_never_cross_segments() -> None:
    groups = np.array(["a"] * 5 + ["b"] * 4)
    endpoints = valid_sequence_endpoints(groups, sequence_length=3)
    np.testing.assert_array_equal(endpoints, np.array([2, 3, 4, 7, 8]))
    for endpoint in endpoints:
        assert len(set(groups[endpoint - 2 : endpoint + 1])) == 1


def test_deterministic_subsample_is_sorted_and_repeatable() -> None:
    left = deterministic_subsample(100, 17, 42)
    right = deterministic_subsample(100, 17, 42)
    np.testing.assert_array_equal(left, right)
    assert np.all(np.diff(left) > 0)


def test_purged_split_has_required_gap() -> None:
    splitter = PurgedWalkForwardSplit(
        n_splits=3, purge=5, embargo=4, minimum_train_size=30
    )
    for train, validation in splitter.split(120):
        assert train.max() <= validation.min() - 9


def test_purged_split_rejects_tiny_dataset() -> None:
    with pytest.raises(ValueError, match="Not enough"):
        list(PurgedWalkForwardSplit(minimum_train_size=100).split(103))
