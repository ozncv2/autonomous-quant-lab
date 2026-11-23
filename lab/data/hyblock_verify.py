"""Compare imported Hyblock counts to the archive's SQLite catalogues."""

from collections import defaultdict
from contextlib import ExitStack, closing
from datetime import date
import gzip
import json
from pathlib import Path
import shutil
import sqlite3
from uuid import uuid4
from zipfile import BadZipFile, ZipFile

from lab.config import load_data_config
from lab.data.convert import midnight_ms, month_starts, next_month
from lab.data.hyblock import ArchiveMember, Stream, archive_dir, index_archive, read_stream, read_table
from lab.data.hyblock_schema import HYBLOCK_ENDPOINTS
from lab.data.load import load
from lab.data.manifest import read_latest
from lab.paths import paths_for
from lab.store import atomic_write_text


Counts = tuple[int, int]  # rows, null cells


def _catalogue_counts(source: Path, cache: Path) -> dict[Stream, Counts]:
    catalogues = sorted(source.glob("*_katalog_ve_araclar.zip"))
    if not catalogues:
        raise FileNotFoundError(f"No Hyblock catalogue zips in {source}")
    counts: dict[Stream, Counts] = {}
    cache.mkdir(parents=True, exist_ok=True)
    directory = cache / f"hyblock-verify-{uuid4().hex}"
    directory.mkdir()
    target = directory / "archive.sqlite"
    try:
        for path in catalogues:
            with ZipFile(path) as archive:
                members = [info for info in archive.infolist() if info.filename.endswith(".sqlite")]
                if not members:
                    raise ValueError(f"No SQLite catalogue in {path.name}")
                for member in members:
                    with archive.open(member) as source_file, target.open("wb") as output:
                        shutil.copyfileobj(source_file, output, length=1024 * 1024)
                    try:
                        with closing(sqlite3.connect(target.as_uri() + "?mode=ro&immutable=1", uri=True)) as database:
                            for endpoint, coin, exchange, variant, rows, nulls in database.execute("""
                                SELECT endpoint, coin, exchange, variant,
                                       COALESCE(SUM(rows), 0), COALESCE(SUM(null_values), 0)
                                FROM tasks WHERE status = 'done'
                                GROUP BY endpoint, coin, exchange, variant
                            """):
                                key = (endpoint, coin, exchange, variant)
                                prior_rows, prior_nulls = counts.get(key, (0, 0))
                                counts[key] = prior_rows + rows, prior_nulls + nulls
                    except sqlite3.Error as error:
                        raise ValueError(f"Invalid SQLite catalogue {path.name}!/{member.filename}: {error}") from error
    finally:
        target.unlink(missing_ok=True)
        directory.rmdir()
    if not counts:
        raise ValueError("No completed tasks in the Hyblock catalogues")
    return counts


def _parquet_counts(root: Path, coins: dict[str, str], months: list[date]) -> dict[Stream, Counts]:
    counts: dict[Stream, Counts] = {}
    for endpoint, spec in HYBLOCK_ENDPOINTS.items():
        columns = [dest for dest, _ in spec.columns.values()]
        for coin, symbol in coins.items():
            for month in months:
                frame = load(root, spec.dataset, [symbol], midnight_ms(month), midnight_ms(next_month(month)) - 1,
                             allow_holdout=True, columns=["exchange", "variant", *columns])
                for (exchange, variant), group in frame.groupby(["exchange", "variant"], sort=False, observed=True):
                    key = endpoint, coin, exchange, variant
                    rows, nulls = counts.get(key, (0, 0))
                    counts[key] = rows + len(group), nulls + int(group[columns].isna().sum().sum())
    return counts


def _replacements(
    key: Stream, months: dict[date, list[ArchiveMember]], parquet: Counts, expected: Counts,
) -> Counts | None:
    spec = HYBLOCK_ENDPOINTS[key[0]]
    rows = nulls = dropped_rows = dropped_nulls = 0
    for month, members in months.items():
        with ExitStack() as stack:
            archives = {path: stack.enter_context(ZipFile(path)) for path in {member.zip_path for member in members}}
            frame, _, replaced_rows, replaced_nulls = read_stream(archives, members, spec, month)
        rows += len(frame)
        nulls += int(frame[list(spec.columns)].isna().sum().sum())
        dropped_rows += replaced_rows
        dropped_nulls += replaced_nulls
    if (rows, nulls) == parquet and (rows + dropped_rows, nulls + dropped_nulls) == expected:
        return dropped_rows, dropped_nulls
    return None


