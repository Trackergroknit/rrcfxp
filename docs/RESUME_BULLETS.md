# Resume and application bullets

Choose two or three; do not paste all of them into one resume.

## Quantitative researcher version

- Built a leakage-safe limit-order-book research pipeline over **70.0M BBO updates and 10.7M aggregate trades**, with publisher checksum verification, causal event bucketing, strict train/validation/test chronology, and frozen cross-asset transfer.
- Benchmarked calibrated priors, logistic baselines, XGBoost, and a causal TCN for five-second price-state forecasting; XGBoost improved untouched-test log loss by **0.0284** vs the prior, with a **300-second stationary-bootstrap CI excluding zero**.
- Designed retrained feature-family ablations and regime/signal-decay diagnostics; removing order-flow variables produced a **+0.0241** test log-loss penalty, the largest incremental contribution.

## Quantitative trader version

- Converted calibrated order-flow probabilities into non-overlapping taker and inventory-aware maker policies using **executable bid/ask prices**, explicit latency/fee grids, hard inventory limits, and aggressive-volume queue-depletion fills.
- Quantified a thin zero-fee taker edge of **+0.215 bps/trade at 100 ms** (95% dependent-data CI **[+0.044, +0.351]**) and showed the strategy rationally abstains once fees exceed predicted edge.
- Diagnosed passive-strategy failure: inventory-aware gating reduced RMS inventory **24.6%** and simulated loss **8.7%**, while post-fill adverse selection remained approximately **−1.17 bps**.

## One-line project entry

**From Order Flow to Execution** — Python, pandas, scikit-learn, XGBoost, PyTorch; causal microstructure ML, probability calibration, stationary bootstrap, latency/fee/queue-stressed execution simulation.

## GitHub description

Leakage-safe market-microstructure ML: 70M BBO events → calibrated forecasts → cost-aware taker and queue-aware inventory control.


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
