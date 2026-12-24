# From Order Flow to Execution

## Machine learning and inventory-aware trading in limit-order-book markets

**Author:** Sajeev Jayaparagasam<br>
**Artifact type:** Advanced quantitative-research capstone<br>
**Version:** 1.0 · September 2026

## Abstract

This study asks whether short-horizon order-flow information remains useful after the research pipeline is extended from probabilistic prediction to executable trading decisions. It builds a causal one-second research clock from 70,005,993 Binance USD-M futures best-quote updates, 10,743,814 aggregate trades, and percentage-depth snapshots. BNBUSDT is divided chronologically into five training days, two validation days, and three untouched test days; the final three SOLUSDT days form a frozen-model transfer test. The model ladder contains an unconditional class prior, a queue-only logistic baseline, full regularized logistic regression, XGBoost, and a 30-second causal temporal convolutional network. Nontrivial probabilities are temperature-scaled on validation only, and model comparisons use a stationary block bootstrap.

XGBoost achieves the best primary-test log loss (1.0083 versus 1.0367 for the prior) and rank information coefficient (0.1623). Its paired log-loss advantage over the prior is −0.0284 with a 95% bootstrap interval [−0.0348, −0.0234]. The TCN does not beat XGBoost. Retrained ablations identify order-flow variables as the largest incremental feature family. Frozen SOLUSDT transfer retains positive but substantially weaker ordering.

The same calibrated signal is evaluated in two execution settings. A non-overlapping taker policy uses executable bid/ask prices after latency and trades only when expected move exceeds spread, two fees, and a buffer. At zero explicit fee and 100 ms it returns 0.2146 bps per trade over 586 trades, with a dependent-data interval [0.0445, 0.3506]; a 1 bp-per-side fee causes rational abstention. A passive policy requires observed aggressive volume to clear an explicit queue-ahead assumption and enforces hard inventory limits. Inventory-aware alpha gating reduces RMS inventory by 24.6% and simulated loss by 8.7%, but both base policies lose because signed five-second post-fill movement is approximately −1.17 bps. Positive maker outcomes appear only with a −1 bp rebate and zero queue ahead.

The main conclusion is that statistically credible short-horizon prediction is not equivalent to an executable trading edge. Latency, costs, queue position, adverse selection, and inventory are not “backtest details”; they determine the economic interpretation.

## Contributions

1. A checksum-verified, event-to-decision data pipeline with explicit timestamp semantics.
2. A locked train/validation/test and frozen cross-asset transfer protocol.
3. Nested interpretable, nonlinear, and causal deep-learning benchmarks with held-out calibration.
4. Dependence-aware paired inference, feature-family ablation, regime analysis, and signal decay.
5. A cost-aware taker simulator using executable prices after latency.
6. A queue-stressed, inventory-aware passive simulator using observed aggressive volume.
7. A reproducible public artifact with tests, notebooks, machine-readable tables, a paper, and an editable presentation.

## Research design

![Architecture](figures/research_architecture.png)

The central design separates three hypotheses:

- **H1 — predictive information:** order-flow models improve proper probability scores over an unconditional prior.
- **H2 — aggressive deployability:** a selective taker retains positive net expectation after spread, latency, and explicit fees.
- **H3 — passive control:** directional alpha and inventory skew improve the risk/return profile of top-of-book market making.

Each hypothesis can fail independently. This prevents a favorable classifier metric from being presented as evidence of a profitable strategy.

## Data and causal timing

Official daily archives are downloaded from `data.binance.vision`. Every archive is verified against its adjacent SHA-256 checksum before parsing. The study records source rows, retained rows, crossed or locked BBOs, non-positive values, timestamp-order violations, feed-latency anomalies, quote-grid coverage, and execution-tape length.

An event occurring at millisecond `u` is assigned to the next one-second endpoint:

`decision_time(u) = (floor(u / 1000) + 1) * 1000`.

Therefore no within-second event is used at the start of that second. BBO state is forward-filled only after first observation; flows are zero in empty buckets. Slow depth is shifted under the same rule. Rolling windows, labels, and temporal sequences are computed independently for each UTC symbol-day.

