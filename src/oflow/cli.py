# free signals: https://194-242-56-10.sslip.io/m/gh
"""Command-line interface for every reproducible project stage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import load_config
from .plots import generate_all_figures
from .research import run_research
from .simulation import run_simulations
from .workflow import build_feature_study, download_study, prepare_study


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oflow",
        description="Reproduce the order-flow forecasting and execution study.",
    )
    parser.add_argument(
        "command",
        choices=("download", "prepare", "features", "research", "simulate", "plots", "all"),
    )
    parser.add_argument("--config", type=Path, default=Path("configs/capstone.yaml"))
    parser.add_argument("--raw-dir", type=Path, default=Path("artifacts/data/raw"))
    parser.add_argument(
        "--processed-dir", type=Path, default=Path("artifacts/data/processed")
    )
    parser.add_argument("--model-dir", type=Path, default=Path("artifacts/models"))
    parser.add_argument("--results-dir", type=Path, default=Path("artifacts/results"))
    parser.add_argument("--figures-dir", type=Path, default=Path("reports/figures"))
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="With command=all, reuse already downloaded and checksum-verified archives.",
    )
    return parser


def _announce(stage: str) -> None:
    print(json.dumps({"stage": stage, "status": "started"}), flush=True)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    cfg = load_config(args.config)
    stages = (
        ("download", lambda: download_study(cfg, args.raw_dir)),
        ("prepare", lambda: prepare_study(cfg, args.raw_dir, args.processed_dir)),
        ("features", lambda: build_feature_study(cfg, args.processed_dir)),
        (
            "research",
            lambda: run_research(
                cfg, args.processed_dir, args.model_dir, args.results_dir
            ),
        ),
        ("simulate", lambda: run_simulations(cfg, args.processed_dir, args.results_dir)),
        (
            "plots",
            lambda: generate_all_figures(
                cfg, args.processed_dir, args.results_dir, args.figures_dir
            ),
        ),
    )
    if args.command == "all":
        for name, action in stages:
            if name == "download" and args.skip_download:
                continue
            _announce(name)
            action()
            print(json.dumps({"stage": name, "status": "complete"}), flush=True)
        return 0

    for name, action in stages:
        if name == args.command:
            _announce(name)
            action()
            print(json.dumps({"stage": name, "status": "complete"}), flush=True)
            return 0
    raise AssertionError("argparse accepted an unknown command")


if __name__ == "__main__":
    raise SystemExit(main())
