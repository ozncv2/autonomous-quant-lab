"""Import Hyblock tables directly from the archive zips."""

from collections import Counter, defaultdict
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import ExitStack
from dataclasses import dataclass, replace
from datetime import date, timedelta
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import pandas as pd

from lab.config import DataConfig, load_data_config
from lab.data.catalog import HYBLOCK_DATASETS
from lab.data.convert import SCHEMAS, midnight_ms, next_month, write_parquet
from lab.data.hyblock_schema import HYBLOCK_ENDPOINTS, HyblockSpec
from lab.data.manifest import ManifestEntry, append_entry, read_latest
from lab.paths import Paths, paths_for
from lab.timeutil import utcnow


DAY_MS = 86_400_000
EPOCH_DAY = date(1970, 1, 1)
# The bundled archive planners request at most 1,000 consecutive minutes per task.
_SERIES_SPAN_SECONDS = 999 * 60
# Pandas 3.1 made round-trip float parsing the default.
_CSV_FLOAT_OPTIONS = {"float_precision": "round_trip"} if pd.__version__.startswith("3.0.") else {}


@dataclass(frozen=True, slots=True)
class ArchiveMember:
    zip_path: Path
    info: ZipInfo
    start: int  # UTC seconds
    months: tuple[date, ...]
    last: int  # Observed final second when the boundary was inspected, task start otherwise.

    @property
    def source(self) -> str:
        return f"{self.zip_path.name}!/{self.info.filename.rsplit('/', 1)[0]}"


Stream = tuple[str, str, str, str]  # endpoint, coin, exchange, variant
ArchiveIndex = dict[tuple[str, str, str, str, date], list[ArchiveMember]]


def archive_dir(root: Path, config: DataConfig) -> Path:
    if not config.hyblock_dir:
        raise ValueError("Hyblock requires [hyblock] source_dir")
    return (root / config.hyblock_dir).resolve()