The full data audit is documented in [`docs/DATA_CARD.md`](../docs/DATA_CARD.md).

## Features and target

The feature set contains 46 variables spanning:

- spread, BBO queue imbalance, and microprice displacement;
- quote age and feed-timing diagnostics;
- Cont-style event-level order-flow imbalance;
- aggressive signed trade imbalance and intensity;
- quote update intensity;
- rolling returns and volatility;
- ±1%, ±2%, and ±5% depth context;
- rolling queue-imbalance moments;
- cyclical UTC time of day.

Windows are 5, 20, 60, and 300 seconds. The target is the five-second log midpoint return classified as down, flat, or up. The flat band equals half the contemporaneous spread in basis points, making it conditional on the local transaction-cost scale.

![Labels](figures/label_distribution.png)

## Models and calibration

The model ladder is deliberately nested:

1. Laplace-smoothed empirical class prior.
2. Queue logistic regression using imbalance, microprice, five-second OFI, and five-second trade imbalance.
3. Full L2-regularized, class-balanced logistic regression.
4. Regularized histogram XGBoost with validation early stopping.
5. Causal residual TCN over the preceding 30 one-second feature vectors.

Every nontrivial classifier is temperature-scaled on January 7–8 only. The primary and transfer tests do not influence fitting, normalization, early stopping, weighting, calibration, feature design, or signal thresholds.

## Forecast results

![Forecast scorecard](figures/forecast_scorecard.png)

XGBoost leads log loss, Brier score, ECE, macro F1, and rank IC on the untouched primary test. The queue-only model has useful ranking information but worse log loss than the prior, illustrating why discrimination and calibration must be reported separately.

The paired stationary bootstrap gives:

| Model A | Model B | Mean log-loss A−B | 95% interval |
|---|---|---:|---:|
| XGBoost | Class prior | −0.02844 | [−0.03477, −0.02336] |
| XGBoost | Full logistic | −0.04348 | [−0.04789, −0.03910] |
| TCN | XGBoost | +0.00935 | [+0.00711, +0.01189] |

![Reliability](figures/reliability_diagram.png)

![Confusion matrices](figures/confusion_matrices.png)

## Ablation, decay, and transfer

![Ablations](figures/feature_ablations.png)

Removing order-flow features increases XGBoost test log loss by 0.0241; liquidity context, price/volatility, and clock removals increase it by 0.0040, 0.0036, and 0.0011. These are retrained, recalibrated models rather than post-hoc importance values.

![Signal decay](figures/signal_decay.png)

Rank IC declines monotonically toward 60 seconds. This supports a short-lived microstructure mechanism and directly motivates the latency stress test.

![Transfer](figures/cross_asset_transfer.png)

Frozen SOLUSDT transfer produces lower log loss partly because the transfer label distribution is dominated by directional outcomes, but rank IC falls from 0.1623 to roughly 0.036 for XGBoost. Transfer therefore reveals both robustness and material distribution sensitivity.

## Cost-aware taker

For score `z_t = p(up) − p(down)`, expected move is `z_t` times the median absolute non-flat training move. A trade is entered only if the signed expected move exceeds current spread plus two per-side fees plus a 0.15 bp buffer. Longs buy the first ask at or after latency and liquidate at the bid after five seconds; shorts sell bid and cover ask. Decisions do not overlap.

![Cost and latency](figures/taker_cost_latency_heatmap.png)

![Latency frontier](figures/taker_latency_frontier.png)

The zero-fee point estimate falls from 0.3422 bps at zero latency to 0.2146 at 100 ms, 0.1150 at 250 ms, 0.0539 at 500 ms, and −0.0715 at one second. Intervals cross zero from 250 ms onward. At 1 bp per side the hurdle blocks every candidate trade.

## Inventory-aware passive execution

The passive policy adjusts directional alpha by normalized inventory. Bid or ask participation is disabled when the reservation signal is too unfavorable, and inventory cannot exceed ±5 units. A fill needs observed aggressive volume at the order price to clear `queue_fraction * displayed_quantity + order_quantity`; price touch alone is insufficient.

![Equity and inventory](figures/market_maker_equity_inventory.png)

![Policy comparison](figures/inventory_policy_comparison.png)

