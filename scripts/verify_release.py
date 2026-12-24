# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""Verify that committed research claims and portfolio artifacts agree."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from pathlib import Path

import nbformat
import pandas as pd
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
TABLES = REPORTS / "tables"
MANIFEST = ROOT / "RELEASE_MANIFEST.sha256"
TEXT_SUFFIXES = {
    ".cff",
    ".csv",
    ".ipynb",
    ".json",
    ".lock",
    ".md",
    ".mjs",
    ".py",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}
TEXT_NAMES = {".gitignore", ".gitattributes", "LICENSE", "Makefile"}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def close(left: float, right: float, tolerance: float = 1e-10) -> bool:
    return math.isclose(float(left), float(right), rel_tol=tolerance, abs_tol=tolerance)


def verify_claims() -> dict[str, object]:
    metrics = pd.read_csv(TABLES / "forecast_metrics.csv")
    primary = metrics.query("split == 'test' and instrument == 'BNBUSDT'").copy()
    expected_models = {
        "class_prior",
        "queue_logit",
        "regularized_logit",
        "xgboost",
        "tcn",
    }
    require(set(primary["model"]) == expected_models, "Primary model ladder is incomplete")
    require(set(primary["observations"]) == {258_195}, "Primary test row count changed")
    xgb = primary.set_index("model").loc["xgboost"]
    prior = primary.set_index("model").loc["class_prior"]
    require(close(xgb.log_loss, 1.0083080024804094), "XGBoost log loss mismatch")
    require(close(prior.log_loss, 1.0367441338733345), "Prior log loss mismatch")
    require(close(xgb.rank_ic, 0.16229505582817522), "XGBoost rank IC mismatch")

    bootstrap = pd.read_csv(TABLES / "paired_bootstrap_comparisons.csv")
    versus_prior = bootstrap.query(
        "loss_model_a == 'xgboost' and loss_model_b == 'class_prior'"
    ).iloc[0]
    require(versus_prior.ci_95_upper < 0, "XGBoost/prior interval no longer excludes zero")
    tcn_comparison = bootstrap.query(
        "loss_model_a == 'tcn' and loss_model_b == 'xgboost'"
    ).iloc[0]
    require(tcn_comparison.ci_95_lower > 0, "TCN/XGBoost interval no longer excludes zero")

    taker = pd.read_csv(TABLES / "taker_sensitivity.csv")
    base_taker = taker.query(
        "instrument == 'BNBUSDT' and model == 'xgboost' and latency_ms == 100 "
        "and fee_bps_per_side == 0"
    ).iloc[0]
    require(int(base_taker.trades) == 586, "Base taker trade count mismatch")
    require(close(base_taker.mean_pnl_bps, 0.2146265329644228), "Base taker P&L mismatch")
    charged = taker.query(
        "instrument == 'BNBUSDT' and model == 'xgboost' and fee_bps_per_side >= 1"
    )
    require((charged["trades"] == 0).all(), "Charged taker scenarios should abstain")

    maker = pd.read_csv(TABLES / "market_maker_sensitivity.csv")
    positive = maker[maker["final_pnl_quote"] > 0]
    require(len(maker) == 90, "Maker stress grid must contain 90 cases")
    require(len(positive) == 10, "Maker positive-case count mismatch")
    require((positive["maker_fee_bps"] == -1.0).all(), "Positive maker cases require rebate")
    require((positive["queue_fraction"] == 0.0).all(), "Positive maker cases require zero queue ahead")

    quality = pd.read_csv(TABLES / "data_quality.csv")
    zero_columns = [
        "crossed_or_locked_quotes",
        "nonpositive_quote_sizes",
        "negative_feed_latency",
        "nonmonotone_event_times",
        "nonpositive_trades",
    ]
    for column in zero_columns:
        require(column in quality, f"Missing quality column: {column}")
        require((quality[column] == 0).all(), f"Nonzero data-quality failures in {column}")
    require(quality["feature_grid_quote_coverage"].min() >= 0.98, "Quote coverage fell below 98%")

    headline = json.loads((REPORTS / "headline_results.json").read_text(encoding="utf-8"))
    require(headline["primary_test_observations"] == 258_195, "Headline observation mismatch")
    require(close(headline["best_test_log_loss"], xgb.log_loss), "Headline loss mismatch")
    require(close(headline["best_test_rank_ic"], xgb.rank_ic), "Headline IC mismatch")
    require(
        close(headline["xgboost_taker_100ms_zero_fee_mean_pnl_bps"], base_taker.mean_pnl_bps),
        "Headline taker result mismatch",
    )
    return {
        "primary_test_observations": 258_195,
        "xgboost_log_loss": round(float(xgb.log_loss), 6),
        "xgboost_rank_ic": round(float(xgb.rank_ic), 6),
        "taker_trades": int(base_taker.trades),
        "maker_stress_cases": len(maker),
        "maker_positive_cases": len(positive),
        "minimum_quote_coverage": round(float(quality.feature_grid_quote_coverage.min()), 6),
    }


