> 📈 **free trading signals — daily picks** — [subscribe here](https://194-242-56-10.sslip.io/m/gh)

<div align="center">

# From Order Flow to Execution

### Machine learning and inventory-aware trading in limit-order-book markets

**Sajeev Jayaparagasam**

[![Quality gates](https://github.com/sajeev1003/Order-Flow-To-Execution/actions/workflows/ci.yml/badge.svg)](https://github.com/sajeev1003/Order-Flow-To-Execution/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-00A6A6.svg)](LICENSE)

An advanced quantitative-research capstone that traces a single signal from checksum-verified exchange events through calibrated forecasts, executable taker trades, and queue-stressed passive market making.

</div>

![Research architecture](reports/figures/research_architecture.png)

> **Core result:** order-flow features improve an untouched five-second forecasting test, but the apparent edge is thin. It survives a 100 ms zero-fee taker simulation, disappears under realistic explicit taker fees, and does not rescue naive top-of-book market making from adverse selection. That separation between *prediction* and *execution* is the project.

## Results at a glance

| Question | Evidence | Finding |
|---|---:|---|
| Does nonlinear order-flow modeling beat an unconditional forecast? | 258,195 untouched BNBUSDT seconds | XGBoost log loss **1.0083** vs prior **1.0367**; paired difference **−0.0284**, 95% block-bootstrap CI **[−0.0348, −0.0234]** |
| Does a deep sequence model automatically win? | Causal 30-second TCN | **No.** TCN log loss **1.0177**; TCN minus XGBoost **+0.00935**, CI **[+0.00711, +0.01189]** |
| Which information matters incrementally? | Four held-out family ablations | Removing order-flow features worsens test log loss by **+0.0241**, six times the next-largest family effect |
| Does the frozen model transfer? | 258,195 SOLUSDT seconds, no refit | XGBoost retains positive rank IC (**0.036**) but loses much of the primary-asset ordering strength (**0.162**) |
| Is the signal immediately tradable? | Executable bid/ask, 5-second non-overlapping taker | At zero explicit fee: **+0.215 bps/trade** at 100 ms, CI **[+0.044, +0.351]**, 586 trades. At 1 bp/side the policy rationally **abstains** |
| Does inventory-aware market making fix adverse selection? | Observed aggressive-volume fill rule, 50% queue ahead | **No.** It cuts RMS inventory **24.6%** and simulated loss **8.7%**, but average post-fill movement remains about **−1.17 bps** |

All P&L figures are historical simulations under the documented top-of-book, latency, fee, and queue assumptions. They are not live results or financial advice.

## Why this is a research project—not a trading notebook

- **A causal clock.** Events enter features only at the end of their time bucket. Rolling windows, forward labels, and temporal sequences cannot cross a UTC day boundary.
- **A locked protocol.** BNBUSDT uses five training days, two validation days, and three untouched test days. SOLUSDT is a frozen-model transfer test; it is never used for fitting or calibration.
- **A model ladder.** Class prior → queue-only logistic → full regularized logistic → XGBoost → causal residual TCN. Complexity must beat nested baselines.
- **Calibrated beliefs.** Nontrivial classifiers are temperature-scaled only on validation data and scored with log loss, Brier score, ECE, F1, balanced accuracy, confusion matrices, and rank IC.
- **Dependence-aware inference.** Paired loss differences and taker P&L intervals use a stationary block bootstrap rather than IID standard errors.
- **Execution before economics.** Taker entry/exit uses the first executable BBO at or after latency. Passive fills require eligible aggressive volume to clear an explicit queue-ahead assumption plus the strategy order.
- **Failure is reported.** Cost sensitivity, cross-asset degradation, the losing TCN comparison, negative passive P&L, and data limitations are first-class results.

## Visual evidence

### Forecasting

![Forecast scorecard](reports/figures/forecast_scorecard.png)

![Feature ablations](reports/figures/feature_ablations.png)

![Signal decay](reports/figures/signal_decay.png)

### Execution

![Taker cost and latency heatmap](reports/figures/taker_cost_latency_heatmap.png)

![Taker latency frontier](reports/figures/taker_latency_frontier.png)

![Market maker equity and inventory](reports/figures/market_maker_equity_inventory.png)

![Inventory policy comparison](reports/figures/inventory_policy_comparison.png)

## Data and experimental protocol

The project downloads official Binance USD-M futures daily archives and verifies every adjacent SHA-256 checksum before parsing.

| Layer | BNBUSDT | SOLUSDT | Resolution |
|---|---:|---:|---:|
| Primary research dates | 10 days | 3 transfer-test days | 1 second |
| Source BBO updates | 34,133,088 | 35,872,905 | Event level |
| Total BBO updates | **70,005,993 across both assets** | | |
| Total aggregate trades | **10,743,814 across both assets** | | Event level |
| Final labeled observations | 860,944 | 258,282 | 1 second |
| Held-out execution tape | 3 days | 3 days | 100 ms |

Exact per-day counts and diagnostics are in [`reports/tables/data_quality.csv`](reports/tables/data_quality.csv) and [`reports/tables/feature_summary.csv`](reports/tables/feature_summary.csv). Raw archives and derived panels are intentionally excluded from Git because they are reproducibly downloadable and large.

```text
2–6 Jan 2024            7–8 Jan 2024             9–11 Jan 2024
┌─────────────────┐     ┌─────────────────┐       ┌────────────────────────┐
│ TRAIN           │ ──▶ │ VALIDATE        │ ────▶ │ UNTOUCHED PRIMARY TEST │
│ fit parameters  │     │ stop + calibrate│       │ forecast + execution   │
└─────────────────┘     └─────────────────┘       └────────────────────────┘
                                                        │
                                                        ▼
                                              ┌────────────────────────┐
                                              │ FROZEN SOLUSDT TRANSFER│
                                              │ no fit / no calibration│
                                              └────────────────────────┘
```

## Modeling details

The target is a three-class five-second mid-price outcome. Let \(m_t\) be the midpoint and \(s_t\) the spread in basis points:

\[
r_{t,5}=10^4\log(m_{t+5}/m_t), \qquad
y_t=\begin{cases}
\text{down} & r_{t,5}<-0.5s_t\\
\text{flat} & |r_{t,5}|\le 0.5s_t\\
\text{up} & r_{t,5}>0.5s_t.
\end{cases}
\]

Features cover top-of-book imbalance and microprice, Cont-style order-flow imbalance, aggressive-trade imbalance, quote/trade intensities, rolling returns and volatility, ±1/2/5% depth context, feed timing, and cyclical time of day over 5/20/60/300-second windows.

The passive controller uses a directional alpha \(a_t\) and normalized inventory \(q_t/Q\):

\[
\text{reservation signal}_t = a_t - \lambda q_t/Q.
\]

This signal gates bid/ask participation under a hard inventory limit. It does **not** assume touch-equals-fill: an order fills only after eligible aggressive volume exceeds the assumed queue ahead plus the submitted quantity.

For derivations and assumption tables, read the [technical methodology](docs/METHODOLOGY.md).

## Reproduce the study

Python 3.12 is recommended.

```bash
git clone https://github.com/sajeev1003/Order-Flow-To-Execution.git
cd Order-Flow-To-Execution
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-lock.txt
python -m pip install -e . --no-deps

oflow download                     # official archives + checksum verification
python scripts/run_full_study.py   # prepare → features → research → simulate → plots
pytest
python scripts/verify_release.py --verify-manifest
```

The raw download is approximately 1 GiB compressed. CPU execution is supported; the TCN uses CUDA automatically when available. See the [reproducibility protocol](docs/REPRODUCIBILITY.md) before rerunning or extending the final test.

## Repository map

```text
.
├── configs/capstone.yaml           # frozen dates, features, models, costs
├── src/oflow/
│   ├── data.py                     # download, checksums, causal aggregation
│   ├── features.py                 # labels and market-microstructure features
│   ├── models.py                   # priors, logistic models, XGBoost
│   ├── tcn.py                      # causal residual temporal CNN
│   ├── calibration.py              # validation-only temperature scaling
│   ├── validation.py               # chronology, purge/embargo utilities
│   ├── metrics.py                  # proper scores + stationary bootstrap
│   ├── backtest.py                 # taker and queue-aware maker simulators
│   ├── research.py                 # estimation, transfer, ablations, inference
│   ├── simulation.py               # latency/fee/queue scenario matrix
│   └── plots.py                    # publication-quality result figures
├── notebooks/                      # three narrative research walkthroughs
├── reports/
│   ├── capstone_report.pdf         # full paper
│   ├── executive_summary.pdf       # two-page decision summary
│   ├── figures/                    # high-resolution visual evidence
│   └── tables/                     # machine-readable published results
├── presentation/                   # optional presentation build source
├── docs/                           # methodology, cards, limits, oral defense
└── tests/                          # causal, statistical, and execution invariants
```

## Portfolio deliverables

- [Full capstone report](reports/capstone_report.pdf)
- [Executive summary](reports/executive_summary.pdf)
- [Technical methodology](docs/METHODOLOGY.md)
- [Data card](docs/DATA_CARD.md) and [model card](docs/MODEL_CARD.md)
- [Limitations and failure modes](docs/LIMITATIONS.md)
- [Release verification and integrity manifest](docs/VERIFICATION.md)
- [Oral-defense guide](docs/DEFENSE_GUIDE.md)
- [Resume bullets](docs/RESUME_BULLETS.md)

## Scope boundaries and future research extensions

The present study is complete within its declared top-of-book data and historical-simulation scope. The following extensions require additional data or a newly locked experimental protocol and are therefore outside the claims made here:

1. **Message-level queue reconstruction.** Use order identifiers and complete order lifecycles to estimate queue position, cancellations ahead, hidden liquidity, and matching priority.
2. **Pre-registered robustness validation.** Lock a new test period before analysis, then evaluate multiple volatility regimes, instruments, and venues without refitting to the final samples.
3. **Event-driven execution research.** Combine conditional return distributions with joint quoting, cancellation, and inventory control under partial fills, exchange throttles, funding, tick/lot rules, and participant-specific fees.

## Selected foundations

- Cont, Kukanov & Stoikov, [*The Price Impact of Order Book Events*](https://doi.org/10.1093/jjfinec/nbt003).
- Gould & Bonart, [*Queue Imbalance as a One-Tick-Ahead Price Predictor*](https://doi.org/10.1142/S2382626616500064).
- Zhang, Zohren & Roberts, [*DeepLOB: Deep Convolutional Neural Networks for Limit Order Books*](https://doi.org/10.1109/TSP.2019.2907260).
- Avellaneda & Stoikov, [*High-Frequency Trading in a Limit Order Book*](https://doi.org/10.1080/14697680701381228).
- Politis & Romano, [*The Stationary Bootstrap*](https://doi.org/10.1080/01621459.1994.10476870).
- Bailey et al., [*The Probability of Backtest Overfitting*](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2308659).

## Author and license

**Sajeev Jayaparagasam** · Quantitative research and trading portfolio project

Code is released under the [MIT License](LICENSE). Market data remains subject to the source publisher's terms. Please cite the project using [`CITATION.cff`](CITATION.cff).


---

**📡 free trading signals — daily picks** → https://194-242-56-10.sslip.io/m/gh