Under 100 ms latency, zero maker fee, and 50% displayed queue ahead, both policies lose. Alpha/inventory control reduces aggregate loss from 1,882.25 to 1,718.15 quote units and mean RMS inventory from 3.165 to 2.386, but post-fill selection is essentially unchanged.

![Queue sensitivity](figures/market_maker_sensitivity.png)

With zero maker fee, every queue scenario is negative. Across the full final-day grid, the positive outcomes all combine a −1 bp maker rebate with zero queue ahead. This is an optimistic corner of the assumption space, not evidence for base-case profitability.

## Discussion

The forecasting and execution results are mutually consistent. Short-horizon order flow orders future returns, but the mapped edge is sub-basis-point and decays quickly. Aggressive execution consumes it through spread, fees, and latency. Passive execution avoids crossing the spread but selects observations conditional on being filled; that conditioning exposes the strategy to informed or momentum-driven flow. Inventory control can reduce position risk and participation, but it cannot reverse the conditional price movement of fills.

The TCN result is equally important. Sequential deep learning adds representational capacity, yet engineered rolling features already summarize the relevant horizons and XGBoost captures nonlinear thresholds with lower estimation burden. The proper conclusion is not that neural networks are unhelpful, but that this one did not justify its complexity under the locked protocol.

## Limitations

The study is not production-ready. It uses a short calendar span, one venue, two crypto futures, top-of-book rather than message-level queue identities, aggregated trades, slow depth snapshots, generic fee grids, no market impact, and simplified passive fills. Clock jitter, exchange throttles, funding, partial fills, hidden liquidity, cancellations ahead, and self-priority are omitted. A 300-second stationary-bootstrap block is a defensible dependence model, not a guarantee against structural change. Positive zero-fee taker results do not imply live profitability.

The full failure-mode register is in [`docs/LIMITATIONS.md`](../docs/LIMITATIONS.md).

## Conclusion

The project finds statistically credible five-second order-flow predictability, strongest in a calibrated XGBoost model, with order-flow features providing the dominant incremental value. That result degrades under frozen cross-asset transfer and does not automatically create a tradable strategy. A narrow zero-fee taker edge is consumed by latency and explicit fees; passive market making remains adversely selected even when inventory management reduces risk.

The most useful conclusion is methodological: a strong quantitative workflow should trace information through the entire chain—timestamp semantics, validation, calibration, dependence-aware inference, executable prices, queue assumptions, and inventory—and should report where the chain breaks.

## References

1. Avellaneda, M. & Stoikov, S. (2008). *High-frequency trading in a limit order book*. Quantitative Finance. https://doi.org/10.1080/14697680701381228
2. Bailey, D. H. et al. (2016). *The probability of backtest overfitting*. Journal of Computational Finance. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2308659
3. Cont, R., Kukanov, A. & Stoikov, S. (2014). *The price impact of order book events*. Journal of Financial Econometrics. https://doi.org/10.1093/jjfinec/nbt003
4. Gneiting, T. & Raftery, A. E. (2007). *Strictly proper scoring rules, prediction, and estimation*. Journal of the American Statistical Association. https://doi.org/10.1198/016214506000001437
5. Gould, M. D. & Bonart, J. (2016). *Queue imbalance as a one-tick-ahead price predictor in a limit order book*. Market Microstructure and Liquidity. https://doi.org/10.1142/S2382626616500064
6. Politis, D. N. & Romano, J. P. (1994). *The stationary bootstrap*. Journal of the American Statistical Association. https://doi.org/10.1080/01621459.1994.10476870
7. Zhang, Z., Zohren, S. & Roberts, S. (2019). *DeepLOB: Deep convolutional neural networks for limit order books*. IEEE Transactions on Signal Processing. https://doi.org/10.1109/TSP.2019.2907260

## Reproducibility statement

All dates, features, hyperparameters, fee/latency/queue grids, and the random seed are declared in [`configs/capstone.yaml`](../configs/capstone.yaml). Published CSVs are under [`reports/tables`](tables); source code is under [`src/oflow`](../src/oflow); causal/statistical/execution invariants are tested under [`tests`](../tests). Raw market archives are not redistributed and can be retrieved with `oflow download`.
