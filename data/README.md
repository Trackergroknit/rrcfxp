# Data policy

Raw exchange archives and derived feature panels are intentionally excluded from Git history. They are large, reproducibly downloadable, and remain subject to the source publisher's terms.

Run `oflow download` to retrieve the exact Binance USD-M futures archives declared in [`configs/capstone.yaml`](../configs/capstone.yaml). The pipeline downloads each adjacent `.CHECKSUM` file, verifies SHA-256 before parsing, and stops on a mismatch.

Generated data is written under the ignored `artifacts/` directory by default. Published aggregate diagnostics are available in [`reports/tables/data_quality.csv`](../reports/tables/data_quality.csv) and [`reports/tables/feature_summary.csv`](../reports/tables/feature_summary.csv); no raw market data is redistributed in this repository.
