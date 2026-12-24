# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from oflow.features import build_features, feature_matrix, model_feature_names


def test_feature_matrix_is_finite_and_aligned(research_day: pd.DataFrame) -> None:
    featured = build_features(research_day)
    x, y, names = feature_matrix(featured)
    assert x.shape == (len(featured), len(model_feature_names()))
    assert y.shape == (len(featured),)
    assert np.isfinite(x).all()
    assert set(np.unique(y)).issubset({0, 1, 2})
    assert names == model_feature_names()


def test_past_features_do_not_change_when_future_is_perturbed(
    research_day: pd.DataFrame,
) -> None:
    baseline = build_features(research_day)
    changed = research_day.copy()
    cutoff = changed.index[600]
    changed.loc[changed.index >= cutoff, "ofi"] *= 1_000.0
    changed.loc[changed.index >= cutoff, "bid_qty"] *= 5.0
    alternative = build_features(changed)
    shared = baseline.index.intersection(alternative.index)
    before = shared[shared < cutoff]
    columns = model_feature_names()
    np.testing.assert_allclose(
        baseline.loc[before, columns], alternative.loc[before, columns], rtol=0, atol=0
    )


def test_label_uses_configured_future_horizon(research_day: pd.DataFrame) -> None:
    featured = build_features(research_day, horizon_seconds=5)
    first = featured.iloc[0]
    source_position = research_day.index.get_loc(featured.index[0])
    expected = np.log(
        ((research_day.iloc[source_position + 5].bid_px + research_day.iloc[source_position + 5].ask_px) / 2)
        / ((research_day.iloc[source_position].bid_px + research_day.iloc[source_position].ask_px) / 2)
    ) * 10_000
    assert first.forward_return_bps == pytest.approx(expected)


def test_build_features_rejects_multiple_days(research_day: pd.DataFrame) -> None:
    bad = research_day.copy()
    bad.iloc[-1, bad.columns.get_loc("date")] = "2024-01-10"
    with pytest.raises(ValueError, match="one symbol-day"):
        build_features(bad)
