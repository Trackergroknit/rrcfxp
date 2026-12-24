# Limitations and failure modes

## What the project establishes

The study establishes that a fixed set of causal order-flow features improves probability forecasts over nested baselines on one untouched BNBUSDT period, that the improvement degrades but does not disappear under a frozen SOLUSDT transfer, and that execution assumptions dominate strategy conclusions.

It does **not** establish a production-ready alpha, persistent profitability, or general validity across markets.

## Data limitations

1. **Top-of-book only.** BBO updates do not identify individual orders or exact queue priority.
2. **Aggregated trades.** One record can represent multiple fills; aggressor side is inferred from maker status.
3. **Slow depth context.** Percentage-depth snapshots are informative context, not a reconstructable full limit order book.
4. **Short calendar span.** Ten primary days and three transfer days support a disciplined capstone, not a production mandate.
5. **One venue and product family.** Findings may not transfer to equities, options, spot markets, or venues with different matching rules.
6. **Historical archive semantics.** Publisher corrections or schema changes could affect future reproductions; checksums protect integrity, not economic stationarity.

## Modeling limitations

1. Overlapping five-second labels induce serial dependence. The stationary bootstrap addresses inference but does not create independent observations.
2. Temperature scaling is global; class-conditional or regime-conditional miscalibration may remain.
3. The expected-move mapping uses a scalar training statistic rather than a conditional return distribution.
4. Gain importance is not causal. Ablations are stronger but can redistribute information across correlated feature families.
5. Hyperparameter search is intentionally limited to avoid extensive test-adjacent iteration; another pre-registered test is needed after major changes.
6. Frozen cross-asset scaling exposes distribution shift but is not necessarily the best deployment normalization.

## Execution limitations

1. Queue ahead is a scenario parameter; cancellations, hidden liquidity, self-priority, and order amendments are unobserved.
2. The simulator assumes the strategy is small and has no market impact.
3. Network jitter, exchange gateway queues, clock synchronization error, rejected orders, throttles, and downtime are omitted.
4. Partial fills within an order are simplified to a complete fill once the queue threshold is crossed.
5. Fees are generic grids, not a claim about any participant's tier. Funding, borrow, and tax are omitted.
6. Terminal liquidation uses the observed touch and a fixed fee; emergency inventory controls are not modeled.
7. Passive quotes remain at the observed BBO during each five-second interval. Production quoting would react to every market event.

## Statistical limitations

- Bootstrap interval width depends on the selected expected block length.
- Multiple reported diagnostics create researcher degrees of freedom even when the final test is locked.
- A favorable confidence interval on 586 zero-fee trades is not a guarantee of future positive expectation.
- Regime partitions are descriptive and defined on the test sample; they are not separately pre-registered hypotheses.

## Known negative results

- The causal TCN does not outperform XGBoost on primary log loss.
- The queue-only logistic baseline has useful ordering but worse log loss than the unconditional prior because its confidence is insufficiently robust after transfer/calibration.
- Explicit taker fees of 1 bp per side exceed all mapped opportunities under the configured hurdle.
- The passive base case loses under both symmetric and alpha/inventory policies.
- Inventory control reduces risk and loss but does not materially change five-second adverse selection.
- Positive passive scenarios require the most optimistic queue assumption and a substantial rebate.

These results are retained because diagnosing failure under realistic constraints is more informative than optimizing a backtest until it looks attractive.


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