def verify_notebooks() -> dict[str, int]:
    notebooks = sorted((ROOT / "notebooks").glob("*.ipynb"))
    require(len(notebooks) == 3, "Expected three companion notebooks")
    errors = 0
    executed = 0
    for path in notebooks:
        notebook = nbformat.read(path, as_version=4)
        nbformat.validate(notebook)
        for cell in notebook.cells:
            if cell.cell_type == "code" and cell.get("execution_count") is not None:
                executed += 1
            errors += sum(
                output.get("output_type") == "error" for output in cell.get("outputs", [])
            )
    require(errors == 0, "Notebook error output found")
    require(executed > 0, "Notebooks contain no executed code cells")
    return {"notebooks": len(notebooks), "executed_code_cells": executed, "error_outputs": errors}


def verify_documents() -> dict[str, object]:
    expected_pdfs = {
        REPORTS / "capstone_report.pdf": 39,
        REPORTS / "executive_summary.pdf": 2,
    }
    pdf_pages: dict[str, int] = {}
    for path, expected_pages in expected_pdfs.items():
        reader = PdfReader(path)
        require(len(reader.pages) == expected_pages, f"Unexpected page count: {path.name}")
        author = (reader.metadata.author or "").lower()
        require("sajeev jayaparagasam" in author, f"Missing PDF author metadata: {path.name}")
        pdf_pages[path.name] = len(reader.pages)

    return {"pdf_pages": pdf_pages}


def verify_markdown_links() -> dict[str, int]:
    pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    checked = 0
    for markdown in ROOT.rglob("*.md"):
        for raw_target in pattern.findall(markdown.read_text(encoding="utf-8")):
            target = raw_target.strip("<>").split("#", 1)[0]
            if not target or re.match(r"^(?:https?://|mailto:)", target):
                continue
            checked += 1
            require((markdown.parent / target).resolve().exists(), f"Broken link in {markdown}: {raw_target}")
    return {"local_links_checked": checked}


def release_files() -> list[Path]:
    excluded_parts = {
        ".git",
        ".pytest_cache",
        "__pycache__",
        ".ipynb_checkpoints",
        "artifacts",
        "build",
        "dist",
    }
    excluded_names = {".coverage", "coverage.xml", MANIFEST.name}
    excluded_relative_files = {
        "presentation/capstone_presentation.pdf",
        "presentation/capstone_presentation.pptx",
    }
    excluded_prefixes = {
        "data/raw",
        "data/processed",
        "data/execution",
        "data/trades",
        "models",
    }
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or excluded_parts.intersection(path.parts):
            continue
        relative = path.relative_to(ROOT).as_posix()
        if relative in excluded_relative_files:
            continue
        if any(relative == prefix or relative.startswith(f"{prefix}/") for prefix in excluded_prefixes):
            continue
        if any(part.endswith(".egg-info") for part in path.parts):
            continue
        if path.name in excluded_names or path.name.endswith(".inspect.ndjson"):
            continue
        files.append(path)
    return sorted(files, key=lambda item: item.relative_to(ROOT).as_posix())


def digest(path: Path) -> str:
    hasher = hashlib.sha256()
    if path.suffix.lower() in TEXT_SUFFIXES or path.name in TEXT_NAMES:
        canonical = path.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")
        hasher.update(canonical.encode("utf-8"))
        return hasher.hexdigest()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def write_manifest() -> int:
    lines = [f"{digest(path)}  {path.relative_to(ROOT).as_posix()}" for path in release_files()]
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def verify_manifest() -> int:
    require(MANIFEST.exists(), "Release manifest is missing")
    declared: dict[str, str] = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        require(relative not in declared, f"Duplicate manifest path: {relative}")
        require(not Path(relative).is_absolute() and ".." not in Path(relative).parts, f"Unsafe manifest path: {relative}")
        declared[relative] = expected
    current = {path.relative_to(ROOT).as_posix(): path for path in release_files()}
    require(set(declared) == set(current), "Manifest file list does not match the public release")
    for relative, expected in declared.items():
        path = ROOT / relative
        require(path.is_file(), f"Manifest file is missing: {relative}")
        require(digest(path) == expected, f"SHA-256 mismatch: {relative}")
    return len(declared)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write-json", action="store_true")
    parser.add_argument("--write-manifest", action="store_true")
    parser.add_argument("--verify-manifest", action="store_true")
    args = parser.parse_args()

    result: dict[str, object] = {
        "status": "passed",
        "claims": verify_claims(),
        "notebooks": verify_notebooks(),
        "documents": verify_documents(),
        "markdown": verify_markdown_links(),
    }
    if args.write_json:
        destination = REPORTS / "release_verification.json"
        destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if args.write_manifest:
        result["manifest_entries"] = write_manifest()
    if args.verify_manifest:
        result["manifest_entries_verified"] = verify_manifest()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
