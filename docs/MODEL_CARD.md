# Model card

## Task

Estimate calibrated probabilities for a five-second mid-price outcome: down, economically flat, or up. The flat band is one-half of the contemporaneous quoted spread, so the label reflects the local cost scale rather than an arbitrary fixed return.

## Model ladder

1. **Class prior:** unconditional empirical class frequencies with Laplace smoothing.
2. **Queue logistic:** standardized logistic regression using only queue imbalance, microprice displacement, five-second OFI, and five-second trade imbalance.
3. **Full logistic:** L2-regularized, class-balanced logistic regression over the full causal feature set.
4. **XGBoost:** class-balanced histogram gradient boosting with shrinkage, row/column subsampling, and validation early stopping.
5. **Causal TCN:** a residual temporal convolutional network over the preceding 30 one-second feature vectors, with left-only padding and dilations 1, 2, and 4.

All nontrivial model probabilities are temperature-scaled on the held-out validation period. No test or transfer observation is used for fitting, early stopping, feature normalization, or calibration.

## Intended use

This is an educational market-microstructure research artifact for demonstrating experimental design, probabilistic modeling, and execution-aware evaluation. It is not a production trading model, financial advice, or a claim of persistent alpha.

## Evaluation

Forecasting metrics include log loss, multiclass Brier score, expected calibration error, macro F1, balanced accuracy, non-flat directional accuracy, confusion matrices, and rank information coefficient. Paired model comparisons use a stationary block bootstrap to preserve short-horizon serial dependence.

Economic evaluation is deliberately separate: a cost-aware taker policy and an inventory-aware passive policy are tested under latency, fee, and queue-position grids. A model can improve a scoring rule without supporting a profitable executable strategy.

## Risk and limitations

- Ten primary-asset days are enough for a rigorous capstone protocol, not for a production mandate.
- Crypto futures microstructure may not transfer to equities, options, or other venues.
- Fee tiers, rebates, network latency, and matching priority vary by participant and over time.
- Gain importance and ablations diagnose predictive contribution, not economic causality.
- Hyperparameters were fixed in the configuration; repeated experimentation against the final test would invalidate its untouched status.


---

📡 daily picks: [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)
