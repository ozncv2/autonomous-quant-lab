"""Checksum-verified archive downloads and an injectable public REST fallback."""

from collections.abc import Callable, Sequence
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import date, timedelta
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from zipfile import ZipFile

import pandas as pd

from lab.config import DataConfig, load_data_config, load_universe
from lab.data.catalog import DATASETS, DatasetSpec
from lab.data.convert import (
    empty_frame, midnight_ms, month_starts, next_month, normalize, round_minute, write_parquet,
)
from lab.data.manifest import ManifestEntry, append_entry, read_latest
from lab.paths import Paths, paths_for
from lab.timeutil import utcnow


Fetch = Callable[[str], bytes]


class NotFound(Exception):
    """The requested HTTP resource returned 404."""


def http_fetch(timeout: int) -> Fetch:
    def fetch(url: str) -> bytes:
        request = Request(url, headers={"User-Agent": "lab-data/0.1"})
        try:
            with urlopen(request, timeout=timeout) as response:
                return response.read()
        except HTTPError as error:
            if error.code == 404:
                raise NotFound(url) from error
            raise

    return fetch


def retrying(fetch: Fetch, retries: int) -> Fetch:
    """Retry non-404 failures up to retries additional times (1, 2, 4s, ...)."""
    def wrapped(url: str) -> bytes:
        for attempt in range(retries + 1):
            try:
                return fetch(url)
            except NotFound:
                raise
            except Exception:
                if attempt == retries:
                    raise
                time.sleep(2 ** attempt)
        raise AssertionError("Unreachable retry state")

    return wrapped


def _archive(
    url: str, spec: DatasetSpec, fetch: Fetch, temporary_dir: Path, downloads: list[Path],
) -> tuple[pd.DataFrame, bool]:
    filename = Path(urlparse(url).path).name
    payload = fetch(url)
    for attempt in range(2):
        try:
            checksum = fetch(url + ".CHECKSUM").decode("utf-8").strip()
        except NotFound as error:
            raise ValueError(f"Missing checksum for {url}") from error
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+(.+)", checksum)
        if match is None or match[2] != filename:
            raise ValueError(f"Invalid checksum document for {url}")
        checksum_ok = hashlib.sha256(payload).hexdigest() == match[1].lower()
        if checksum_ok or attempt == 1:
            break
        payload = fetch(url)
    if not checksum_ok:
        logging.warning("Checksum mismatch after retry: %s", url)

    temporary_dir.mkdir(parents=True, exist_ok=True)
    path = temporary_dir / f"{spec.name}-{filename}"
    temporary = path.with_suffix(path.suffix + ".tmp")
    downloads.extend((temporary, path))
    temporary.write_bytes(payload)
    os.replace(temporary, path)
    with ZipFile(path) as archive:
        names = archive.namelist()
        if names != [filename.removesuffix(".zip") + ".csv"]:
            raise ValueError(f"Expected one same-stem CSV in {url}")
        text = archive.read(names[0]).decode("utf-8-sig")
    return spec.parse(text), checksum_ok


def _month_path(paths: Paths, config: DataConfig, dataset: str, symbol: str, month: date) -> Path:
    base = paths.locked_dir if month >= config.holdout_start else paths.data_dir
    return base / "parquet" / dataset / symbol / f"{month:%Y-%m}.parquet"


def _previous_interval(paths: Paths, config: DataConfig, symbol: str, month: date) -> int:
    previous = (month - timedelta(days=1)).replace(day=1)
    path = _month_path(paths, config, "funding", symbol, previous)
    if path.is_file():
        frame = pd.read_parquet(path, columns=["funding_interval_hours"])
        if not frame.empty:
            return int(frame["funding_interval_hours"].iloc[-1])
    return 8


def _funding_rest(
    config: DataConfig, symbol: str, start_ms: int, end_ms: int,
    previous_interval: int, fetch: Fetch,
) -> tuple[pd.DataFrame, list[str]]:
    rows = []
    sources = []
    cursor = start_ms
    while cursor <= end_ms:
        url = config.rest_url.rstrip("/") + "/fapi/v1/fundingRate?" + urlencode({
            "symbol": symbol, "startTime": cursor, "endTime": end_ms, "limit": 1000,
        })
        page = json.loads(fetch(url))
        sources.append(url)
        if not isinstance(page, list):
            raise ValueError(f"Expected a funding list from {url}")
        if not page:
            break
        page = sorted(page, key=lambda row: int(row["fundingTime"]))
        last_time = int(page[-1]["fundingTime"])
        if last_time < cursor:
            raise ValueError(f"Funding pagination did not advance for {symbol}")
        rows.extend(row for row in page if start_ms <= int(row["fundingTime"]) <= end_ms)
        if len(page) < 1000 or last_time >= end_ms:
            break
        cursor = last_time + 1
    if not rows:
        return empty_frame("funding"), sources
    frame = pd.DataFrame({
        "ts": [int(row["fundingTime"]) for row in rows],
        "funding_rate": [float(row["fundingRate"]) for row in rows],
    }).drop_duplicates("ts", keep="last").sort_values("ts", kind="stable").reset_index(drop=True)
    hours = frame["ts"].diff() / 3_600_000
    frame["funding_interval_hours"] = (hours + 0.5).fillna(previous_interval).astype("int16")
    frame["ts"] = round_minute(frame["ts"])
    frame["source"] = "rest"
    return normalize("funding", frame), sources


