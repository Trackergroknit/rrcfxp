"""Publication-quality figures and compact, recruiter-facing result tables."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import ProjectConfig

NAVY = "#101828"
INK = "#344054"
GRID = "#E4E7EC"
TEAL = "#00A6A6"
CYAN = "#2E90FA"
VIOLET = "#7F56D9"
MAGENTA = "#E04F9F"
ORANGE = "#F79009"
RED = "#F04438"
GREEN = "#12B76A"
MODEL_COLORS = {
    "class_prior": "#98A2B3",
    "queue_logit": TEAL,
    "regularized_logit": CYAN,
    "xgboost": VIOLET,
    "tcn": MAGENTA,
}
MODEL_LABELS = {
    "class_prior": "Class prior",
    "queue_logit": "Queue logistic",
    "regularized_logit": "Full logistic",
    "xgboost": "XGBoost",
    "tcn": "Causal TCN",
}


def _style() -> None:
    sns.set_theme(style="whitegrid", context="talk")
    mpl.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": GRID,
            "axes.labelcolor": INK,
            "axes.titlecolor": NAVY,
            "axes.titleweight": "bold",
            "text.color": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "font.family": "DejaVu Sans",
            "savefig.facecolor": "white",
            "savefig.bbox": "tight",
            "legend.frameon": False,
        }
    )


def _save(fig: plt.Figure, destination: Path) -> None:
    fig.savefig(destination, dpi=220, pad_inches=0.15)
    plt.close(fig)


def _title(ax: plt.Axes, title: str, subtitle: str) -> None:
    ax.set_title(title, loc="left", pad=24, fontsize=20)
    ax.text(
        0,
        1.015,
        subtitle,
        transform=ax.transAxes,
        color="#667085",
        fontsize=10.5,
        va="bottom",
    )


def _architecture(destination: Path, cfg: ProjectConfig) -> None:
    fig, ax = plt.subplots(figsize=(14, 6.6))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 7)
    ax.axis("off")
    ax.text(0.3, 6.55, "FROM ORDER FLOW TO EXECUTION", fontsize=23, weight="bold", color=NAVY)
    ax.text(
        0.3,
        6.14,
        "A leakage-safe research system: raw events → calibrated beliefs → executable decisions",
        fontsize=12,
        color="#667085",
    )
    stages = [
        ("01", "OFFICIAL EVENTS", "BBO updates\naggressive trades\n±1/2/5% depth", CYAN),
        ("02", "CAUSAL CLOCK", "1 s decisions\n100 ms execution\nend-of-bucket timing", TEAL),
        ("03", "MICROSTRUCTURE", "OFI + imbalance\nmicroprice + depth\nvolatility + intensity", ORANGE),
        ("04", "PROBABILITIES", "prior + logistics\nXGB + causal TCN\nheld-out calibration", VIOLET),
        ("05", "EXECUTION LAB", "cost-aware taker\nqueue-aware maker\nlatency / fee stress", MAGENTA),
    ]
    for index, (number, heading, body, color) in enumerate(stages):
        x = 0.35 + index * 2.73
        rect = mpl.patches.FancyBboxPatch(
            (x, 2.05),
            2.25,
            3.35,
            boxstyle="round,pad=0.03,rounding_size=0.12",
            facecolor="#F8FAFC",
            edgecolor=color,
            linewidth=2.2,
        )
        ax.add_patch(rect)
        ax.add_patch(
            mpl.patches.FancyBboxPatch(
                (x + 0.18, 4.72),
                0.55,
                0.43,
                boxstyle="round,pad=0.02,rounding_size=0.1",
                facecolor=color,
                edgecolor=color,
            )
        )
        ax.text(x + 0.455, 4.935, number, ha="center", va="center", color="white", weight="bold", fontsize=10)
        ax.text(x + 0.18, 4.35, heading, fontsize=11.5, weight="bold", color=NAVY)
        ax.text(x + 0.18, 3.72, body, fontsize=10.5, color=INK, va="top", linespacing=1.55)
        if index < len(stages) - 1:
            ax.annotate(
                "",
                xy=(x + 2.64, 3.72),
                xytext=(x + 2.34, 3.72),
                arrowprops={"arrowstyle": "-|>", "lw": 1.8, "color": "#98A2B3"},
            )
    ax.text(
        0.35,
        1.25,
        f"DESIGN  ·  {cfg.data.primary_symbol} chronology: 5 train days / 2 validation days / 3 untouched test days",
        fontsize=11,
        color=TEAL,
        weight="bold",
    )
    ax.text(
        0.35,
        0.75,
        f"TRANSFER  ·  Frozen primary-asset models evaluated on {cfg.data.transfer_symbol} without refitting",
        fontsize=11,
        color=VIOLET,
        weight="bold",
    )
    _save(fig, destination)


def _class_distribution(summary: pd.DataFrame, destination: Path) -> None:
    primary = summary[summary["symbol"] == summary.iloc[0]["symbol"]].copy()
    plot = primary.set_index("date")[["down_share", "flat_share", "up_share"]] * 100
    fig, ax = plt.subplots(figsize=(13, 6.3))
    plot.plot(
        kind="bar",
        stacked=True,
        ax=ax,
        color=[RED, "#98A2B3", GREEN],
        width=0.72,
    )
    _title(ax, "Directional labels stay balanced through time", "Five-second mid-price move; flat band equals half the contemporaneous spread")
    ax.set_ylabel("Share of observations (%)")
    ax.set_xlabel("")
    ax.set_ylim(0, 100)
    ax.legend(["Down", "Flat", "Up"], ncol=3, loc="upper right", fontsize=9)
    ax.tick_params(axis="x", rotation=30)
    sns.despine(ax=ax)
    _save(fig, destination)


def _forecast_scorecard(metrics: pd.DataFrame, destination: Path) -> None:
    test = metrics[(metrics["split"] == "test")].copy()
    order = [name for name in MODEL_COLORS if name in set(test.model)]
    test["model"] = pd.Categorical(test["model"], order, ordered=True)
    test = test.sort_values("model")
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.5))
    specs = [("macro_f1", "Macro F1 ↑"), ("rank_ic", "Rank IC ↑")]
    colors = [MODEL_COLORS[str(name)] for name in test.model]
    prior_loss = float(test.loc[test.model == "class_prior", "log_loss"].iloc[0])
    gains = prior_loss - test.log_loss.to_numpy()
    bars = axes[0].barh(
        [MODEL_LABELS[str(name)] for name in test.model], gains, color=colors, height=0.64
    )
    axes[0].axvline(0, color=NAVY, linewidth=1.1)
    axes[0].set_title("Log-loss gain vs prior ↑", fontsize=14, loc="left", pad=12)
    axes[0].grid(axis="y", visible=False)
    axes[0].set_xlim(-0.075, 0.04)
    for bar, value in zip(bars, gains, strict=True):
        if value < 0:
            axes[0].text(
                value - 0.002,
                bar.get_y() + bar.get_height() / 2,
                f"{value:+.4f}",
                ha="right",
                va="center",
                fontsize=8.5,
                color=INK,
            )
        else:
            axes[0].text(
                value + 0.002,
                bar.get_y() + bar.get_height() / 2,
                f"{value:+.4f}",
                ha="left",
                va="center",
                fontsize=8.5,
                color=INK,
            )
    sns.despine(ax=axes[0], left=True)
    for ax, (column, label) in zip(axes[1:], specs, strict=True):
        available = test[column].notna()
        bars = ax.barh(
            [MODEL_LABELS[str(name)] for name in test.loc[available, "model"]],
            test.loc[available, column],
            color=[color for color, keep in zip(colors, available, strict=True) if keep],
            height=0.64,
        )
        ax.set_title(label, fontsize=14, loc="left", pad=12)
        ax.grid(axis="y", visible=False)
        ax.bar_label(bars, fmt="%.4f", padding=4, fontsize=9, color=INK)
        sns.despine(ax=ax, left=True)
    fig.suptitle("Out-of-sample forecasting: complexity must earn its place", x=0.04, ha="left", fontsize=21, weight="bold", color=NAVY)
    fig.text(0.04, 0.91, "Untouched BNBUSDT test period; all probabilities calibrated only on validation", fontsize=10.5, color="#667085")
    fig.tight_layout(rect=(0, 0, 1, 0.88), w_pad=3.0)
    _save(fig, destination)


def _transfer(metrics: pd.DataFrame, destination: Path) -> None:
    selected = metrics[metrics["split"].isin(["test", "cross_asset_test"])].copy()
    selected["market"] = selected["split"].map({"test": "Primary test", "cross_asset_test": "Frozen transfer"})
    order = [name for name in MODEL_COLORS if name in set(selected.model)]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.4))
    for ax, metric, title in zip(axes, ["log_loss", "rank_ic"], ["Log loss ↓", "Rank IC ↑"], strict=True):
        pivot = selected.pivot(index="model", columns="market", values=metric).reindex(order)
        pivot.index = [MODEL_LABELS[name] for name in pivot.index]
        pivot.plot(kind="bar", ax=ax, color=[CYAN, MAGENTA], width=0.72, legend=False)
        ax.set_title(title, loc="left", fontsize=14)
        ax.set_xlabel("")
        ax.tick_params(axis="x", rotation=24)
        sns.despine(ax=ax)
    fig.suptitle("Cross-asset transfer is a first-class test, not an anecdote", x=0.04, ha="left", fontsize=20, weight="bold", color=NAVY)
    fig.text(0.04, 0.91, "Models trained on BNBUSDT; transfer results use SOLUSDT with no refitting", fontsize=10.5, color="#667085")
    handles = [
        mpl.patches.Patch(color=CYAN, label="Frozen transfer"),
        mpl.patches.Patch(color=MAGENTA, label="Primary test"),
    ]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.84), ncol=2, fontsize=9)
    fig.tight_layout(rect=(0, 0.03, 1, 0.79), w_pad=2.5)
    _save(fig, destination)


def _feature_importance(importance: pd.DataFrame, destination: Path) -> None:
    top = importance.head(15).sort_values("importance")
    colors = sns.color_palette("viridis", n_colors=len(top))
    fig, ax = plt.subplots(figsize=(11.5, 7.2))
    bars = ax.barh(top.feature.str.replace("_", " "), top.importance, color=colors)
    _title(ax, "What the nonlinear model uses", "Gain-based XGBoost importance; descriptive, not a causal attribution")
    ax.set_xlabel("Relative importance")
    ax.set_ylabel("")
    ax.bar_label(bars, fmt="%.3f", padding=4, fontsize=8.5)
    sns.despine(ax=ax)
    _save(fig, destination)


def _ablations(ablation: pd.DataFrame, destination: Path) -> None:
    frame = ablation.sort_values("delta_log_loss_vs_full")
    colors = [RED if value > 0 else GREEN for value in frame.delta_log_loss_vs_full]
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    bars = ax.barh(frame.removed_family.str.replace("_", " ").str.title(), frame.delta_log_loss_vs_full, color=colors)
    ax.axvline(0, color=NAVY, linewidth=1.2)
    _title(ax, "Feature-family ablations expose incremental value", "Positive Δ log loss means performance deteriorated when the family was removed")
    ax.set_xlabel("Δ test log loss versus full XGBoost")
    ax.set_ylabel("")
    ax.bar_label(bars, fmt="%+.4f", padding=5, fontsize=9)
    sns.despine(ax=ax)
    _save(fig, destination)


def _signal_decay(decay: pd.DataFrame, destination: Path) -> None:
    mean = decay.groupby(["model", "horizon_seconds"], as_index=False).rank_ic.mean()
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    for model, frame in mean.groupby("model"):
        if frame.rank_ic.notna().sum() == 0:
            continue
        ax.plot(
            frame.horizon_seconds,
            frame.rank_ic,
            marker="o",
            linewidth=2.6,
            markersize=6,
            color=MODEL_COLORS.get(model, INK),
            label=MODEL_LABELS.get(model, model),
        )
    ax.axhline(0, color="#98A2B3", linewidth=1)
    ax.set_xscale("log")
    ax.set_xticks(sorted(mean.horizon_seconds.unique()))
    ax.get_xaxis().set_major_formatter(mpl.ticker.ScalarFormatter())
    _title(ax, "Alpha has a measurable shelf life", "Mean daily rank correlation between directional score and future mid-price return")
    ax.set_xlabel("Forecast horizon (seconds, log scale)")
    ax.set_ylabel("Spearman rank IC")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=9)
    sns.despine(ax=ax)
    _save(fig, destination)


def _reliability(predictions: pd.DataFrame, destination: Path) -> None:
    fig, ax = plt.subplots(figsize=(9.5, 7.2))
    edges = np.linspace(0, 1, 11)
    for model in [name for name in MODEL_COLORS if f"p_down__{name}" in predictions]:
        probability = predictions[[f"p_down__{model}", f"p_flat__{model}", f"p_up__{model}"]].to_numpy()
        confidence = probability.max(axis=1)
        correct = probability.argmax(axis=1) == predictions.target_class.to_numpy()
        centers, accuracy = [], []
        for lower, upper in zip(edges[:-1], edges[1:], strict=True):
            chosen = (confidence > lower) & (confidence <= upper)
            if chosen.sum() >= 50:
                centers.append(confidence[chosen].mean())
                accuracy.append(correct[chosen].mean())
        ax.plot(centers, accuracy, marker="o", linewidth=2.2, color=MODEL_COLORS[model], label=MODEL_LABELS[model])
    ax.plot([0, 1], [0, 1], linestyle="--", color="#98A2B3", linewidth=1.4, label="Ideal")
    ax.set_xlim(0.3, 0.75)
    ax.set_ylim(0.3, 0.75)
    ax.set_aspect("equal", adjustable="box")
    _title(ax, "Held-out calibration makes confidence auditable", "Reliability by maximum predicted class probability on the primary test period")
    ax.set_xlabel("Mean predicted confidence")
    ax.set_ylabel("Observed accuracy")
    ax.legend(loc="lower right", fontsize=9)
    sns.despine(ax=ax)
    _save(fig, destination)


def _taker_heatmap(taker: pd.DataFrame, destination: Path) -> None:
    selected = taker[(taker.instrument == taker.instrument.iloc[0]) & (taker.model == "xgboost")]
    pivot = selected.pivot(index="fee_bps_per_side", columns="latency_ms", values="mean_pnl_bps")
    fig, ax = plt.subplots(figsize=(10.5, 6.0))
    limit = float(np.nanmax(np.abs(pivot.to_numpy())))
    annotations = pivot.map(lambda value: "ABSTAIN" if pd.isna(value) else f"{value:.3f}")
    sns.heatmap(
        pivot.fillna(0.0),
        cmap=sns.diverging_palette(18, 145, s=90, l=48, as_cmap=True),
        center=0,
        vmin=-limit,
        vmax=limit,
        annot=annotations,
        fmt="",
        linewidths=1,
        linecolor="white",
        cbar_kws={"label": "Mean net P&L per trade (bps)"},
        ax=ax,
    )
    _title(ax, "A forecast is not a trade until it survives costs", "XGBoost taker policy; executable bid/ask at entry and exit; 95% CIs reported in tables")
    ax.set_xlabel("Round-trip decision latency (ms)")
    ax.set_ylabel("Taker fee per side (bps)")
    _save(fig, destination)


def _taker_latency_frontier(taker: pd.DataFrame, destination: Path) -> None:
    selected = taker[
        (taker.instrument == taker.instrument.iloc[0])
        & (taker.model == "xgboost")
        & (taker.fee_bps_per_side == 0.0)
    ].sort_values("latency_ms")
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    x = selected.latency_ms.to_numpy(float)
    mean = selected.mean_pnl_bps.to_numpy(float)
    lower = selected.mean_pnl_ci_95_lower.to_numpy(float)
    upper = selected.mean_pnl_ci_95_upper.to_numpy(float)
    ax.fill_between(x, lower, upper, color=VIOLET, alpha=0.18, label="95% block-bootstrap CI")
    ax.plot(x, mean, marker="o", linewidth=2.8, markersize=7, color=VIOLET, label="Mean P&L")
    ax.axhline(0, color=NAVY, linewidth=1.2)
    _title(ax, "Latency consumes a statistically thin execution edge", "XGBoost taker policy at zero explicit fee; shaded interval preserves serial dependence")
    ax.set_xlabel("Round-trip decision latency (ms)")
    ax.set_ylabel("Mean net P&L per trade (bps)")
    ax.set_xticks(x)
    ax.legend(loc="upper right", fontsize=9)
    sns.despine(ax=ax)
    _save(fig, destination)


def _maker_equity(equity: pd.DataFrame, destination: Path) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(13.5, 7.5), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    colors = {"symmetric_baseline": "#98A2B3", "alpha_inventory": VIOLET}
    labels = {"symmetric_baseline": "Symmetric baseline", "alpha_inventory": "Alpha + inventory"}
    for policy, frame in equity.groupby("policy"):
        frame = frame.reset_index(drop=True)
        x = np.arange(len(frame)) / max(len(frame) - 1, 1) * 3.0
        axes[0].plot(x, frame.equity_cumulative, color=colors[policy], linewidth=2.2, label=labels[policy])
        axes[1].plot(x, frame.inventory, color=colors[policy], linewidth=1.3, alpha=0.9)
    _title(axes[0], "Passive execution is evaluated as a stateful control problem", "Three untouched test days; terminal inventory liquidated at the executable touch")
    axes[0].set_ylabel("Cumulative P&L (quote currency)")
    axes[0].legend(loc="upper left")
    axes[1].axhline(0, color="#98A2B3", linewidth=1)
    axes[1].set_ylabel("Inventory")
    axes[1].set_xlabel("Out-of-sample test time (days)")
    axes[1].set_xticks([0, 1, 2, 3])
    sns.despine(ax=axes[0])
    sns.despine(ax=axes[1])
    fig.tight_layout(h_pad=1.1)
    _save(fig, destination)


def _maker_sensitivity(sensitivity: pd.DataFrame, destination: Path) -> None:
    selected = sensitivity[
        (sensitivity.policy == "alpha_inventory")
        & (sensitivity.maker_fee_bps == 0.0)
    ]
    pivot = selected.pivot(index="queue_fraction", columns="latency_ms", values="pnl_bps_of_gross_notional")
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    limit = float(np.nanmax(np.abs(pivot.to_numpy())))
    sns.heatmap(
        pivot,
        cmap=sns.diverging_palette(18, 145, s=90, l=48, as_cmap=True),
        center=0,
        vmin=-limit,
        vmax=limit,
        annot=True,
        fmt=".3f",
        linewidths=1,
        linecolor="white",
        cbar_kws={"label": "P&L / gross notional (bps)"},
        ax=ax,
    )
    _title(ax, "Queue assumptions are surfaced, not hidden", "Alpha + inventory maker on the final test day; zero maker fee")
    ax.set_xlabel("Quote-placement latency (ms)")
    ax.set_ylabel("Fraction of displayed queue ahead")
    _save(fig, destination)


def _inventory_comparison(base: pd.DataFrame, destination: Path) -> None:
    aggregate = base.groupby("policy", as_index=False).agg(
        pnl=("final_pnl_quote", "sum"),
        rms_inventory=("rms_inventory", "mean"),
        adverse=("mean_adverse_selection_5s_bps", "mean"),
        fills=("fills", "sum"),
    )
    labels = {"symmetric_baseline": "Symmetric", "alpha_inventory": "Alpha + inventory"}
    colors = ["#98A2B3" if value == "symmetric_baseline" else VIOLET for value in aggregate.policy]
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.4))
    for ax, column, title in zip(
        axes,
        ["pnl", "rms_inventory", "adverse"],
        ["Total P&L", "Mean RMS inventory ↓", "Mean 5s post-fill move ↑"],
        strict=True,
    ):
        bars = ax.bar([labels[value] for value in aggregate.policy], aggregate[column], color=colors, width=0.62)
        ax.set_title(title, loc="left", fontsize=13)
        ax.tick_params(axis="x", rotation=18)
        ax.bar_label(bars, fmt="%.3f", padding=4, fontsize=9)
        sns.despine(ax=ax)
    fig.suptitle("Inventory control reduces risk—but cannot cure selection", x=0.04, ha="left", fontsize=20, weight="bold", color=NAVY)
    fig.text(0.04, 0.91, "Aggregate of three primary-asset test days under the documented base scenario", fontsize=10.5, color="#667085")
    fig.tight_layout(rect=(0, 0, 1, 0.88), w_pad=2)
    _save(fig, destination)


def _confusion(predictions: pd.DataFrame, destination: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.3))
    labels = ["Down", "Flat", "Up"]
    for ax, model in zip(axes, ["xgboost", "tcn"], strict=True):
        columns = [f"p_down__{model}", f"p_flat__{model}", f"p_up__{model}"]
        truth = predictions.target_class.to_numpy(int)
        guess = predictions[columns].to_numpy().argmax(axis=1)
        matrix = pd.crosstab(pd.Series(truth, name="Actual"), pd.Series(guess, name="Predicted"), normalize="index").reindex(index=[0, 1, 2], columns=[0, 1, 2], fill_value=0)
        sns.heatmap(matrix, annot=True, fmt=".1%", cmap="mako", vmin=0, vmax=1, xticklabels=labels, yticklabels=labels, cbar=False, linewidths=1, linecolor="white", ax=ax)
        ax.set_title(MODEL_LABELS[model], loc="left", fontsize=14)
    fig.suptitle("Class behavior is visible—not collapsed into one accuracy number", x=0.04, ha="left", fontsize=20, weight="bold", color=NAVY)
    fig.text(0.04, 0.91, "Row-normalized confusion matrices on the primary untouched test period", fontsize=10.5, color="#667085")
    fig.tight_layout(rect=(0, 0, 1, 0.88), w_pad=3)
    _save(fig, destination)


def _copy_public_tables(source: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.glob("*.csv")):
        shutil.copy2(path, destination / path.name)


def _headline_summary(
    cfg: ProjectConfig,
    metrics: pd.DataFrame,
    taker: pd.DataFrame,
    maker: pd.DataFrame,
) -> dict[str, object]:
    primary = metrics[(metrics.split == "test") & (metrics.instrument == cfg.data.primary_symbol)]
    best_loss = primary.sort_values("log_loss").iloc[0]
    best_ic = primary.sort_values("rank_ic", ascending=False).iloc[0]
    xgb_base = taker[
        (taker.instrument == cfg.data.primary_symbol)
        & (taker.model == "xgboost")
        & (taker.latency_ms == 100)
        & (taker.fee_bps_per_side == 0.0)
    ].iloc[0]
    maker_aggregate = maker.groupby("policy").agg(
        final_pnl_quote=("final_pnl_quote", "sum"),
        rms_inventory=("rms_inventory", "mean"),
        fills=("fills", "sum"),
    )
    return {
        "primary_test_observations": int(best_loss.observations),
        "best_test_log_loss_model": str(best_loss.model),
        "best_test_log_loss": float(best_loss.log_loss),
        "best_test_rank_ic_model": str(best_ic.model),
        "best_test_rank_ic": float(best_ic.rank_ic),
        "xgboost_taker_100ms_zero_fee_mean_pnl_bps": float(xgb_base.mean_pnl_bps),
        "xgboost_taker_100ms_zero_fee_trades": int(xgb_base.trades),
        "market_maker_base": maker_aggregate.reset_index().to_dict(orient="records"),
        "interpretation_guardrail": "Historical simulation under explicit top-of-book, latency, fee, and queue assumptions; not live performance.",
    }


def generate_all_figures(
    cfg: ProjectConfig,
    processed_dir: str | Path,
    results_dir: str | Path,
    figures_dir: str | Path,
) -> dict[str, str]:
    """Render the complete static figure suite and publish compact CSV tables."""
    _style()
    processed = Path(processed_dir)
    results = Path(results_dir)
    tables = results / "tables"
    output = Path(figures_dir)
    output.mkdir(parents=True, exist_ok=True)

    summary = pd.read_csv(processed / "feature_summary.csv")
    metrics = pd.read_csv(tables / "forecast_metrics.csv")
    importance = pd.read_csv(tables / "xgboost_feature_importance.csv")
    ablation = pd.read_csv(tables / "feature_ablations.csv")
    decay = pd.read_csv(tables / "signal_decay.csv")
    taker = pd.read_csv(tables / "taker_sensitivity.csv")
    maker = pd.read_csv(tables / "market_maker_base.csv")
    maker_sensitivity = pd.read_csv(tables / "market_maker_sensitivity.csv")
    primary_predictions = pd.read_parquet(
        results / "predictions" / f"predictions-{cfg.data.primary_symbol}-test.parquet"
    )
    equity = pd.read_parquet(results / "strategy_logs" / "market_maker_equity.parquet")

    builders = {
        "research_architecture.png": lambda path: _architecture(path, cfg),
        "label_distribution.png": lambda path: _class_distribution(summary, path),
        "forecast_scorecard.png": lambda path: _forecast_scorecard(metrics, path),
        "cross_asset_transfer.png": lambda path: _transfer(metrics, path),
        "feature_importance.png": lambda path: _feature_importance(importance, path),
        "feature_ablations.png": lambda path: _ablations(ablation, path),
        "signal_decay.png": lambda path: _signal_decay(decay, path),
        "reliability_diagram.png": lambda path: _reliability(primary_predictions, path),
        "confusion_matrices.png": lambda path: _confusion(primary_predictions, path),
        "taker_cost_latency_heatmap.png": lambda path: _taker_heatmap(taker, path),
        "taker_latency_frontier.png": lambda path: _taker_latency_frontier(taker, path),
        "market_maker_equity_inventory.png": lambda path: _maker_equity(equity, path),
        "market_maker_sensitivity.png": lambda path: _maker_sensitivity(maker_sensitivity, path),
        "inventory_policy_comparison.png": lambda path: _inventory_comparison(maker, path),
    }
    manifest: dict[str, str] = {}
    for name, builder in builders.items():
        destination = output / name
        builder(destination)
        manifest[name] = destination.name

    public_tables = output.parent / "tables"
    _copy_public_tables(tables, public_tables)
    shutil.copy2(processed / "data_quality.csv", public_tables / "data_quality.csv")
    shutil.copy2(processed / "feature_summary.csv", public_tables / "feature_summary.csv")
    experiment_manifest = results / "experiment_manifest.json"
    if experiment_manifest.exists():
        shutil.copy2(experiment_manifest, output.parent / "experiment_manifest.json")
    headline = _headline_summary(cfg, metrics, taker, maker)
    (output.parent / "headline_results.json").write_text(
        json.dumps(headline, indent=2), encoding="utf-8"
    )
    (output / "figure_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest
