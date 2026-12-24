# Executive summary

## From Order Flow to Execution

**Sajeev Jayaparagasam**

### Decision

The study supports **short-horizon predictive signal**, but rejects a broad claim of immediate deployability. XGBoost improves proper probability scores on an untouched BNBUSDT test and retains weaker ordering under frozen SOLUSDT transfer. A selective taker has a positive zero-fee estimate through 100 ms, but explicit costs eliminate every candidate. Inventory-aware passive quoting reduces exposure and loss but remains adversely selected.

### Evidence

| Layer | Result | Interpretation |
|---|---|---|
| Data | 70.0M BBO updates; 10.7M aggregate trades; SHA-256 verification | Auditable provenance and causal time semantics |
| Forecast | XGBoost log loss 1.0083 vs prior 1.0367 | 2.74% relative proper-score gain |
| Inference | XGBoost−prior −0.0284, CI [−0.0348, −0.0234] | Difference survives serial-dependence-aware resampling |
| Complexity | TCN−XGBoost +0.00935, CI [+0.00711, +0.01189] | Deep sequence model does not earn its complexity |
| Transfer | XGBoost rank IC 0.162 primary → 0.036 SOL | Mechanism transfers weakly, with substantial shift |
| Taker | +0.2146 bps/trade at 100 ms, zero fee | Thin edge; CI [0.0445, 0.3506] over 586 trades |
| Costs | No trades at 1 bp per side | Expected move does not clear spread + fees + buffer |
| Maker | RMS inventory −24.6%; loss −8.7% | Better control, not a profitable base policy |
| Selection | Mean signed 5 s post-fill move ≈ −1.17 bps | Adverse selection is the binding passive failure |

### Recommendation

Do not spend the next research cycle on a larger classifier alone. The highest-value extension is message-level queue data and an event-driven execution model: exact priority, cancellations ahead, partial fills, tick/lot rules, measured gateway latency, and participant-specific fees. Any material model or strategy change should be evaluated on a newly pre-registered test period.

### Guardrail

All P&L is historical simulation under explicit top-of-book, latency, fee, and queue assumptions. It is not a claim of live performance or financial advice.


---

📡 free trading signals — daily picks → [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)