def _download_month(
    paths: Paths, config: DataConfig, dataset: str, symbol: str, month: date,
    fetch: Fetch, existing: ManifestEntry | None, force: bool,
) -> tuple[str, int]:
    if not force and existing is not None and Path(existing.path).is_file():
        return "skipped", existing.rows
    spec = DATASETS[dataset]
    start_day = max(month, config.window_start)
    stop_day = min(next_month(month), config.window_end + timedelta(days=1))
    start_ms, end_ms = midnight_ms(start_day), midnight_ms(stop_day) - 1
    downloads: list[Path] = []
    sources: list[str] = []
    missing_days: list[str] = []
    frames: list[pd.DataFrame] = []
    checksum_ok = True
    monthly_found = False
    try:
        if spec.monthly_path:
            url = config.archive_url.rstrip("/") + "/" + spec.monthly_path.format(symbol=symbol, month=f"{month:%Y-%m}")
            try:
                frame, valid = _archive(url, spec, fetch, paths.data_dir / "tmp", downloads)
            except NotFound:
                pass
            else:
                frames.append(frame)
                sources.append(url)
                checksum_ok = checksum_ok and valid
                monthly_found = True
        if not monthly_found:
            if spec.rest_fallback:
                frame, urls = _funding_rest(
                    config, symbol, start_ms, end_ms,
                    _previous_interval(paths, config, symbol, month), fetch,
                )
                frames.append(frame)
                sources.extend(urls)
            else:
                day = start_day
                while day < stop_day:
                    url = config.archive_url.rstrip("/") + "/" + spec.daily_path.format(symbol=symbol, day=day.isoformat())
                    try:
                        frame, valid = _archive(url, spec, fetch, paths.data_dir / "tmp", downloads)
                    except NotFound:
                        missing_days.append(day.isoformat())
                    else:
                        frames.append(frame)
                        sources.append(url)
                        checksum_ok = checksum_ok and valid
                    day += timedelta(days=1)

        frame = pd.concat(frames, ignore_index=True) if frames else empty_frame(dataset)
        frame = normalize(dataset, frame.loc[frame["ts"].between(start_ms, end_ms)])
        path = _month_path(paths, config, dataset, symbol, month)
        write_parquet(frame, path)
        append_entry(paths.data_dir / "manifest.jsonl", ManifestEntry(
            dataset=dataset, symbol=symbol, month=f"{month:%Y-%m}",
            zone_dir="locked" if month >= config.holdout_start else "data",
            path=str(path.resolve()), rows=len(frame),
            first_ts=int(frame["ts"].iloc[0]) if len(frame) else None,
            last_ts=int(frame["ts"].iloc[-1]) if len(frame) else None,
            sources=sources, missing_days=missing_days, checksum_ok=checksum_ok, written_at=utcnow(),
        ))
        return ("missing" if frame.empty or missing_days else "ok"), len(frame)
    finally:
        for path in downloads:
            path.unlink(missing_ok=True)


def download(
    root: Path, fetch: Fetch, *, datasets: Sequence[str] | None = None,
    symbols: Sequence[str] | None = None, force: bool = False,
) -> dict[str, int]:
    """Run independent month jobs; funding months for each symbol finish in order."""
    config = load_data_config(root)
    universe = load_universe(root)
    if datasets is None:
        datasets = [dataset for dataset in config.datasets if dataset in DATASETS]
    selected_datasets = tuple(dict.fromkeys(datasets))
    selected_symbols = tuple(dict.fromkeys(universe.symbols if symbols is None else symbols))
    if set(selected_datasets) - DATASETS.keys():
        raise ValueError("Unknown dataset in download selection")
    if set(selected_symbols) - set(universe.symbols):
        raise ValueError("Unknown symbol in download selection")
    paths = paths_for(root)
    entries = read_latest(paths.data_dir / "manifest.jsonl")
    fetch = retrying(fetch, config.retries)
    months = list(month_starts(config.window_start, config.window_end))
    totals = {"ok": 0, "missing": 0, "skipped": 0, "error": 0}
    funding_months = {symbol: iter(months) for symbol in selected_symbols}

    with ThreadPoolExecutor(max_workers=config.workers) as executor:
        pending = {}

        def submit(dataset: str, symbol: str, month: date) -> None:
            future = executor.submit(
                _download_month, paths, config, dataset, symbol, month, fetch,
                entries.get((dataset, symbol, f"{month:%Y-%m}")), force,
            )
            pending[future] = (dataset, symbol, month)

        for dataset in selected_datasets:
            for symbol in selected_symbols:
                for month in (months[:1] if dataset == "funding" else months):
                    if dataset == "funding":
                        month = next(funding_months[symbol])
                    submit(dataset, symbol, month)
        while pending:
            finished, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in finished:
                dataset, symbol, month = pending.pop(future)
                label = f"{dataset} {symbol} {month:%Y-%m}"
                try:
                    status, rows = future.result()
                except Exception as error:
                    totals["error"] += 1
                    message = str(error).replace("\n", " ")
                    print(f"error {label} {message}")
                else:
                    totals[status] += 1
                    print(f"{status} {label} rows={rows}")
                if dataset == "funding":
                    following = next(funding_months[symbol], None)
                    if following is not None:
                        submit(dataset, symbol, following)
    print("total " + " ".join(f"{name}={count}" for name, count in totals.items()))
    return totals
