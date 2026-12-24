# free signals: https://194-242-56-10.sslip.io/m/gh
"""Dataset preparation workflow shared by the CLI and reproducibility scripts."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from .config import ProjectConfig
from .data import download_archives, prepare_day
from .features import build_features


def study_dates(cfg: ProjectConfig) -> tuple[str, ...]:
    return (
        *cfg.data.train_dates,
        *cfg.data.validation_dates,
        *cfg.data.test_dates,
    )


def download_study(cfg: ProjectConfig, raw_dir: str | Path) -> list[Path]:
    design = {
        cfg.data.primary_symbol: study_dates(cfg),
        cfg.data.transfer_symbol: cfg.data.test_dates,
    }
    return download_archives(raw_dir, design, kinds=cfg.data.kinds)


def prepare_study(
    cfg: ProjectConfig,
    raw_dir: str | Path,
    processed_dir: str | Path,
) -> pd.DataFrame:
    processed = Path(processed_dir)
    processed.mkdir(parents=True, exist_ok=True)
    reports = []
    for symbol, dates in (
        (cfg.data.primary_symbol, study_dates(cfg)),
        (cfg.data.transfer_symbol, cfg.data.test_dates),
    ):
        for date in dates:
            report = prepare_day(
                raw_dir=raw_dir,
                processed_dir=processed,
                symbol=symbol,
                date=date,
                feature_grid_ms=cfg.data.feature_grid_ms,
                execution_grid_ms=cfg.data.execution_grid_ms,
                include_execution=date in cfg.data.test_dates,
            )
            reports.append(asdict(report))
    quality = pd.DataFrame(reports)
    quality.to_csv(processed / "data_quality.csv", index=False)
    (processed / "data_quality.json").write_text(
        json.dumps(reports, indent=2), encoding="utf-8"
    )
    return quality


def build_feature_study(
    cfg: ProjectConfig,
    processed_dir: str | Path,
) -> pd.DataFrame:
    processed = Path(processed_dir)
    feature_dir = processed / "features"
    feature_dir.mkdir(parents=True, exist_ok=True)
    summaries: list[dict[str, object]] = []
    for symbol, dates in (
        (cfg.data.primary_symbol, study_dates(cfg)),
        (cfg.data.transfer_symbol, cfg.data.test_dates),
    ):
        for date in dates:
            source = processed / f"research-{symbol}-{date}.parquet"
            frame = pd.read_parquet(source)
            featured = build_features(
                frame,
                horizon_seconds=cfg.features.horizon_seconds,
                windows=cfg.features.rolling_windows_seconds,
                flat_threshold_spreads=cfg.features.flat_threshold_spreads,
            )
            if featured.empty:
                raise ValueError(
                    f"Feature construction produced no eligible rows for {symbol} {date}"
                )
            destination = feature_dir / f"features-{symbol}-{date}.parquet"
            featured.to_parquet(destination, index=True)
            distribution = featured["target_class"].value_counts(normalize=True)
            summaries.append(
                {
                    "symbol": symbol,
                    "date": date,
                    "rows": len(featured),
                    "down_share": float(distribution.get(0, 0.0)),
                    "flat_share": float(distribution.get(1, 0.0)),
                    "up_share": float(distribution.get(2, 0.0)),
                    "mean_spread_bps": float(featured["spread_bps"].mean()),
                    "median_quote_updates_per_second": float(
                        featured["quote_updates"].median()
                    ),
                    "median_trades_per_second": float(
                        featured["trade_count"].median()
                    ),
                }
            )
    summary = pd.DataFrame(summaries)
    summary.to_csv(processed / "feature_summary.csv", index=False)
    return summary


def load_feature_days(
    processed_dir: str | Path, symbol: str, dates: tuple[str, ...]
) -> pd.DataFrame:
    root = Path(processed_dir) / "features"
    frames = [
        pd.read_parquet(root / f"features-{symbol}-{date}.parquet") for date in dates
    ]
    output = pd.concat(frames).sort_index(kind="stable")
    if output.index.has_duplicates:
        raise ValueError(f"Duplicate decision timestamps for {symbol}")
    return output
