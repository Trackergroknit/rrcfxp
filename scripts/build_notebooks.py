# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Build and execute the three lightweight, GitHub-renderable companion notebooks.

The notebooks consume only the committed result tables and figures.  A tiny
AST-based executor records deterministic outputs without requiring a Jupyter
kernel, which keeps the portfolio reproduction environment smaller.
"""

from __future__ import annotations

import ast
import contextlib
import io
from pathlib import Path
from typing import Any

import nbformat
import pandas as pd
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook, new_output


def _execute(source: str, namespace: dict[str, Any], count: int):
    tree = ast.parse(source, mode="exec")
    result: Any = None
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        if tree.body and isinstance(tree.body[-1], ast.Expr):
            prefix = ast.Module(body=tree.body[:-1], type_ignores=[])
            if prefix.body:
                exec(compile(prefix, "<notebook>", "exec"), namespace)
            expression = ast.Expression(tree.body[-1].value)
            result = eval(compile(expression, "<notebook>", "eval"), namespace)
        else:
            exec(compile(tree, "<notebook>", "exec"), namespace)

    outputs = []
    printed = stream.getvalue()
    if printed:
        outputs.append(new_output("stream", name="stdout", text=printed))
    if isinstance(result, pd.DataFrame):
        outputs.append(
            new_output(
                "execute_result",
                data={
                    "text/plain": result.to_string(),
                    "text/html": result.to_html(border=0, classes="dataframe"),
                },
                execution_count=count,
            )
        )
    elif isinstance(result, pd.Series):
        outputs.append(
            new_output(
                "execute_result",
                data={"text/plain": result.to_string()},
                execution_count=count,
            )
        )
    elif result is not None:
        outputs.append(
            new_output(
                "execute_result",
                data={"text/plain": repr(result)},
                execution_count=count,
            )
        )
    return new_code_cell(source, execution_count=count, outputs=outputs)


def _write(name: str, cell_specs: list[tuple[str, str]], root: Path) -> None:
    namespace: dict[str, Any] = {"__name__": "__notebook__"}
    cells = []
    count = 0
    for kind, source in cell_specs:
        if kind == "markdown":
            cells.append(new_markdown_cell(source))
        else:
            count += 1
            cells.append(_execute(source, namespace, count))
    notebook = new_notebook(
        cells=cells,
        metadata={
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.12"},
            "project": {
                "title": "From Order Flow to Execution",
                "author": "Sajeev Jayaparagasam",
            },
        },
    )
    nbformat.validate(notebook)
    destination = root / "notebooks" / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(notebook, destination)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    common = '''from pathlib import Path
import json
import pandas as pd

ROOT = Path.cwd()
TABLES = ROOT / "reports" / "tables"'''

    data_cells = [
        (
            "markdown",
            """# 01 · Data integrity and the causal clock

**Sajeev Jayaparagasam** · *From Order Flow to Execution*

This notebook audits provenance, grid coverage, chronology, and label balance before any model is considered.

![Research architecture](../reports/figures/research_architecture.png)""",
        ),
        ("code", common),
        (
            "markdown",
            """## Source-volume audit