def _check_ham(endpoint: str, exchange: str, member: ArchiveMember) -> str:
    parts = member.info.filename.split("/")
    parts[2] = "ham"
    parts[-1] = parts[-1].removesuffix(".csv.gz") + ".json.gz"
    spec = HYBLOCK_ENDPOINTS[endpoint]
    try:
        with ZipFile(member.zip_path) as archive:
            csv_frame = read_table(archive, member, spec)
            ham = json.loads(gzip.decompress(archive.read("/".join(parts))))
        if ham["metadata"]["exchanges"] != [exchange]:
            return "HAM metadata.exchanges kaynak borsasıyla eşleşmiyor"
        if not isinstance(ham["data"], list) or len(ham["data"]) != len(csv_frame):
            return "HAM ve CSV satır sayıları eşleşmiyor"
        fields = set(csv_frame.columns)
        if any(not isinstance(row, dict) or set(row) != fields for row in ham["data"]):
            return "HAM ve CSV alanları eşleşmiyor"
    except (BadZipFile, OSError, ValueError, EOFError, KeyError, TypeError) as error:
        return str(error).replace("\n", " ")
    return ""


def verify_hyblock(root: Path) -> int:
    config = load_data_config(root)
    source = archive_dir(root, config)
    paths = paths_for(root)
    catalogue = _catalogue_counts(source, paths.data_dir / "cache")
    index = index_archive(source, config.hyblock_coins)
    streams = defaultdict(dict)
    samples: dict[str, tuple[str, ArchiveMember]] = {}
    months = set()
    for (endpoint, coin, exchange, variant, month), members in index.items():
        streams[endpoint, coin, exchange, variant][month] = members
        months.add(month)
        sample = max(members, key=lambda member: member.info.file_size)
        if endpoint not in samples or sample.info.file_size > samples[endpoint][1].info.file_size:
            samples[endpoint] = exchange, sample
    datasets = {spec.dataset for spec in HYBLOCK_ENDPOINTS.values()}
    for entry in read_latest(paths.data_dir / "manifest.jsonl").values():
        if entry.dataset in datasets and entry.symbol in config.hyblock_coins.values():
            months.add(date.fromisoformat(entry.month + "-01"))
    archive_months = list(month_starts(min(months), max(months))) if months else []
    parquet = _parquet_counts(root, config.hyblock_coins, archive_months)

    lines = [
        "# Hyblock arşiv doğrulaması", "",
        "| Durum | Uç nokta | Coin | Borsa | Varyant | Satır (Parquet/katalog) | Boş hücre (Parquet/katalog) | Not |",
        "|---|---|---|---|---|---:|---:|---|",
    ]
    matches = mismatches = 0
    for key in sorted(catalogue.keys() | parquet.keys() | streams.keys()):
        observed, expected = parquet.get(key, (0, 0)), catalogue.get(key, (0, 0))
        note = ""
        matched = observed == expected and key in catalogue
        if not matched and observed[0] < expected[0] and key in streams:
            try:
                replaced = _replacements(key, streams[key], observed, expected)
            except (BadZipFile, OSError, ValueError, EOFError) as error:
                note = f"Kaynak okunamadı ({str(error).replace(chr(10), ' ')})"
            else:
                if replaced is not None:
                    matched = True
                    note = f"Son dosyanın değiştirdiği {replaced[0]} satır ve {replaced[1]} boş hücre"
        if key not in catalogue:
            note = "Katalogda bu anahtar yok"
        status = "match" if matched else "MISMATCH"
        matches += int(matched)
        mismatches += int(not matched)
        rows = f"{observed[0]}/{expected[0]}"
        nulls = f"{observed[1]}/{expected[1]}"
        print(f"{status} {' '.join(key)} rows={rows} nulls={nulls}")
        lines.append(f"| {status} | {' | '.join(key)} | {rows} | {nulls} | {note} |")

    ham_mismatches = 0
    lines.extend(["", "## HAM ve CSV örnekleri", ""])
    for endpoint in sorted({key[0] for key in catalogue} | samples.keys()):
        if endpoint in samples:
            error = _check_ham(endpoint, *samples[endpoint])
        else:
            error = "Örnek kaynak dosyası yok"
        status = "MISMATCH" if error else "match"
        ham_mismatches += int(bool(error))
        print(f"{status} ham {endpoint}")
        lines.append(f"- {status} {endpoint}" + (f" ({error})" if error else ""))
    total_rows = f"{sum(count[0] for count in parquet.values())}/{sum(count[0] for count in catalogue.values())}"
    total_nulls = f"{sum(count[1] for count in parquet.values())}/{sum(count[1] for count in catalogue.values())}"
    total = (f"total match={matches} MISMATCH={mismatches} ham_mismatch={ham_mismatches} "
             f"rows={total_rows} nulls={total_nulls}")
    print(total)
    lines.extend(["", total, ""])
    atomic_write_text(paths.state / "hyblock_verify.md", "\n".join(lines))
    return int(bool(mismatches or ham_mismatches))
