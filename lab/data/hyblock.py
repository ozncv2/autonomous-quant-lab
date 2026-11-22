"""Import monthly Parquet datasets from the local Hyblock CSV archive."""

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from lab.config import DataConfig, load_data_config
from lab.data.catalog import HYBLOCK_DATASETS
from lab.data.convert import empty_frame, midnight_ms, month_starts, next_month, normalize, write_parquet
from lab.data.load import load
from lab.data.manifest import ManifestEntry, append_entry, read_latest
from lab.paths import Paths, paths_for
from lab.timeutil import utcnow


MINUTE_MS = 60_000
HOUR_MS = 3_600_000
DAY_MS = 86_400_000

LIQ_COLUMNS = {
    "longLiquidation": "long_liq", "shortLiquidation": "short_liq",
    "longCount": "long_liq_n", "shortCount": "short_liq_n",
}
COUNT_COLUMNS = {"longLiqLevelCount": "long_lvl_count", "shortLiqLevelCount": "short_lvl_count"}
SIZE_COLUMNS = {"longLiqLevelSize": "long_lvl_size", "shortLiqLevelSize": "short_lvl_size"}

_VARIANTS = {
    "hb_liq_1m": {"liquidation": tuple(str(bucket) for bucket in range(1, 8))},
    "hb_levels_1m": {"liqLevelsCount": ("none",), "liqLevelsSize": ("none",)},
    "hb_map_1h": {"liquidationLevels": ("all_leverage_all_positions",)},
}
_CSV_DTYPES = {
    "liquidation": {"openDate": "int64", **dict.fromkeys(LIQ_COLUMNS, "float64")},
    "liqLevelsCount": {"openDate": "int64", **dict.fromkeys(COUNT_COLUMNS, "float64")},
    "liqLevelsSize": {"openDate": "int64", **dict.fromkeys(SIZE_COLUMNS, "float64")},
    "liquidationLevels": {"timestamp": "int64", "price": "float64", "size": "float64", "side": "str"},
}


def _minutes(frame: pd.DataFrame, columns: dict[str, str]) -> pd.DataFrame:
    return (frame.rename(columns=columns).assign(ts=frame["openDate"].astype("int64") * 1000)
            .drop_duplicates("ts", keep="last").set_index("ts")[list(columns.values())])