Every daily ZIP is verified against the publisher's adjacent SHA-256 checksum. The table below is computed from the committed audit output.""",
        ),
        (
            "code",
            """quality = pd.read_csv(TABLES / "data_quality.csv")
pd.DataFrame({
    "days": [len(quality)],
    "BBO updates": [int(quality.quote_rows_read.sum())],
    "aggregate trades": [int(quality.trade_rows_read.sum())],
    "crossed/locked": [int(quality.crossed_or_locked_quotes.sum())],
    "non-positive sizes": [int(quality.nonpositive_quote_sizes.sum())],
    "timestamp reversals": [int(quality.nonmonotone_event_times.sum())],
    "minimum quote coverage": [quality.feature_grid_quote_coverage.min()],
})""",
        ),
        (
            "markdown",
            """## Fail-closed invariants

These assertions are intentionally boring. A quantitative result is only as credible as the conditions that must be true before it can run.""",
        ),
        (
            "code",
            """assert (quality.quote_rows_read == quality.quote_rows_valid).all()
assert (quality.trade_rows_read == quality.trade_rows_valid).all()
assert quality.crossed_or_locked_quotes.sum() == 0
assert quality.nonpositive_quote_sizes.sum() == 0
assert quality.nonpositive_trades.sum() == 0
assert quality.negative_feed_latency.sum() == 0
assert quality.nonmonotone_event_times.sum() == 0
assert quality.feature_grid_quote_coverage.min() > 0.98
{"status": "PASS", "invariants_checked": 8}""",
        ),
        (
            "markdown",
            r"""## Time semantics

An event at millisecond $u$ is assigned to the **next** grid endpoint:

$$\tau(u)=\left(\left\lfloor u/1000\right\rfloor+1\right)1000.$$

Rolling statistics and forward labels are built one symbol-day at a time. This prevents an event from appearing before arrival and prevents midnight leakage.""",
        ),
        (
            "code",
            """features = pd.read_csv(TABLES / "feature_summary.csv")
features.assign(
    down_pct=(100 * features.down_share).round(1),
    flat_pct=(100 * features.flat_share).round(1),
    up_pct=(100 * features.up_share).round(1),
)[["symbol", "date", "rows", "down_pct", "flat_pct", "up_pct", "mean_spread_bps"]]""",
        ),
        (
            "markdown",
            """![Label distribution](../reports/figures/label_distribution.png)

### Audit conclusion

The study enters modeling with 1,119,226 usable labeled seconds. The primary and transfer markets have visibly different flat-label rates, which makes frozen transfer a meaningful distribution-shift test rather than a duplicate split.""",
        ),
    ]

    model_cells = [
        (
            "markdown",
            """# 02 · Probabilistic signal research

**Sajeev Jayaparagasam** · *From Order Flow to Execution*

This notebook compares nested baselines, a nonlinear tree model, and a causal temporal neural network under one locked chronology.""",
        ),
        ("code", common),
        (
            "markdown",
            """## Untouched primary test

Lower log loss/Brier/ECE are better; higher macro F1 and rank IC are better. Calibration, early stopping, and normalization used only the preceding validation dates.""",
        ),
        (
            "code",
            """metrics = pd.read_csv(TABLES / "forecast_metrics.csv")
primary = metrics.query("split == 'test' and instrument == 'BNBUSDT'").copy()
primary[["model", "observations", "log_loss", "brier", "ece", "macro_f1", "rank_ic"]].round(4).sort_values("log_loss")""",
        ),
        ("markdown", "![Forecast scorecard](../reports/figures/forecast_scorecard.png)"),
        (
            "markdown",
            """## Paired dependent-data inference

Each row is a paired difference in per-observation log loss. Negative means model A is better. Random-length stationary-bootstrap blocks have expected length 300 seconds.""",
        ),
        (
            "code",
            """comparisons = pd.read_csv(TABLES / "paired_bootstrap_comparisons.csv")
comparisons.round(5)""",
        ),
        (
            "markdown",
            """## Retrained feature-family ablations

Gain importance is descriptive; ablation asks the stronger question: how much does locked test performance change after a feature family is removed and the model is retrained?""",
        ),
        (
            "code",
            """ablations = pd.read_csv(TABLES / "feature_ablations.csv")
ablations[["removed_family", "removed_features", "delta_log_loss_vs_full", "test_macro_f1", "test_rank_ic"]].round(4).sort_values("delta_log_loss_vs_full", ascending=False)""",
        ),
        ("markdown", "![Ablations](../reports/figures/feature_ablations.png)"),
        (
            "markdown",
            """## Frozen cross-asset transfer

SOLUSDT is never used to refit the primary model or its temperature. Log loss improves partly because the transfer class distribution is easier for probabilistic scoring, while rank IC shows that directional ordering degrades sharply.""",
        ),
        (
            "code",
            """transfer = metrics.query("split == 'cross_asset_test' and instrument == 'SOLUSDT'")
transfer[["model", "log_loss", "macro_f1", "ece", "rank_ic"]].round(4).sort_values("log_loss")""",
        ),
        (
            "markdown",
            """![Cross-asset transfer](../reports/figures/cross_asset_transfer.png)

### Research conclusion

XGBoost is the strongest calibrated forecaster under this protocol. The TCN's extra sequence capacity does not earn its complexity. Order-flow is the dominant incremental family, and transfer reveals material distribution sensitivity.""",
        ),
    ]

    execution_cells = [
        (
            "markdown",
            """# 03 · Execution, latency, queueing, and inventory

**Sajeev Jayaparagasam** · *From Order Flow to Execution*

This notebook refuses the usual shortcut from predictive accuracy to “strategy P&L.” The same signal is passed through two explicit execution mechanisms.""",
        ),
        ("code", common),
        (
            "markdown",
            """## Cost-aware taker

Entry and exit use executable bid/ask prices at or after configured latency. Decisions are five seconds apart, so holdings never overlap. The policy trades only when expected move exceeds spread + two fees + a 0.15 bp buffer.""",
        ),
        (
            "code",
            """taker = pd.read_csv(TABLES / "taker_sensitivity.csv")
frontier = taker.query("instrument == 'BNBUSDT' and model == 'xgboost' and fee_bps_per_side == 0")
frontier[["latency_ms", "trades", "mean_pnl_bps", "mean_pnl_ci_95_lower", "mean_pnl_ci_95_upper", "hit_rate"]].round(4).sort_values("latency_ms")""",
        ),
        (
            "markdown",
            """![Latency frontier](../reports/figures/taker_latency_frontier.png)

![Cost/latency heatmap](../reports/figures/taker_cost_latency_heatmap.png)""",
        ),
        (
            "markdown",
            """## Queue-aware passive policy

A passive order fills only when observed aggressive flow clears the assumed fraction of displayed queue plus the submitted order. The base case assumes 100 ms placement latency, zero maker fee, and 50% displayed queue ahead.""",
        ),
        (
            "code",
            """maker = pd.read_csv(TABLES / "market_maker_base.csv")
base = maker.groupby("policy", as_index=False).agg(
    total_pnl_quote=("final_pnl_quote", "sum"),
    fills=("fills", "sum"),
    mean_rms_inventory=("rms_inventory", "mean"),
    mean_adverse_5s_bps=("mean_adverse_selection_5s_bps", "mean"),
)
base.round(4)""",
        ),
        (
            "code",
            """alpha = base.set_index("policy").loc["alpha_inventory"]
symmetric = base.set_index("policy").loc["symmetric_baseline"]
pd.DataFrame({
    "loss reduction (%)": [100 * (1 - abs(alpha.total_pnl_quote) / abs(symmetric.total_pnl_quote))],
    "RMS inventory reduction (%)": [100 * (1 - alpha.mean_rms_inventory / symmetric.mean_rms_inventory)],
    "post-fill improvement (bps)": [alpha.mean_adverse_5s_bps - symmetric.mean_adverse_5s_bps],
}).round(3)""",
        ),
        ("markdown", "![Inventory policy comparison](../reports/figures/inventory_policy_comparison.png)"),
        (
            "markdown",
            """## Best scenarios are assumption-sensitive

The only positive passive cases combine a −1 bp maker rebate with zero displayed queue ahead—an explicitly optimistic corner, not the base conclusion.""",
        ),
        (
            "code",
            """stress = pd.read_csv(TABLES / "market_maker_sensitivity.csv")
stress.sort_values("pnl_bps_of_gross_notional", ascending=False)[
    ["policy", "latency_ms", "maker_fee_bps", "queue_fraction", "pnl_bps_of_gross_notional", "fills", "rms_inventory"]
].head(10).round(4)""",
        ),
        (
            "markdown",
            """![Queue sensitivity](../reports/figures/market_maker_sensitivity.png)

### Execution conclusion

The zero-fee aggressive edge is statistically thin and decays with latency; explicit fees trigger rational abstention. Inventory-aware quoting reduces exposure but cannot overcome roughly −1.17 bps of adverse post-fill movement. Execution quality—not another classifier—is the binding research problem.""",
        ),
    ]

    previous = Path.cwd()
    try:
        # Notebook code uses repository-relative paths, matching documented use.
        import os

        os.chdir(root)
        _write("01_data_integrity_and_causal_clock.ipynb", data_cells, root)
        _write("02_probabilistic_signal_research.ipynb", model_cells, root)
        _write("03_execution_and_inventory.ipynb", execution_cells, root)
    finally:
        os.chdir(previous)


if __name__ == "__main__":
    main()
