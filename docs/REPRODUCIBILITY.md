# Reproducibility protocol

## Environment

Use Python 3.12. The exact environment used for the published run is recorded in `requirements-lock.txt`; broader compatible bounds live in `pyproject.toml`.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-lock.txt
python -m pip install -e . --no-deps
```

## Full reproduction

The default commands create ignored `artifacts/` directories, so raw archives, derived panels, prediction tapes, and model binaries do not enter Git history.

```bash
oflow download
python scripts/run_full_study.py
python scripts/build_notebooks.py
python scripts/build_report.py
```

`oflow download` retrieves all declared archives and verifies the adjacent publisher checksums. `run_full_study.py` then runs prepare → features → research → simulate → plots. The final two commands rebuild the executed companion notebooks and both report PDFs from the published tables and figures. Each research stage is also callable independently. All randomness is governed by the seed in `configs/capstone.yaml`.

## Expected compute

The raw compressed download is approximately 1 GiB. Peak working storage is larger because Parquet panels and model artifacts are generated locally. CPU training is supported; a CUDA device is used automatically for the TCN when available. Runtime depends materially on disk throughput and core count.

## Quality gates

```bash
python -m compileall -q src tests
pytest --cov=oflow --cov-branch --cov-report=term-missing
python scripts/verify_release.py --verify-manifest
```

The tests cover causal feature invariance, day-boundary isolation, explicit timestamp units, checksum failure, temporal sequence boundaries, calibration, reproducible stationary bootstrap, post-latency quote lookup, non-overlapping taker positions, passive queue depletion, and inventory bounds.

## Reproduction contract

A valid rerun must satisfy all of the following:

- SHA-256 checksums match before parsing.
- Train < validation < test with no timestamp overlap.
- Every model probability row sums to one.
- Test and transfer rows are never sampled for fitting.
- Taker prices are executable bid/ask quotes at or after configured latency.
- Passive fills require eligible aggressive volume, not touch alone.
- Conclusions report assumptions and adverse results as prominently as favorable ones.
