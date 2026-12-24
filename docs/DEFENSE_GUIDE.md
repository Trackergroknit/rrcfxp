# Oral-defense and interview guide

## Ninety-second project pitch

“I built an end-to-end market-microstructure study called *From Order Flow to Execution*. I processed about 70 million BBO updates and 10.7 million aggregate trades from checksum-verified Binance futures archives. The key design choice is a causal one-second clock: events only become available at the end of their bucket, and rolling features, labels, and TCN sequences cannot cross a day boundary.

I compared an unconditional prior, two logistic baselines, XGBoost, and a causal 30-second TCN. Models were fit on five BNB days, early-stopped and calibrated on two later days, then evaluated once on three untouched days and a frozen SOL transfer. XGBoost achieved the best test log loss, 1.008 versus 1.037 for the prior, and the paired stationary-bootstrap interval excluded zero. Order-flow ablation caused the largest deterioration. The TCN was statistically worse than XGBoost, which I report as a negative result.

Then I separated prediction from trading. A taker using executable bid/ask prices made about 0.21 bps per trade at 100 milliseconds with zero explicit fee, but the edge vanished under fees. An inventory-aware maker reduced RMS inventory by about 25%, yet both passive policies lost because fills were adversely selected. My conclusion is not ‘I found a profitable bot’; it is that causal signal exists, but deployability is controlled by latency, fees, queue position, and selection.”

## Questions a quantitative researcher may ask

### Why a three-class label instead of regression?

The economic flat band handles microstructure noise relative to the contemporaneous spread and makes calibrated directional probabilities directly usable. Regression would be a valuable extension, especially a conditional distribution or quantile model, but would not remove the need for execution-aware thresholds.

### How did you prevent leakage?

Events are shifted to the next bucket; each day is transformed separately; training, validation, and test dates are strictly ordered; scaling/class weights/early stopping/calibration use no test row; TCN sequence endpoints are constrained to a symbol-day; and execution tapes exist only for held-out dates.

### Why is the class prior better in log loss than the queue-only logistic?

The queue model improves ordering and directional behavior but assigns probabilities that are not consistently better under the full multiclass proper score. Log loss penalizes confident mistakes. This is why I use nested baselines and calibration rather than reporting accuracy alone.

### Why does XGBoost beat the TCN?

The engineered rolling features already summarize multiple relevant horizons, and tabular trees exploit nonlinear thresholds efficiently. The TCN adds sequential capacity but also estimation variance and optimization burden. The observed result says the extra capacity did not earn its place on this sample; it does not prove TCNs are generally inferior.

### Why use a stationary bootstrap?

One-second labels overlap over five seconds and market states persist. IID resampling would understate dependence. The stationary bootstrap samples random-length circular blocks, preserving local serial structure while avoiding fixed block boundaries.

### Is a rank IC of 0.16 suspiciously high?

It is a short-horizon, overlapping-label correlation on a single market and short period. I therefore avoid annualizing it, use block inference, show decay, lock chronology, and test cross-asset transfer where it falls sharply. It should be interpreted as sample-specific predictive ordering, not a production Sharpe ratio.

## Questions a quantitative trader may ask

### What exactly is executable in the taker simulation?

A long enters at the first ask at or after the decision plus latency and exits at the first bid at or after five seconds plus latency. A short enters at bid and exits at ask. Decisions are non-overlapping. The hurdle includes the observed spread, two fees, and a buffer before a trade is allowed.

### Why are there no trades at 1 bp per side?

The calibrated expected move never clears spread plus 2 bps of round-trip explicit fee plus the signal buffer. Abstaining is the intended outcome; forcing trades would convert a prediction study into a knowingly negative strategy.

### How are passive fills modeled?

A bid needs observed sell-aggressive volume at or below its price to clear `queue_fraction × displayed_bid_qty + order_qty`; asks are symmetric. I test zero, half, and a full displayed queue ahead. It is more conservative than touch-equals-fill but still not a true queue reconstruction.

### Why did market making lose?

Filled orders experienced roughly −1.17 bps of signed five-second price movement. Earned spread was insufficient after adverse selection and terminal liquidation. Alpha gating reduced participation and inventory but did not materially improve selection.

### What would make the market-making experiment production-grade?

Message-level L2/L3 data, order identifiers, exact matching rules, cancellation and partial-fill dynamics, self-priority, exchange throttles, participant fee tier, measured network/gateway latency, market impact, funding, and an event-driven quote/cancel controller.

## Whiteboard derivations to know

1. Derive queue imbalance and the microprice; explain why the microprice shifts toward the thin side's price.
2. Walk through Cont-style OFI for unchanged bid price, bid improvement, and bid depletion.
3. Show why a round-trip aggressive hurdle contains one spread plus two fees.
4. Explain temperature scaling as logits divided by a positive scalar.
5. Explain why stationary bootstrap block lengths are geometric.
6. Derive how inventory skew changes bid/ask participation and prevents an unbounded position.

## Statements to avoid

- “The model is profitable.” Say which policy, cost, latency, queue, period, and interval.
- “The confidence interval proves alpha.” It quantifies sampling uncertainty under a resampling model; it does not cover structural change.
- “Feature importance proves causality.” It is descriptive; retrained ablations test incremental predictive value.
- “The TCN failed.” It did not beat XGBoost under this representation, sample, and protocol.
- “A passive fill happened when price touched.” The simulator requires eligible aggressive volume to clear an assumed queue.


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
