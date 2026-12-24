# free signals: https://194-242-56-10.sslip.io/m/gh
"""Acquisition and causal aggregation of public Binance USD-M futures data."""

from __future__ import annotations

import hashlib
import json
import shutil
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Iterator

import numpy as np
import pandas as pd

BASE_URL = "https://data.binance.vision/data/futures/um/daily"
QUOTE_COLUMNS = [
    "update_id",
    "best_bid_price",
    "best_bid_qty",
    "best_ask_price",
    "best_ask_qty",
    "transaction_time",
    "event_time",
]
TRADE_COLUMNS = [
    "agg_trade_id",
    "price",
    "quantity",
    "first_trade_id",
    "last_trade_id",
    "transact_time",
    "is_buyer_maker",
]


@dataclass
class DataQualityReport:
    symbol: str
    date: str
    quote_rows_read: int = 0
    quote_rows_valid: int = 0
    crossed_or_locked_quotes: int = 0
    nonpositive_quote_sizes: int = 0
    negative_feed_latency: int = 0
    nonmonotone_event_times: int = 0
    trade_rows_read: int = 0
    trade_rows_valid: int = 0
    nonpositive_trades: int = 0
    feature_grid_rows: int = 0
    feature_grid_quote_coverage: float = 0.0
    execution_grid_rows: int = 0


def archive_name(symbol: str, kind: str, date: str) -> str:
    return f"{symbol}-{kind}-{date}.zip"


def archive_url(symbol: str, kind: str, date: str) -> str:
    name = archive_name(symbol, kind, date)
    return f"{BASE_URL}/{kind}/{symbol}/{name}"


def sha256(path: str | Path, chunk_size: int = 2**20) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        while chunk := stream.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksum(path: str | Path) -> str:
    """Verify an archive against Binance's adjacent CHECKSUM file."""
    archive = Path(path)
    checksum_path = archive.with_name(f"{archive.name}.CHECKSUM")
    if not checksum_path.exists():
        raise FileNotFoundError(f"Missing checksum: {checksum_path}")
    expected = checksum_path.read_text(encoding="utf-8").strip().split()[0].lower()
    observed = sha256(archive)
    if expected != observed:
        raise ValueError(
            f"Checksum mismatch for {archive.name}: expected {expected}, got {observed}"
        )
    return observed


def _download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "oflow-capstone/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response, temporary.open(
        "wb"
    ) as output:
        shutil.copyfileobj(response, output, length=2**20)
    temporary.replace(destination)


def download_archives(
    raw_dir: str | Path,
    symbols_and_dates: dict[str, Iterable[str]],
    kinds: Iterable[str] = ("bookTicker", "aggTrades", "bookDepth"),
    overwrite: bool = False,
) -> list[Path]:
    """Download official archives and fail closed on checksum disagreement."""
    root = Path(raw_dir)
    downloaded: list[Path] = []
    for symbol, dates in symbols_and_dates.items():
        for date in dates:
            for kind in kinds:
                name = archive_name(symbol, kind, date)
                archive = root / name
                checksum = root / f"{name}.CHECKSUM"
                url = archive_url(symbol, kind, date)
                if overwrite or not archive.exists():
                    _download(url, archive)
                if overwrite or not checksum.exists():
                    _download(f"{url}.CHECKSUM", checksum)
                verify_checksum(archive)
                downloaded.append(archive)
    return downloaded


