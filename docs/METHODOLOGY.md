# Technical methodology

## 1. Research question

Can short-horizon order-flow information produce a calibrated, out-of-sample probability forecast that remains economically meaningful after executable prices, latency, explicit fees, queue position, adverse selection, and inventory are introduced?

The project is organized around a deliberate sequence:

1. establish causal information timing;
2. compare predictive models under one locked chronology;
3. test incremental feature value and cross-asset transfer;
4. convert probabilities into a cost-aware aggressive policy;
5. use the same alpha inside a stateful passive policy;
6. stress the assumptions that the historical feed cannot identify.

## 2. Market data and clock construction

The source archives contain best bid/offer updates, aggregate trades, and periodic percentage-depth snapshots. Each daily ZIP is verified against the adjacent publisher SHA-256 file.

The one-second research grid uses the right endpoint of a half-open bucket. An event timestamped at millisecond \(u\) becomes observable at

\[
\tau(u)=\left(\left\lfloor \frac{u}{1000}\right\rfloor+1\right)1000.
\]

Thus, an event at 12:00:00.125 is first available to a decision stamped 12:00:01.000. Top-of-book state is carried forward after the first valid observation; flow variables are zero in buckets without events. A separate 100 ms BBO grid is built only for the held-out execution period. It is never used to train the forecasting models.

Quality checks reject crossed/locked quotes and non-positive quote sizes or trades, record feed-timestamp anomalies, and test observed ordering. The published run processed 70,005,993 BBO updates and 10,743,814 aggregate trades without a recorded violation in those fields.

## 3. Order-flow variables

For bid price \(p^b_n\), bid size \(q^b_n\), ask price \(p^a_n\), and ask size \(q^a_n\), the event-level best-quote order-flow imbalance follows the signed change construction of Cont, Kukanov, and Stoikov:

\[
e_n = I(p^b_n\ge p^b_{n-1})q^b_n-I(p^b_n\le p^b_{n-1})q^b_{n-1}
      -I(p^a_n\le p^a_{n-1})q^a_n+I(p^a_n\ge p^a_{n-1})q^a_{n-1}.
\]

The implementation expresses the equal-price case as a size revision and the price-improvement/depletion cases as entering or leaving displayed depth. Event values are summed into decision buckets and normalized by rolling mean top depth.

Top-of-book queue imbalance is

\[
QI_t=\frac{q^b_t-q^a_t}{q^b_t+q^a_t},
\]

and the size-weighted microprice is

\[
\mu_t=\frac{p^a_tq^b_t+p^b_tq^a_t}{q^b_t+q^a_t}.
\]

Aggressive trade sign is inferred from `is_buyer_maker`: a buyer-maker trade represents sell aggression and receives a negative sign; otherwise it receives a positive sign.

## 4. Features and label

The 46 model inputs include:

- spread, BBO imbalance, and microprice displacement;
- feed latency and quote age;
- ±1%, ±2%, and ±5% depth imbalance and log total depth;
- rolling returns and realized one-second volatility;
- normalized OFI, signed trade imbalance, and trade intensity;
- quote intensity and queue-imbalance moments;
- cyclical UTC time of day.

Rolling windows are 5, 20, 60, and 300 seconds. Each day is processed independently, so no feature history or forward label can cross midnight.

With midpoint \(m_t\), spread in basis points \(s_t\), horizon \(h=5\), and band multiplier \(c=0.5\):

\[
r_{t,h}=10^4\log(m_{t+h}/m_t),
\]

\[
y_t=0\;\text{if}\;r_{t,h}<-cs_t,\quad
y_t=1\;\text{if}\;|r_{t,h}|\le cs_t,\quad
y_t=2\;\text{if}\;r_{t,h}>cs_t.
\]

The adaptive band makes “flat” proportional to the local quoted cost rather than an arbitrary return threshold.

## 5. Chronology and leakage control

| Split | Instrument | Dates | Function |
|---|---|---|---|
| Train | BNBUSDT | 2–6 Jan 2024 | fit parameters and normalization |
| Validation | BNBUSDT | 7–8 Jan 2024 | early stopping and temperature |
| Primary test | BNBUSDT | 9–11 Jan 2024 | final forecast and execution results |
| Transfer test | SOLUSDT | 9–11 Jan 2024 | frozen-model robustness |

The code asserts `max(train) < min(validation) < min(test)`. Test labels never affect feature scaling, class weights, early stopping, calibration, hyperparameters, or signal thresholds. Temporal sequences are enumerated within `segment_id = symbol-date`; their left edge cannot enter another day.

Because five-second labels overlap at one-second frequency, the effective observations are dependent. Model comparisons therefore use paired stationary bootstrap resampling of row-level log-loss differences with an expected block length of 300 seconds. Taker intervals use shorter blocks over non-overlapping trades.

## 6. Model ladder

### 6.1 Class prior

The baseline outputs Laplace-smoothed training class frequencies. It tests whether complex models improve proper scoring rules rather than merely classification accuracy.

### 6.2 Queue-only logistic regression

This interpretable microstructure baseline uses BBO imbalance, microprice displacement, five-second normalized OFI, and five-second trade imbalance. Inputs are standardized on training data; the multinomial logistic model uses L2 regularization and balanced class weights.

### 6.3 Full logistic regression

The full linear baseline receives all 46 standardized inputs with identical regularization and class weighting. Comparing it with the queue model tests whether additional context helps linearly.

### 6.4 XGBoost

The nonlinear tabular model uses histogram trees, depth 5, learning rate 0.04, row/column subsampling, L1/L2 regularization, balanced observation weights, and validation early stopping. The configuration caps the ensemble at 450 trees.

### 6.5 Causal temporal convolutional network

