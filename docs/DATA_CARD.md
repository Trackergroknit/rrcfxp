# Data card

## Dataset identity

- **Source:** Binance public market-data archives (`data.binance.vision`)
- **Venue/feed:** Binance USD-M futures
- **Primary instrument:** BNBUSDT
- **Frozen transfer instrument:** SOLUSDT
- **Event families:** best bid/offer updates (`bookTicker`), aggregate trades (`aggTrades`), and percentage-depth snapshots (`bookDepth`)
- **Study dates:** 2–11 January 2024 for BNBUSDT; 9–11 January 2024 for SOLUSDT
- **License/terms:** users should review Binance's current public-data terms before redistribution. Raw archives are downloaded from source and are not committed here.

## Integrity and provenance

Every archive is paired with its publisher-provided `.CHECKSUM` file. The pipeline computes SHA-256 locally and fails before parsing if the digest differs. The resulting quality table records source and retained row counts, timestamp-order violations, crossed/locked quotes, non-positive sizes, negative feed latencies, grid coverage, and execution-tape length.

## Time semantics

Features are available at the **end** of each one-second bucket. An event timestamped within second `t` is assigned to decision time `t + 1 second`; this prevents using an event before it arrives. Top-of-book state is forward-filled only after its first observed quote. Slow depth snapshots are also shifted to their next decision bucket. Rolling windows and targets are computed independently within each UTC symbol-day.

## Dataset partitions

| Purpose | Instrument | Dates | Permitted use |
|---|---|---|---|
| Training | BNBUSDT | 2–6 Jan | Parameter estimation |
| Validation | BNBUSDT | 7–8 Jan | Early stopping and temperature scaling |
| Test | BNBUSDT | 9–11 Jan | Final forecasting and execution evaluation only |
| Transfer test | SOLUSDT | 9–11 Jan | Frozen-model robustness only; no refitting |

## Known limitations

The archive provides top-of-book rather than full message-level queue identities. Queue position, cancellations ahead, hidden liquidity, and exchange matching priority cannot be reconstructed exactly. The market-making simulator therefore exposes queue-ahead fractions as explicit scenarios and requires observed aggressive trade volume to clear the assumed queue plus the strategy order. Results are historical simulation—not live fills or investment performance.


---

📡 daily picks: [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)