def _single_member(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        members = [name for name in archive.namelist() if not name.endswith("/")]
    if len(members) != 1:
        raise ValueError(f"Expected one CSV in {path.name}, found {members}")
    return members[0]


def _csv_chunks(
    path: Path,
    usecols: list[str],
    chunksize: int = 750_000,
) -> Iterator[pd.DataFrame]:
    member = _single_member(path)
    with zipfile.ZipFile(path) as archive, archive.open(member) as stream:
        yield from pd.read_csv(stream, usecols=usecols, chunksize=chunksize)


def _ofi(
    frame: pd.DataFrame, previous: tuple[float, float, float, float] | None
) -> np.ndarray:
    bid = frame["best_bid_price"].to_numpy(dtype=np.float64)
    bid_qty = frame["best_bid_qty"].to_numpy(dtype=np.float64)
    ask = frame["best_ask_price"].to_numpy(dtype=np.float64)
    ask_qty = frame["best_ask_qty"].to_numpy(dtype=np.float64)
    prev_bid = np.empty_like(bid)
    prev_bid_qty = np.empty_like(bid_qty)
    prev_ask = np.empty_like(ask)
    prev_ask_qty = np.empty_like(ask_qty)
    prev_bid[1:], prev_bid_qty[1:] = bid[:-1], bid_qty[:-1]
    prev_ask[1:], prev_ask_qty[1:] = ask[:-1], ask_qty[:-1]
    if previous is None:
        prev_bid[0], prev_bid_qty[0], prev_ask[0], prev_ask_qty[0] = (
            bid[0],
            bid_qty[0],
            ask[0],
            ask_qty[0],
        )
    else:
        prev_bid[0], prev_bid_qty[0], prev_ask[0], prev_ask_qty[0] = previous

    bid_component = np.where(
        bid > prev_bid,
        bid_qty,
        np.where(bid == prev_bid, bid_qty - prev_bid_qty, -prev_bid_qty),
    )
    ask_component = np.where(
        ask < prev_ask,
        ask_qty,
        np.where(ask == prev_ask, ask_qty - prev_ask_qty, -prev_ask_qty),
    )
    return bid_component - ask_component


def _aggregate_quote_chunk(
    frame: pd.DataFrame,
    grid_ms: int,
    previous: tuple[float, float, float, float] | None,
    include_flow: bool,
) -> pd.DataFrame:
    decision_time = (frame["event_time"].to_numpy(np.int64) // grid_ms + 1) * grid_ms
    latency = frame["event_time"].to_numpy(np.int64) - frame[
        "transaction_time"
    ].to_numpy(np.int64)
    working = pd.DataFrame(
        {
            "decision_time_ms": decision_time,
            "bid_px": frame["best_bid_price"].to_numpy(np.float64),
            "bid_qty": frame["best_bid_qty"].to_numpy(np.float64),
            "ask_px": frame["best_ask_price"].to_numpy(np.float64),
            "ask_qty": frame["best_ask_qty"].to_numpy(np.float64),
            "event_time_last": frame["event_time"].to_numpy(np.int64),
            "feed_latency_sum": np.maximum(latency, 0).astype(np.float64),
            "feed_latency_max": np.maximum(latency, 0).astype(np.float64),
        }
    )
    if include_flow:
        working["ofi"] = _ofi(frame, previous)
        working["bid_revisions"] = frame["best_bid_price"].diff().ne(0).astype(int)
        working["ask_revisions"] = frame["best_ask_price"].diff().ne(0).astype(int)
        if previous is None:
            # The first observation in a file establishes state; it is not a
            # revision relative to an unobserved quote.
            working.loc[working.index[0], ["bid_revisions", "ask_revisions"]] = 0
        else:
            working.loc[working.index[0], "bid_revisions"] = int(
                frame.iloc[0]["best_bid_price"] != previous[0]
            )
            working.loc[working.index[0], "ask_revisions"] = int(
                frame.iloc[0]["best_ask_price"] != previous[2]
            )
    else:
        working["ofi"] = 0.0
        working["bid_revisions"] = 0
        working["ask_revisions"] = 0

    grouped = working.groupby("decision_time_ms", sort=False).agg(
        bid_px_first=("bid_px", "first"),
        bid_px=("bid_px", "last"),
        bid_qty=("bid_qty", "last"),
        ask_px_first=("ask_px", "first"),
        ask_px=("ask_px", "last"),
        ask_qty=("ask_qty", "last"),
        event_time_last=("event_time_last", "last"),
        quote_updates=("event_time_last", "size"),
        feed_latency_sum=("feed_latency_sum", "sum"),
        feed_latency_max=("feed_latency_max", "max"),
        ofi=("ofi", "sum"),
        bid_revisions=("bid_revisions", "sum"),
        ask_revisions=("ask_revisions", "sum"),
    )
    return grouped


def _combine_quote_parts(parts: list[pd.DataFrame], grid_ms: int, date: str) -> pd.DataFrame:
    compact = pd.concat(parts).sort_index(kind="stable")
    combined = compact.groupby(level=0, sort=True).agg(
        bid_px_first=("bid_px_first", "first"),
        bid_px=("bid_px", "last"),
        bid_qty=("bid_qty", "last"),
        ask_px_first=("ask_px_first", "first"),
        ask_px=("ask_px", "last"),
        ask_qty=("ask_qty", "last"),
        event_time_last=("event_time_last", "last"),
        quote_updates=("quote_updates", "sum"),
        feed_latency_sum=("feed_latency_sum", "sum"),
        feed_latency_max=("feed_latency_max", "max"),
        ofi=("ofi", "sum"),
        bid_revisions=("bid_revisions", "sum"),
        ask_revisions=("ask_revisions", "sum"),
    )
    combined["feed_latency_mean"] = combined["feed_latency_sum"] / combined[
        "quote_updates"
    ].clip(lower=1)
    combined["bid_close_change"] = combined["bid_px"] - combined["bid_px_first"]
    combined["ask_close_change"] = combined["ask_px"] - combined["ask_px_first"]

    start = int(pd.Timestamp(date, tz="UTC").timestamp() * 1000)
    end = start + 86_400_000
    grid = np.arange(start + grid_ms, end + 1, grid_ms, dtype=np.int64)
    output = combined.reindex(grid)
    state_columns = [
        "bid_px",
        "bid_qty",
        "ask_px",
        "ask_qty",
        "event_time_last",
        "feed_latency_mean",
        "feed_latency_max",
    ]
    output[state_columns] = output[state_columns].ffill()
    zero_columns = [
        "quote_updates",
        "ofi",
        "bid_revisions",
        "ask_revisions",
        "bid_close_change",
        "ask_close_change",
    ]
    output[zero_columns] = output[zero_columns].fillna(0.0)
    output = output.dropna(subset=["bid_px", "ask_px"]).copy()
    output.index.name = "decision_time_ms"
    output["quote_age_ms"] = output.index.to_numpy(np.int64) - output[
        "event_time_last"
    ].to_numpy(np.int64)
    output["timestamp"] = pd.to_datetime(output.index, unit="ms", utc=True)
    return output.drop(columns=["feed_latency_sum", "bid_px_first", "ask_px_first"])


def aggregate_quotes(
    path: str | Path,
    date: str,
    feature_grid_ms: int = 1000,
    execution_grid_ms: int | None = None,
    report: DataQualityReport | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Aggregate best-quote events causally to feature and optional execution grids."""
    archive = Path(path)
    feature_parts: list[pd.DataFrame] = []
    execution_parts: list[pd.DataFrame] = []
    previous: tuple[float, float, float, float] | None = None
    previous_event_time: int | None = None

    for frame in _csv_chunks(archive, QUOTE_COLUMNS):
        if report is not None:
            report.quote_rows_read += len(frame)
        numeric = QUOTE_COLUMNS[:-2] + ["transaction_time", "event_time"]
        for column in numeric:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = frame.dropna(subset=QUOTE_COLUMNS)
        # Diagnose ordering before sorting for deterministic aggregation.  This
        # makes the quality report meaningful instead of mechanically zero.
        original_event_times = frame["event_time"].to_numpy(np.int64)
        if report is not None and len(original_event_times):
            if previous_event_time is not None:
                report.nonmonotone_event_times += int(
                    original_event_times[0] < previous_event_time
                )
            report.nonmonotone_event_times += int(
                np.sum(np.diff(original_event_times) < 0)
            )
        frame = frame.sort_values(["event_time", "update_id"], kind="stable")
        crossed = frame["best_ask_price"] <= frame["best_bid_price"]
        bad_size = (frame["best_bid_qty"] <= 0) | (frame["best_ask_qty"] <= 0)
        negative_latency = frame["event_time"] < frame["transaction_time"]
        if report is not None:
            report.crossed_or_locked_quotes += int(crossed.sum())
            report.nonpositive_quote_sizes += int(bad_size.sum())
            report.negative_feed_latency += int(negative_latency.sum())
        frame = frame.loc[~crossed & ~bad_size].copy()
        if frame.empty:
            continue
        if report is not None:
            report.quote_rows_valid += len(frame)
        feature_parts.append(
            _aggregate_quote_chunk(frame, feature_grid_ms, previous, include_flow=True)
        )
        if execution_grid_ms is not None:
            execution_parts.append(
                _aggregate_quote_chunk(
                    frame, execution_grid_ms, previous, include_flow=False
                )
            )
        last = frame.iloc[-1]
        previous = (
            float(last["best_bid_price"]),
            float(last["best_bid_qty"]),
            float(last["best_ask_price"]),
            float(last["best_ask_qty"]),
        )
        # Track the final event in the archive's observed order for the next
        # chunk's ordering diagnostic, independently of the sorted working copy.
        previous_event_time = int(original_event_times[-1])

    if not feature_parts:
        raise ValueError(f"No valid quotes in {archive}")
    feature = _combine_quote_parts(feature_parts, feature_grid_ms, date)
    execution = (
        _combine_quote_parts(execution_parts, execution_grid_ms, date)
        if execution_grid_ms is not None
        else None
    )
    if report is not None:
        report.feature_grid_rows = len(feature)
        report.feature_grid_quote_coverage = float(
            (feature["quote_updates"] > 0).mean()
        )
        report.execution_grid_rows = 0 if execution is None else len(execution)
    return feature, execution


def aggregate_trades(
    path: str | Path,
    grid_ms: int = 1000,
    report: DataQualityReport | None = None,
    keep_events: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Aggregate aggressive trade flow to a causal decision grid."""
    parts: list[pd.DataFrame] = []
    event_parts: list[pd.DataFrame] = []
    for frame in _csv_chunks(Path(path), TRADE_COLUMNS):
        if report is not None:
            report.trade_rows_read += len(frame)
        for column in ["price", "quantity", "transact_time"]:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if frame["is_buyer_maker"].dtype != bool:
            frame["is_buyer_maker"] = (
                frame["is_buyer_maker"].astype(str).str.lower().map({"true": True, "false": False})
            )
        frame = frame.dropna(
            subset=["price", "quantity", "transact_time", "is_buyer_maker"]
        )
        invalid = (frame["price"] <= 0) | (frame["quantity"] <= 0)
        if report is not None:
            report.nonpositive_trades += int(invalid.sum())
        frame = frame.loc[~invalid].copy()
        if report is not None:
            report.trade_rows_valid += len(frame)
        if frame.empty:
            continue
        frame["signed_quantity"] = np.where(
            frame["is_buyer_maker"], -frame["quantity"], frame["quantity"]
        )
        frame["buy_quantity"] = np.where(
            frame["is_buyer_maker"], 0.0, frame["quantity"]
        )
        frame["sell_quantity"] = np.where(
            frame["is_buyer_maker"], frame["quantity"], 0.0
        )
        frame["notional"] = frame["price"] * frame["quantity"]
        frame["decision_time_ms"] = (
            frame["transact_time"].to_numpy(np.int64) // grid_ms + 1
        ) * grid_ms
        grouped = frame.groupby("decision_time_ms", sort=False).agg(
            trade_count=("agg_trade_id", "size"),
            trade_quantity=("quantity", "sum"),
            signed_trade_quantity=("signed_quantity", "sum"),
            buy_quantity=("buy_quantity", "sum"),
            sell_quantity=("sell_quantity", "sum"),
            trade_notional=("notional", "sum"),
            last_trade_price=("price", "last"),
        )
        parts.append(grouped)
        if keep_events:
            event_parts.append(
                frame[
                    [
                        "transact_time",
                        "price",
                        "quantity",
                        "is_buyer_maker",
                        "agg_trade_id",
                    ]
                ].copy()
            )
    compact = pd.concat(parts).sort_index(kind="stable")
    combined = compact.groupby(level=0, sort=True).agg(
        trade_count=("trade_count", "sum"),
        trade_quantity=("trade_quantity", "sum"),
        signed_trade_quantity=("signed_trade_quantity", "sum"),
        buy_quantity=("buy_quantity", "sum"),
        sell_quantity=("sell_quantity", "sum"),
        trade_notional=("trade_notional", "sum"),
        last_trade_price=("last_trade_price", "last"),
    )
    combined["trade_vwap"] = combined["trade_notional"] / combined[
        "trade_quantity"
    ].clip(lower=np.finfo(float).eps)
    events = None
    if keep_events:
        events = pd.concat(event_parts, ignore_index=True).sort_values(
            ["transact_time", "agg_trade_id"], kind="stable"
        )
    return combined, events


def aggregate_depth(path: str | Path, grid_ms: int = 1000) -> pd.DataFrame:
    """Convert slow +/- percentage depth snapshots into causal context features."""
    archive = Path(path)
    member = _single_member(archive)
    with zipfile.ZipFile(archive) as zipped, zipped.open(member) as stream:
        frame = pd.read_csv(stream)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
    for column in ["percentage", "depth", "notional"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna().sort_values("timestamp", kind="stable")
    frame["percentage"] = frame["percentage"].astype(int)
    depth = frame.pivot_table(
        index="timestamp", columns="percentage", values="depth", aggfunc="last"
    )
    # Pandas 3 preserves the input timestamp's second resolution.  Casting a
    # DatetimeIndex directly to int64 therefore no longer guarantees
    # nanoseconds.  Convert explicitly to datetime64[ms] so the epoch unit is
    # stable across supported pandas versions.
    time_ms = depth.index.to_numpy(dtype="datetime64[ms]").astype(np.int64)
    depth.index = (time_ms // grid_ms + 1) * grid_ms
    depth.index.name = "decision_time_ms"
    output = pd.DataFrame(index=depth.index)
    for band in (1, 2, 5):
        if -band in depth.columns and band in depth.columns:
            bid = depth[-band].to_numpy(np.float64)
            ask = depth[band].to_numpy(np.float64)
            total = bid + ask
            output[f"depth_imbalance_{band}pct"] = (bid - ask) / np.maximum(total, 1e-12)
            output[f"log_depth_total_{band}pct"] = np.log1p(total)
    return output.groupby(level=0).last().sort_index()


def prepare_day(
    raw_dir: str | Path,
    processed_dir: str | Path,
    symbol: str,
    date: str,
    feature_grid_ms: int = 1000,
    execution_grid_ms: int = 100,
    include_execution: bool = False,
) -> DataQualityReport:
    """Build one causal research day and optional high-resolution execution tape."""
    raw = Path(raw_dir)
    output = Path(processed_dir)
    output.mkdir(parents=True, exist_ok=True)
    report = DataQualityReport(symbol=symbol, date=date)
    quote_file = raw / archive_name(symbol, "bookTicker", date)
    trade_file = raw / archive_name(symbol, "aggTrades", date)
    depth_file = raw / archive_name(symbol, "bookDepth", date)
    for archive in (quote_file, trade_file, depth_file):
        verify_checksum(archive)

    quotes, execution = aggregate_quotes(
        quote_file,
        date=date,
        feature_grid_ms=feature_grid_ms,
        execution_grid_ms=execution_grid_ms if include_execution else None,
        report=report,
    )
    trades, trade_events = aggregate_trades(
        trade_file,
        grid_ms=feature_grid_ms,
        report=report,
        keep_events=include_execution,
    )
    depth = aggregate_depth(depth_file, grid_ms=feature_grid_ms)

    research = quotes.join(trades, how="left")
    flow_columns = [
        "trade_count",
        "trade_quantity",
        "signed_trade_quantity",
        "buy_quantity",
        "sell_quantity",
        "trade_notional",
    ]
    research[flow_columns] = research[flow_columns].fillna(0.0)
    research = research.join(depth, how="left")
    depth_columns = [column for column in research if "depth_" in column]
    research[depth_columns] = research[depth_columns].ffill()
    research["symbol"] = symbol
    research["date"] = date
    research.to_parquet(output / f"research-{symbol}-{date}.parquet", index=True)

    if include_execution and execution is not None and trade_events is not None:
        execution[["bid_px", "bid_qty", "ask_px", "ask_qty", "timestamp"]].to_parquet(
            output / f"execution-{symbol}-{date}.parquet", index=True
        )
        trade_events.to_parquet(output / f"trades-{symbol}-{date}.parquet", index=False)

    quality_dir = output / "quality"
    quality_dir.mkdir(exist_ok=True)
    (quality_dir / f"{symbol}-{date}.json").write_text(
        json.dumps(asdict(report), indent=2), encoding="utf-8"
    )
    return report