The TCN observes the preceding 30 feature vectors. A 1×1 projection feeds three residual convolution blocks with kernel width 3 and dilations 1, 2, and 4. Left padding is applied before each convolution, so the representation at time \(t\) cannot use a future input. Batch normalization, GELU, dropout, AdamW, gradient clipping, cosine learning-rate decay, and validation early stopping are used. The published run selected epoch 2; additional epochs did not improve validation log loss.

## 7. Probability calibration and forecast metrics

If the uncalibrated probability vector is \(p\), temperature scaling computes

\[
\tilde p_k(T)=\frac{\exp(\log p_k/T)}{\sum_j\exp(\log p_j/T)}.
\]

The single positive temperature is selected by validation log loss and frozen before testing.

Metrics include:

- multiclass log loss and Brier score (proper scoring rules);
- expected calibration error over maximum-confidence bins;
- accuracy, balanced accuracy, and macro F1;
- directional accuracy on non-flat labels;
- row-normalized confusion matrices;
- Spearman rank correlation between \(p(up)-p(down)\) and future return.

## 8. Feature diagnostics and robustness

Gain importance is shown only as a descriptive diagnostic. Incremental evidence comes from four retrained XGBoost ablations that remove order-flow, liquidity-context, price/volatility, or clock features. Each ablation is early-stopped and calibrated on the same validation period, then evaluated once on the locked primary test.

Signal decay recomputes future midpoint returns at 1, 5, 10, 20, and 60 seconds. Regime tables split test observations by volatility tercile and median spread. Cross-asset transfer applies every frozen model to SOLUSDT without refitting or recalibration.

## 9. Aggressive execution policy

At decision time \(t\), let

\[
z_t=p_t(up)-p_t(down), \qquad \widehat m_t=z_tM,
\]

where \(M\) is the median absolute non-flat five-second training move. A trade occurs only when the expected move exceeds the contemporaneous round-trip hurdle:

\[
H_t=\text{spread}_t+2f+b,
\]

where \(f\) is fee per side and \(b=0.15\) bps is a signal buffer. Long positions pay the executable ask at the first BBO at or after \(t+L\) and liquidate at the executable bid after five seconds; shorts do the converse. Decisions are five seconds apart, so positions do not overlap. Latency \(L\) spans 0, 100, 250, 500, and 1,000 ms; fee per side spans 0, 1, 2, and 5 bps.

This is a selective policy. “No trade” is a valid economic prediction when costs exceed estimated edge.

## 10. Passive execution and inventory control

At each five-second quote decision, the alpha score is adjusted by current inventory:

\[
R_t=M z_t w_\alpha-\lambda\frac{q_t}{Q_{max}},
\]

where \(\lambda=0.35\) bps in the inventory-aware policy. Bid participation is disabled when the signal is too bearish; ask participation is disabled when it is too bullish. Hard inventory bounds are ±5 units.

An order at the BBO does not fill merely because the market trades there. For a bid, observed sell-aggressive volume at or below the bid must reach

\[
V^{bid}_{required}=\phi q^{bid}_{displayed}+q_{order},
\]

and symmetrically for an ask. Queue-ahead fraction \(\phi\) is stressed at 0, 0.5, and 1.0. Maker fee/rebate is stressed at −1, 0, and +1 bps; latency uses the same five-point grid. Open inventory is liquidated at the final executable touch with a 5 bps taker fee.

The simulator cannot identify cancellations ahead, hidden liquidity, matching priority, or the strategy's effect on the book. The grid is therefore an assumption map—not a confidence interval around true live P&L.

## 11. Main empirical results

XGBoost produces primary-test log loss 1.0083, Brier score 0.6155, ECE 0.0157, macro F1 0.4415, and rank IC 0.1623. Its log-loss gain over the class prior is 0.0284 (2.74% relative). The stationary-bootstrap interval for XGBoost minus prior is [−0.0348, −0.0234].

The TCN ranks second by log loss at 1.0177 but is statistically worse than XGBoost by 0.00935 [0.00711, 0.01189]. This rejects the convenient narrative that temporal deep learning must dominate well-regularized trees on engineered microstructure features.

Removing the 22 order-flow-related inputs increases XGBoost test log loss by 0.0241. Removing liquidity context or price/volatility increases it by about 0.0040 and 0.0036; clock features contribute about 0.0011.

At 100 ms and zero explicit fee, the XGBoost taker produces 586 non-overlapping trades with mean 0.2146 bps and a 95% block-bootstrap interval [0.0445, 0.3506]. The point estimate declines from 0.3422 bps at zero latency to −0.0715 bps at one second. Once the hurdle includes 1 bp per side, the policy finds no trade with sufficient ex-ante edge.

Under the base passive assumptions (100 ms, zero maker fee, 50% queue ahead), both policies lose. The alpha/inventory policy improves aggregate quote-currency P&L from −1,882.25 to −1,718.15 and reduces mean RMS inventory from 3.165 to 2.386. Five-second post-fill movement remains around −1.17 bps, identifying adverse selection as the dominant failure. Positive scenarios occur only under a −1 bp rebate and zero queue ahead.

## 12. Interpretation

The project supports four conclusions:

1. Order-flow variables carry short-horizon predictive information under a locked out-of-sample protocol.
2. Model ranking depends on proper probability scores; accuracy alone obscures the result.
3. Statistical predictability is not equivalent to an executable edge. Latency and costs consume a sub-basis-point opportunity quickly.
4. Inventory control manages exposure; it does not manufacture spread capture when fills are adversely selected.

The correct research response is not to hide the negative strategies. It is to identify which layer fails, quantify the sensitivity, and specify the data or mechanism needed to improve it.
