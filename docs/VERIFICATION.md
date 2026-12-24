# Release verification

This repository was audited as a single release on 3 September 2026. The checks below validate internal consistency and reproducibility mechanics; they do not convert a historical simulation into evidence of live profitability.

## Automated release gate

Run the deterministic release verifier from the repository root:

```bash
python scripts/verify_release.py --verify-manifest
```

The verifier checks:

- all published headline values against the machine-readable research tables;
- expected bootstrap signs, taker trade counts, maker stress cases, and data-quality invariants;
- three valid, executed notebooks with no error outputs;
- 39 report pages and two executive-summary pages, including author metadata;
- every relative Markdown link in the repository; and
- every release file against `RELEASE_MANIFEST.sha256`.

The machine-readable audit result is in [`reports/release_verification.json`](../reports/release_verification.json).

## Test and document checks

At release time:

- `pytest` completed with **20 passed**;
- Python source compilation completed without errors;
- the 39-page report and two-page summary were rendered and visually inspected; and
- package installation without dependency resolution and CLI/configuration smoke checks completed successfully.

## Integrity manifest

`RELEASE_MANIFEST.sha256` contains a SHA-256 digest for every public release file except the manifest itself. Text files are canonicalized to LF before hashing so verification is stable across operating systems; binary artifacts are hashed byte-for-byte. The manifest intentionally excludes ignored caches, large reproducible data/model artifacts, Git metadata, and temporary inspection output.

To regenerate the audit record and hashes after an intentional release change:

```bash
python scripts/verify_release.py --write-json --write-manifest
python scripts/verify_release.py --verify-manifest
```

Any content change after manifest generation should make the second command fail until the release is deliberately re-audited.


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