def build_liq(frames_by_bucket: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """Sum observed liquidation buckets without inventing zeros for missing values."""
    if not frames_by_bucket:
        return empty_frame("hb_liq_1m")
    pieces = []
    for bucket, raw in frames_by_bucket.items():
        frame = _minutes(raw, LIQ_COLUMNS)
        frame["long_liq_large"] = frame["long_liq"] if bucket >= 5 else np.nan
        frame["short_liq_large"] = frame["short_liq"] if bucket >= 5 else np.nan
        pieces.append(frame)
    totals = pd.concat(pieces).groupby(level="ts").sum(min_count=1).reset_index()
    return normalize("hb_liq_1m", totals.assign(available_ts=totals["ts"] + MINUTE_MS))


def build_levels(count: pd.DataFrame, size: pd.DataFrame) -> pd.DataFrame:
    """Join level counts and sizes on the union of their minute timestamps."""
    levels = _minutes(count, COUNT_COLUMNS).join(_minutes(size, SIZE_COLUMNS), how="outer").reset_index()
    return normalize("hb_levels_1m", levels.assign(available_ts=levels["ts"] + MINUTE_MS))


def _in_band(prices: pd.Series, reference: pd.Series, fraction: float, side: str) -> pd.Series:
    if side == "long":
        return prices.between(reference * (1 - fraction), reference, inclusive="left")
    return prices.between(reference, reference * (1 + fraction), inclusive="right")


def build_map(levels_frame: pd.DataFrame, closes: pd.DataFrame) -> pd.DataFrame:
    """Summarize each snapshot around the most recent completed Binance candle."""
    if levels_frame.empty:
        return empty_frame("hb_map_1h")
    levels = levels_frame.assign(ts=levels_frame["timestamp"].astype("int64") * 1000).reset_index(drop=True)
    result = levels.groupby("ts").size().to_frame("levels")
    candles = closes[["ts", "close"]].astype({"ts": "int64", "close": "float64"}).sort_values("ts", kind="stable")
    prior = pd.merge_asof(pd.DataFrame({"ts": result.index - MINUTE_MS}), candles,
                          on="ts", tolerance=HOUR_MS - MINUTE_MS)
    result["ref_price"] = prior["close"].to_numpy()

    for side in ("long", "short"):
        side_levels = levels.loc[levels["side"].eq(side)]
        reference = side_levels["ts"].map(result["ref_price"])
        for pct in (1, 2, 5):
            mask = _in_band(side_levels["price"], reference, pct / 100, side)
            sizes = side_levels.loc[mask].groupby("ts")["size"].sum(min_count=1)
            result[f"{side}_{pct}pct"] = sizes.reindex(result.index, fill_value=0.0).where(result["ref_price"].notna())
        mask = _in_band(side_levels["price"], reference, 0.1, side) & side_levels["size"].notna()
        candidates = side_levels.loc[mask]
        peak = candidates.loc[candidates.groupby("ts")["size"].idxmax()].set_index("ts")["price"]
        result[f"{side}_peak_dist"] = (peak - result["ref_price"]).abs() / result["ref_price"]

    return normalize("hb_map_1h", result.reset_index().assign(available_ts=result.index + HOUR_MS))


def _source_variants(tables: Path, dataset: str, coin: str, exchange: str) -> dict[tuple[str, str], Path]:
    folders = {}
    for endpoint, variants in _VARIANTS[dataset].items():
        parent = tables / endpoint / coin / exchange
        found = {(endpoint, variant): parent / variant for variant in variants if (parent / variant).is_dir()}
        if not found:
            raise FileNotFoundError(f"Hyblock archive has no expected variant ({', '.join(variants)}) under {parent}")
        folders.update(found)
    return folders


def _read_month(folder: Path, dtypes: dict[str, str]) -> tuple[pd.DataFrame, bool]:
    snapshots = "timestamp" in dtypes
    parts = []
    for order, path in enumerate(sorted(folder.glob("*.csv.gz"))):
        try:
            part = pd.read_csv(path, usecols=list(dtypes), dtype=dtypes)
        except (OSError, ValueError, EOFError) as error:
            raise ValueError(f"{path}: {error}") from error
        if snapshots:
            part["_file"] = order
        parts.append(part)
    if not parts:
        return pd.DataFrame({name: pd.Series(dtype=dtype) for name, dtype in dtypes.items()}), False
    frame = pd.concat(parts, ignore_index=True)
    if snapshots:
        # A repeated snapshot belongs to the last file that contains it, with all its levels.
        last_file = frame.groupby("timestamp", sort=False)["_file"].transform("last")
        frame = frame.loc[frame["_file"].eq(last_file)].drop(columns="_file")
    return frame, True


def _import_month(
    paths: Paths, config: DataConfig, archive: Path, folders: dict[tuple[str, str], Path],
    dataset: str, symbol: str, month: date, existing: ManifestEntry | None, force: bool,
) -> tuple[str, int]:
    if not force and existing is not None and Path(existing.path).is_file():
        return "skipped", existing.rows

    start_day = max(month, config.window_start)
    stop_day = min(next_month(month), config.window_end + timedelta(days=1))
    start_ms, end_ms = midnight_ms(start_day), midnight_ms(stop_day) - 1
    month_name = f"{month:%Y-%m}"
    inputs = {}
    sources = []
    for (endpoint, variant), folder in folders.items():
        directory = folder / month_name
        raw, read = _read_month(directory, _CSV_DTYPES[endpoint])
        ts = raw["timestamp" if dataset == "hb_map_1h" else "openDate"] * 1000
        inputs[endpoint, variant] = raw.loc[ts.between(start_ms, end_ms)]
        if read:
            sources.append(directory.relative_to(archive).as_posix())

    if dataset == "hb_liq_1m":
        frame = build_liq({int(variant): raw for (_, variant), raw in inputs.items()})
    elif dataset == "hb_levels_1m":
        frame = build_levels(inputs["liqLevelsCount", "none"], inputs["liqLevelsSize", "none"])
    else:
        levels = inputs["liquidationLevels", "all_leverage_all_positions"]
        frame = empty_frame(dataset)
        if not levels.empty:
            first = int(levels["timestamp"].min()) * 1000
            last = int(levels["timestamp"].max()) * 1000
            closes = load(paths.root, "klines_1m", [symbol], first - HOUR_MS, last - MINUTE_MS, allow_holdout=True)
            frame = build_map(levels, closes)

    present_days = set(frame["ts"] // DAY_MS)
    days = (start_day + timedelta(days=offset) for offset in range((stop_day - start_day).days))
    missing_days = [day.isoformat() for day in days if midnight_ms(day) // DAY_MS not in present_days]
    locked = month >= config.holdout_start
    base = paths.locked_dir if locked else paths.data_dir
    path = base / "parquet" / dataset / symbol / f"{month_name}.parquet"
    write_parquet(frame, path)
    append_entry(paths.data_dir / "manifest.jsonl", ManifestEntry(
        dataset=dataset, symbol=symbol, month=month_name, zone_dir="locked" if locked else "data",
        path=str(path.resolve()), rows=len(frame),
        first_ts=int(frame["ts"].iat[0]) if len(frame) else None,
        last_ts=int(frame["ts"].iat[-1]) if len(frame) else None,
        sources=sources, missing_days=missing_days, checksum_ok=True, written_at=utcnow(),
    ))
    return ("missing" if missing_days else "ok"), len(frame)


def import_hyblock(
    root: Path, *, datasets: Sequence[str] | None = None, symbols: Sequence[str] | None = None,
    force: bool = False, workers: int = 4,
) -> dict[str, int]:
    """Import configured Hyblock datasets and report the outcome of each month."""
    config = load_data_config(root)
    if not config.hyblock_dir or not config.hyblock_exchange or not config.hyblock_coins:
        raise ValueError("Hyblock import requires [hyblock] source_dir, exchange and coins")
    if workers < 1:
        raise ValueError("Hyblock workers must be >= 1")
    if datasets is None:
        datasets = [dataset for dataset in config.datasets if dataset in HYBLOCK_DATASETS]
    selected_datasets = tuple(dict.fromkeys(datasets))
    symbol_coins = {symbol: coin for coin, symbol in config.hyblock_coins.items()}
    selected_symbols = tuple(dict.fromkeys(symbol_coins if symbols is None else symbols))
    if set(selected_datasets) - set(HYBLOCK_DATASETS):
        raise ValueError("Unknown dataset in Hyblock import selection")
    if set(selected_symbols) - symbol_coins.keys():
        raise ValueError("Unknown symbol in Hyblock import selection")

    archive = (root / config.hyblock_dir).resolve()
    tables = archive / "likidasyon" / "tablolar"
    if not tables.is_dir():
        raise FileNotFoundError(f"Hyblock archive directory not found: {tables}")
    folders = {(dataset, symbol): _source_variants(tables, dataset, symbol_coins[symbol], config.hyblock_exchange)
               for dataset in selected_datasets for symbol in selected_symbols}
    paths = paths_for(root)
    entries = read_latest(paths.data_dir / "manifest.jsonl")
    months = list(month_starts(config.window_start, config.window_end))
    totals = {"ok": 0, "missing": 0, "skipped": 0, "error": 0}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        pending = {}
        for (dataset, symbol), directories in folders.items():
            for month in months:
                key = (dataset, symbol, f"{month:%Y-%m}")
                future = executor.submit(_import_month, paths, config, archive, directories,
                                         dataset, symbol, month, entries.get(key), force)
                pending[future] = " ".join(key)
        for future in as_completed(pending):
            label = pending[future]
            try:
                status, rows = future.result()
            except Exception as error:
                totals["error"] += 1
                message = str(error).replace("\n", " ")
                print(f"error {label} {message}")
            else:
                totals[status] += 1
                print(f"{status} {label} rows={rows}")
    print("total " + " ".join(f"{name}={count}" for name, count in totals.items()))
    return totals
