# free signals: https://194-242-56-10.sslip.io/m/gh
"""Run the out-of-sample execution and market-making experiments."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from .backtest import MarketMakerParameters, run_market_maker_day, run_taker_day
from .config import ProjectConfig
from .metrics import stationary_bootstrap_ci


def _probabilities(frame: pd.DataFrame, model: str) -> np.ndarray:
    return frame[
        [f"p_down__{model}", f"p_flat__{model}", f"p_up__{model}"]
    ].to_numpy()


def _prediction_models(frame: pd.DataFrame) -> list[str]:
    return sorted(column.split("__", 1)[1] for column in frame if column.startswith("p_down__"))


def _load_execution_day(
    processed: Path, symbol: str, date: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    execution = pd.read_parquet(processed / f"execution-{symbol}-{date}.parquet")
    trades = pd.read_parquet(processed / f"trades-{symbol}-{date}.parquet")
    execution = execution.sort_index(kind="stable")
    trades = trades.sort_values(["transact_time", "agg_trade_id"], kind="stable")
    return execution, trades


def _summarize_taker(
    frames: list[pd.DataFrame], seed: int
) -> dict[str, float]:
    nonempty = [frame for frame in frames if not frame.empty]
    if not nonempty:
        return {
            "trades": 0,
            "total_pnl_bps": 0.0,
            "mean_pnl_bps": float("nan"),
            "mean_pnl_ci_95_lower": float("nan"),
            "mean_pnl_ci_95_upper": float("nan"),
            "hit_rate": float("nan"),
            "gross_turnover_quote": 0.0,
            "max_drawdown_bps": 0.0,
        }
    joined = pd.concat(nonempty, ignore_index=True)
    mean, lower, upper = stationary_bootstrap_ci(
        joined["pnl_bps"].to_numpy(),
        expected_block_length=12,
        repetitions=250,
        seed=seed,
    )
    cumulative = joined["pnl_bps"].cumsum()
    drawdown = cumulative - cumulative.cummax().clip(lower=0.0)
    return {
        "trades": int(len(joined)),
        "total_pnl_bps": float(joined["pnl_bps"].sum()),
        "mean_pnl_bps": mean,
        "mean_pnl_ci_95_lower": lower,
        "mean_pnl_ci_95_upper": upper,
        "hit_rate": float((joined["pnl_bps"] > 0).mean()),
        "gross_turnover_quote": float(joined["turnover_quote"].sum()),
        "max_drawdown_bps": float(drawdown.min()),
    }


def run_simulations(
    cfg: ProjectConfig,
    processed_dir: str | Path,
    results_dir: str | Path,
) -> None:
    processed = Path(processed_dir)
    results = Path(results_dir)
    tables = results / "tables"
    logs = results / "strategy_logs"
    tables.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((results / "experiment_manifest.json").read_text(encoding="utf-8"))
    move_scale_bps = float(manifest["move_scale_bps"])

    taker_runs: dict[tuple[str, str, int, float], list[pd.DataFrame]] = defaultdict(list)
    representative_logs: list[pd.DataFrame] = []
    for symbol in (cfg.data.primary_symbol, cfg.data.transfer_symbol):
        prediction_path = results / "predictions" / f"predictions-{symbol}-test.parquet"
        prediction_frame = pd.read_parquet(prediction_path)
        models = _prediction_models(prediction_frame)
        for date, day in prediction_frame.groupby("date", sort=True):
            execution, _ = _load_execution_day(processed, symbol, str(date))
            for model in models:
                probability = _probabilities(day, model)
                for latency in cfg.strategies.latency_ms:
                    for fee in cfg.strategies.taker_fee_bps:
                        trades = run_taker_day(
                            day,
                            probability,
                            execution,
                            move_scale_bps=move_scale_bps,
                            horizon_seconds=cfg.strategies.position_horizon_seconds,
                            decision_interval_seconds=cfg.strategies.decision_interval_seconds,
                            latency_ms=latency,
                            fee_bps_per_side=fee,
                            signal_buffer_bps=cfg.strategies.signal_buffer_bps,
                            quantity=cfg.strategies.order_quantity,
                        )
                        key = (symbol, model, latency, fee)
                        taker_runs[key].append(trades)
                        if (
                            symbol == cfg.data.primary_symbol
                            and model in ("queue_logit", "xgboost", "tcn")
                            and latency == 100
                            and fee == 0.0
                            and not trades.empty
                        ):
                            logged = trades.copy()
                            logged["date"] = date
                            logged["model"] = model
                            representative_logs.append(logged)

    taker_rows = []
    for index, (key, frames) in enumerate(sorted(taker_runs.items())):
        symbol, model, latency, fee = key
        summary = _summarize_taker(frames, cfg.seed + index)
        summary.update(
            {
                "instrument": symbol,
                "model": model,
                "latency_ms": latency,
                "fee_bps_per_side": fee,
            }
        )
        taker_rows.append(summary)
    pd.DataFrame(taker_rows).to_csv(tables / "taker_sensitivity.csv", index=False)
    if representative_logs:
        pd.concat(representative_logs, ignore_index=True).to_parquet(
            logs / "taker_representative_trades.parquet", index=False
        )

    primary_predictions = pd.read_parquet(
        results
        / "predictions"
        / f"predictions-{cfg.data.primary_symbol}-test.parquet"
    )
    base_summaries: list[dict[str, object]] = []
    equity_logs: list[pd.DataFrame] = []
    fill_logs: list[pd.DataFrame] = []
    for policy in ("symmetric_baseline", "alpha_inventory"):
        offset = 0.0
        for date, day in primary_predictions.groupby("date", sort=True):
            execution, trades = _load_execution_day(
                processed, cfg.data.primary_symbol, str(date)
            )
            parameters = MarketMakerParameters(
                latency_ms=100,
                maker_fee_bps=0.0,
                queue_fraction=0.5,
                order_quantity=cfg.strategies.order_quantity,
                max_inventory=cfg.strategies.max_inventory,
                inventory_penalty_bps=(
                    0.0 if policy == "symmetric_baseline" else cfg.strategies.inventory_penalty_bps
                ),
                signal_buffer_bps=cfg.strategies.signal_buffer_bps,
                quote_interval_seconds=cfg.strategies.quote_interval_seconds,
                terminal_taker_fee_bps=cfg.strategies.terminal_taker_fee_bps,
                alpha_weight=0.0 if policy == "symmetric_baseline" else 1.0,
            )
            summary, equity, fills = run_market_maker_day(
                day,
                _probabilities(day, "xgboost"),
                execution,
                trades,
                move_scale_bps,
                parameters,
            )
            summary.update({"date": date, "policy": policy})
            base_summaries.append(summary)
            if not equity.empty:
                equity = equity.copy()
                equity["equity_cumulative"] = equity["equity"] + offset
                equity["date"] = date
                equity["policy"] = policy
                equity_logs.append(equity)
                offset += float(summary["final_pnl_quote"])
            if not fills.empty:
                fills = fills.copy()
                fills["date"] = date
                fills["policy"] = policy
                fill_logs.append(fills)
    base_frame = pd.DataFrame(base_summaries)
    base_frame.to_csv(tables / "market_maker_base.csv", index=False)
    if equity_logs:
        pd.concat(equity_logs, ignore_index=True).to_parquet(
            logs / "market_maker_equity.parquet", index=False
        )
    if fill_logs:
        pd.concat(fill_logs, ignore_index=True).to_parquet(
            logs / "market_maker_fills.parquet", index=False
        )

    sensitivity_date = cfg.data.test_dates[-1]
    sensitivity_day = primary_predictions[
        primary_predictions["date"] == sensitivity_date
    ]
    sensitivity_execution, sensitivity_trades = _load_execution_day(
        processed, cfg.data.primary_symbol, sensitivity_date
    )
    sensitivity_rows = []
    run_number = 0
    for policy in ("symmetric_baseline", "alpha_inventory"):
        for latency in cfg.strategies.latency_ms:
            for maker_fee in cfg.strategies.maker_fee_bps:
                for queue_fraction in cfg.strategies.queue_fraction:
                    run_number += 1
                    parameters = MarketMakerParameters(
                        latency_ms=latency,
                        maker_fee_bps=maker_fee,
                        queue_fraction=queue_fraction,
                        order_quantity=cfg.strategies.order_quantity,
                        max_inventory=cfg.strategies.max_inventory,
                        inventory_penalty_bps=(
                            0.0
                            if policy == "symmetric_baseline"
                            else cfg.strategies.inventory_penalty_bps
                        ),
                        signal_buffer_bps=cfg.strategies.signal_buffer_bps,
                        quote_interval_seconds=cfg.strategies.quote_interval_seconds,
                        terminal_taker_fee_bps=cfg.strategies.terminal_taker_fee_bps,
                        alpha_weight=0.0 if policy == "symmetric_baseline" else 1.0,
                    )
                    summary, _, _ = run_market_maker_day(
                        sensitivity_day,
                        _probabilities(sensitivity_day, "xgboost"),
                        sensitivity_execution,
                        sensitivity_trades,
                        move_scale_bps,
                        parameters,
                    )
                    summary.update(
                        {
                            "date": sensitivity_date,
                            "policy": policy,
                            "latency_ms": latency,
                            "maker_fee_bps": maker_fee,
                            "queue_fraction": queue_fraction,
                            "run_number": run_number,
                        }
                    )
                    sensitivity_rows.append(summary)
    pd.DataFrame(sensitivity_rows).to_csv(
        tables / "market_maker_sensitivity.csv", index=False
    )