def index_archive(source: Path, coins: dict[str, str]) -> ArchiveIndex:
    index: ArchiveIndex = defaultdict(list)
    archives = sorted(source.glob("*.zip"))
    if not archives:
        raise FileNotFoundError(f"No Hyblock zips in {source}")
    for path in archives:
        with ZipFile(path) as archive:
            for info in archive.infolist():
                parts = info.filename.split("/")
                if "tablolar" not in parts or not parts[-1].endswith(".csv.gz"):
                    continue
                if len(parts) != 9 or parts[0] != "hyblock_veri_arsivi" or parts[2] != "tablolar":
                    raise ValueError(f"Invalid Hyblock table path: {path.name}!/{info.filename}")
                endpoint, coin, exchange, variant, month, name = parts[3:]
                spec = HYBLOCK_ENDPOINTS.get(endpoint)
                if spec is None:
                    raise ValueError(f"Unknown Hyblock endpoint: {endpoint} in {info.filename}")
                if coin not in coins:
                    raise ValueError(f"Unmapped Hyblock coin: {coin} in {info.filename}")
                try:
                    day = date.fromisoformat(month + "-01")
                    start = int(name.split("_", 1)[0])
                    following = midnight_ms(next_month(day)) // 1000
                    if not midnight_ms(day) <= start * 1000 < following * 1000:
                        raise ValueError
                except ValueError as error:
                    raise ValueError(f"Invalid Hyblock member month or timestamp: {info.filename}") from error
                member = ArchiveMember(path, info, start, (day,), start)
                if not spec.snapshot and start + _SERIES_SPAN_SECONDS >= following:
                    # The member's folder is the task start month. A tail can belong to the next partition.
                    times = read_table(archive, member, spec)[spec.time_column]
                    if not times.empty and int(times.min()) * 1000 < midnight_ms(day):
                        raise ValueError(f"Hyblock row before its member month: {info.filename}")
                    spill = sorted({(EPOCH_DAY + timedelta(days=int(ts) // 86_400)).replace(day=1)
                                    for ts in times[times >= following]})
                    if not times.empty:
                        member = replace(member, months=(day, *spill), last=int(times.max()))
                for partition in member.months:
                    index[endpoint, coin, exchange, variant, partition].append(member)
    for members in index.values():
        members.sort(key=lambda member: (member.info.filename, member.zip_path.name))
    return index


def read_table(archive: ZipFile, member: ArchiveMember, spec: HyblockSpec) -> pd.DataFrame:
    try:
        dtypes = spec.csv_dtypes
        frame = pd.read_csv(BytesIO(gzip.decompress(archive.read(member.info))), dtype=dtypes,
                            keep_default_na=False, na_values=[""], **_CSV_FLOAT_OPTIONS)
        if tuple(frame.columns) != tuple(dtypes) or not isinstance(frame.index, pd.RangeIndex):
            raise ValueError(f"Expected CSV columns {list(dtypes)}, got {list(frame.columns)}")
        return frame
    except (OSError, ValueError, EOFError) as error:
        raise ValueError(f"{member.zip_path.name}!/{member.info.filename}: {error}") from error


def _concat(frames: list[pd.DataFrame]) -> pd.DataFrame:
    columns = {column for frame in frames for column in frame.select_dtypes(include="category")}
    for column in columns:
        # An all-empty column has categories of another dtype; align values and dtype or concat drops the category.
        categories = pd.Index(sorted({str(value) for frame in frames
                                      for value in frame[column].astype("category").cat.categories}), dtype="string")
        for frame in frames:
            frame[column] = frame[column].astype("category").cat.set_categories(categories)
    return pd.concat(frames, ignore_index=True)


def read_stream(
    archives: dict[Path, ZipFile], members: list[ArchiveMember], spec: HyblockSpec, month: date,
) -> tuple[pd.DataFrame, int, int, int]:
    """Return the surviving CSV rows and counts of empty snapshots and replaced rows/nulls."""
    seen = set()
    frames = []
    empty_snapshots = replaced_rows = replaced_nulls = 0
    lower, upper = midnight_ms(month) // 1000, midnight_ms(next_month(month)) // 1000
    category_columns = {src: "category" for src, (_, dtype) in spec.columns.items() if dtype == "string"}
    for member in reversed(members):
        frame = read_table(archives[member.zip_path], member, spec)
        if frame.empty:
            if spec.snapshot and member.start not in seen:
                empty_snapshots += 1
                seen.add(member.start)
            continue
        if len(member.months) > 1:
            frame = frame.loc[frame[spec.time_column].between(lower, upper - 1)]
            if frame.empty:
                continue
        times = set(frame[spec.time_column].unique())
        if min(times) < lower or max(times) >= upper:
            raise ValueError(f"Hyblock row outside the indexed month range: {member.info.filename}")
        if repeated := seen.intersection(times):
            remove = frame[spec.time_column].isin(repeated)
            replaced_rows += int(remove.sum())
            replaced_nulls += int(frame.loc[remove, list(spec.columns)].isna().sum().sum())
            frame = frame.loc[~remove]
        seen.update(times)
        if not frame.empty:
            frames.append(frame.astype(category_columns))
    if not frames:
        empty = {column: pd.Series(dtype=dtype) for column, dtype in spec.csv_dtypes.items()}
        return pd.DataFrame(empty).astype(category_columns), empty_snapshots, replaced_rows, replaced_nulls
    return _concat(frames[::-1]), empty_snapshots, replaced_rows, replaced_nulls


def _import_month(
    paths: Paths, config: DataConfig, endpoint: str, symbol: str, month: date,
    streams: dict[tuple[str, str], list[ArchiveMember]], existing: ManifestEntry | None, force: bool,
) -> tuple[ManifestEntry, bool]:
    spec = HYBLOCK_ENDPOINTS[endpoint]
    members = [member for stream in streams.values() for member in stream]
    sources = sorted({member.source for member in members})
    ordered = sorted(members, key=lambda member: (member.info.filename, member.zip_path.name))
    signature = [(member.zip_path.name, member.info.filename, member.info.file_size, member.info.CRC)
                 for member in ordered]
    fingerprint = hashlib.sha256(json.dumps(signature, separators=(",", ":")).encode()).hexdigest()
    locked = month >= config.holdout_start
    base = paths.locked_dir if locked else paths.data_dir
    path = base / "parquet" / spec.dataset / symbol / f"{month:%Y-%m}.parquet"
    if (not force and existing is not None and existing.sources == sources
            and existing.source_fingerprint == fingerprint and existing.path == str(path) and path.is_file()):
        return existing, True

    frames = []
    empty_snapshots: Counter[str] = Counter()
    with ExitStack() as stack:
        archives = {path: stack.enter_context(ZipFile(path)) for path in sorted({m.zip_path for m in members})}
        for (exchange, variant), stream in sorted(streams.items()):
            frame, empty, _, _ = read_stream(archives, stream, spec, month)
            if empty:
                empty_snapshots[exchange] += empty
            frame["exchange"] = pd.Series(exchange, index=frame.index, dtype="category")
            frame["variant"] = pd.Series(variant, index=frame.index, dtype="category")
            frames.append(frame)
    frame = _concat(frames).rename(columns={spec.time_column: "ts",
                                          **{src: dest for src, (dest, _) in spec.columns.items()}})
    frame["ts"] = frame["ts"] * 1000
    frame["available_ts"] = frame["ts"] + spec.availability_ms
    if "creation_ts" in frame:
        frame["creation_ts"] = frame["creation_ts"] * 1000
    schema = SCHEMAS[spec.dataset]
    frame = (frame.loc[:, list(schema)].sort_values(["ts", "exchange", "variant"], kind="stable")
             .astype(schema))
    write_parquet(frame, path)
    present_days = set(frame["ts"] // DAY_MS)
    missing_days = [(EPOCH_DAY + timedelta(days=day)).isoformat()
                    for day in range(midnight_ms(month) // DAY_MS, midnight_ms(next_month(month)) // DAY_MS)
                    if day not in present_days]
    return ManifestEntry(
        dataset=spec.dataset, symbol=symbol, month=f"{month:%Y-%m}", zone_dir="locked" if locked else "data",
        path=str(path), rows=len(frame), first_ts=int(frame["ts"].iat[0]) if len(frame) else None,
        last_ts=int(frame["ts"].iat[-1]) if len(frame) else None, sources=sources,
        missing_days=missing_days, checksum_ok=True, written_at=utcnow(),
        source_fingerprint=fingerprint, empty_snapshots=dict(empty_snapshots),
    ), False


def _record_month(
    manifest: Path, entry: ManifestEntry, skipped: bool, coverage: list[int], totals: dict[str, int],
) -> None:
    start, end = coverage
    first = entry.first_ts // DAY_MS if entry.first_ts is not None else end + 1
    last = entry.last_ts // DAY_MS if entry.last_ts is not None else start - 1
    month = date.fromisoformat(entry.month + "-01")
    start = max(start, midnight_ms(month) // DAY_MS)
    end = min(end, midnight_ms(next_month(month)) // DAY_MS - 1)
    gaps = set(entry.missing_days)
    missing = []
    for day in range(start, end + 1):
        name = (EPOCH_DAY + timedelta(days=day)).isoformat()
        if day < first or day > last or name in gaps:
            missing.append(name)
    status = "skipped" if skipped else "missing" if missing else "ok"
    if not skipped or missing != entry.missing_days:
        try:
            append_entry(manifest, entry.model_copy(update={"missing_days": missing}))
        except OSError as error:
            totals["error"] += 1
            print(f"error {entry.dataset} {entry.symbol} {entry.month} rows={entry.rows} {error}")
            return
    totals[status] += 1
    print(f"{status} {entry.dataset} {entry.symbol} {entry.month} rows={entry.rows}")


def import_hyblock(
    root: Path, *, datasets: Sequence[str] | None = None, symbols: Sequence[str] | None = None,
    force: bool = False, workers: int = 4,
) -> dict[str, int]:
    """Import each discovered dataset/symbol/month and report the result."""
    config = load_data_config(root)
    if not config.hyblock_coins:
        raise ValueError("Hyblock import requires [hyblock] coins")
    if workers < 1:
        raise ValueError("Hyblock workers must be >= 1")
    selected_datasets = HYBLOCK_DATASETS if datasets is None else set(datasets)
    selected_symbols = set(config.hyblock_coins.values()) if symbols is None else set(symbols)
    if selected_datasets - HYBLOCK_DATASETS:
        raise ValueError("Unknown dataset in Hyblock import selection")
    if selected_symbols - set(config.hyblock_coins.values()):
        raise ValueError("Unknown symbol in Hyblock import selection")

    index = index_archive(archive_dir(root, config), config.hyblock_coins)
    if not index:
        raise ValueError("No Hyblock tables in the source zips")
    jobs = defaultdict(dict)
    coverage: dict[str, list[int]] = {}
    for (endpoint, coin, exchange, variant, month), members in index.items():
        symbol = config.hyblock_coins[coin]
        first = min(member.start for member in members) * 1000 // DAY_MS
        last = max(member.last for member in members) * 1000 // DAY_MS
        bounds = coverage.setdefault(symbol, [first, last])
        bounds[:] = min(bounds[0], first), max(bounds[1], last)
        jobs[endpoint, symbol, month][exchange, variant] = members
    edges = {symbol: {(EPOCH_DAY + timedelta(days=day)).replace(day=1) for day in bounds}
             for symbol, bounds in coverage.items()}

    paths = paths_for(root)
    manifest = paths.data_dir / "manifest.jsonl"
    entries = read_latest(manifest)
    totals = {"ok": 0, "missing": 0, "skipped": 0, "error": 0}
    # The last chunk's rows can extend beyond the date in its member name.
    edge_entries = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        pending = {}
        for (endpoint, symbol, month), streams in sorted(jobs.items()):
            key = (HYBLOCK_ENDPOINTS[endpoint].dataset, symbol, f"{month:%Y-%m}")
            existing = entries.get(key)
            if key[0] not in selected_datasets or symbol not in selected_symbols:
                if existing is not None and existing.last_ts is not None:
                    bounds = coverage[symbol]
                    bounds[1] = max(bounds[1], existing.last_ts // DAY_MS)
                continue
            pending[executor.submit(_import_month, paths, config, endpoint, symbol, month,
                                    streams, existing, force)] = key, month
        for future in as_completed(pending):
            key, month = pending[future]
            try:
                entry, skipped = future.result()
            except Exception as error:
                totals["error"] += 1
                print(f"error {' '.join(key)} rows=0 {str(error).replace(chr(10), ' ')}")
                continue
            bounds = coverage[entry.symbol]
            if entry.last_ts is not None:
                bounds[1] = max(bounds[1], entry.last_ts // DAY_MS)
            if month in edges[entry.symbol]:
                edge_entries.append((entry, skipped))
            else:
                _record_month(manifest, entry, skipped, bounds, totals)
    for entry, skipped in edge_entries:
        _record_month(manifest, entry, skipped, coverage[entry.symbol], totals)
    print("total " + " ".join(f"{name}={count}" for name, count in totals.items()))
    return totals
