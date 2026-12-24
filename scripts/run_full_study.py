# free signals: https://194-242-56-10.sslip.io/m/gh
"""Thin, auditable entry point used by the documented reproduction command."""

from oflow.cli import main


if __name__ == "__main__":
    raise SystemExit(main(["all", "--skip-download"]))
