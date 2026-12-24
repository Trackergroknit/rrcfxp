# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from __future__ import annotations

import zipfile
from pathlib import Path

import pandas as pd
import pytest

from oflow.data import _aggregate_quote_chunk, aggregate_depth, sha256, verify_checksum


def test_depth_timestamps_are_epoch_milliseconds(tmp_path: Path) -> None:
    archive = tmp_path / "TEST-bookDepth-2024-01-02.zip"
    csv = (
        "timestamp,percentage,depth,notional\n"
        "2024-01-02 00:00:09,-1,10,100\n"
        "2024-01-02 00:00:09,1,8,80\n"
        "2024-01-02 00:00:09,-2,15,150\n"
        "2024-01-02 00:00:09,2,12,120\n"
        "2024-01-02 00:00:09,-5,20,200\n"
        "2024-01-02 00:00:09,5,17,170\n"
    )
    with zipfile.ZipFile(archive, "w") as zipped:
        zipped.writestr("depth.csv", csv)
    output = aggregate_depth(archive, grid_ms=1_000)
    expected = int(pd.Timestamp("2024-01-02 00:00:10", tz="UTC").timestamp() * 1_000)
    assert output.index[0] == expected
    assert output.iloc[0].depth_imbalance_1pct == pytest.approx((10 - 8) / 18)


def test_first_quote_is_not_a_revision_without_prior_state() -> None:
    frame = pd.DataFrame(
        {
            "best_bid_price": [100.0, 100.0, 100.1],
            "best_bid_qty": [2.0, 2.5, 1.0],
            "best_ask_price": [100.2, 100.2, 100.2],
            "best_ask_qty": [3.0, 2.5, 2.0],
            "event_time": [1_001, 1_002, 1_003],
            "transaction_time": [1_000, 1_001, 1_002],
        }
    )
    output = _aggregate_quote_chunk(frame, 1_000, previous=None, include_flow=True)
    assert output.iloc[0].bid_revisions == 1
    assert output.iloc[0].ask_revisions == 0


def test_checksum_verification_fails_closed(tmp_path: Path) -> None:
    archive = tmp_path / "archive.zip"
    archive.write_bytes(b"research")
    archive.with_name("archive.zip.CHECKSUM").write_text(
        f"{sha256(archive)}  archive.zip\n", encoding="utf-8"
    )
    assert verify_checksum(archive) == sha256(archive)
    archive.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="Checksum mismatch"):
        verify_checksum(archive)
