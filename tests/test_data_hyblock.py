import csv
from datetime import date
import gzip
from io import StringIO
import json
import sqlite3
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from lab.data.convert import SCHEMAS, midnight_ms, write_parquet
from lab.data.hyblock import import_hyblock
from lab.data.hyblock_verify import verify_hyblock
from lab.data.load import HoldoutAccessError, load
from lab.data.manifest import read_latest
from lab.paths import paths_for


SYMBOL = "BTCUSDT"
BINANCE = "binance_perp_stable"
BINANCE_SPOT = "binance_spot"
BYBIT = "bybit_perp_coin"
MAY = midnight_ms(date(2026, 5, 28)) // 1000
JUNE = midnight_ms(date(2026, 6, 1)) // 1000
JULY = midnight_ms(date(2026, 7, 1)) // 1000
AFTER_WINDOW = midnight_ms(date(2026, 7, 4)) // 1000
LIQUIDATION = "hb_liquidation"
LEVELS = "hb_liquidation_levels"
DELTA = "hb_open_interest_delta"

HEADERS = {
    "liquidation": ("openDate", "longLiquidation", "shortLiquidation", "longCount", "shortCount"),
    "liquidationLevels": ("timestamp", "creationDate", "price", "size", "side", "leverage", "openDuration"),
    "openInterestDelta": ("openDate", "openInterestDelta"),
    "buyVolume": ("openDate", "buyVolume"),
    "sellVolume": ("openDate", "sellVolume"),
    "volumeDelta": ("openDate", "volumeDelta"),
    "bestBidAsk": ("openDate", "bestBid", "bestAsk"),
    "bidAsk": ("openDate", "bid", "ask"),
    "bidAskDelta": ("openDate", "bidAskDelta"),
    "bidAskRatio": ("openDate", "bidAskRatio"),
    "bidsAskSpread": ("openDate", "avgSpread", "max"),
    "fundingRate": ("openDate", "fundingRate", "indicativeFundingRate"),
    "globalAccounts": ("openDate", "longPct", "shortPct", "lsRatio"),
    "topTraderAccounts": ("openDate", "longPct", "shortPct", "lsRatio"),
    "topTraderPositions": ("openDate", "longPct", "shortPct", "lsRatio"),
    "whaleRetailDelta": ("openDate", "whaleRetailDelta"),
}

GROUPS = {
    "liquidation": "likidasyon",
    "liqLevelsCount": "likidasyon",
    "liqLevelsSize": "likidasyon",
    "liquidationLevels": "likidasyon",
    "liquidationHeatmap": "likidasyon",
    "openInterest": "oi_ve_oi_degisimi",
    "openInterestDelta": "oi_ve_oi_degisimi",
    "buyVolume": "hacim_delta_cvd",
    "sellVolume": "hacim_delta_cvd",
    "volumeDelta": "hacim_delta_cvd",
    "bestBidAsk": "bid_ask_derinligi",
    "bidAsk": "bid_ask_derinligi",
    "bidAskDelta": "bid_ask_derinligi",
    "bidAskRatio": "bid_ask_derinligi",
    "bidsAskSpread": "bid_ask_derinligi",
    "fundingRate": "funding_ve_pozisyonlanma",
    "globalAccounts": "funding_ve_pozisyonlanma",
    "topTraderAccounts": "funding_ve_pozisyonlanma",
    "topTraderPositions": "funding_ve_pozisyonlanma",
    "whaleRetailDelta": "funding_ve_pozisyonlanma",
}


def chunk(archive, endpoint, month, start, rows, *, coin="BTC", exchange=BINANCE, variant="1",
          suffix="a", ham_exchanges=None, header=None, group=None):
    columns = header or HEADERS.get(endpoint, HEADERS["liquidation"])
    folder = group or GROUPS.get(endpoint, "likidasyon")
    path = f"{endpoint}/{coin}/{exchange}/{variant}/{month}/{start}_{suffix}"
    prefix = f"hyblock_veri_arsivi/{folder}"
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns)
    writer.writerows(rows)
    archive.writestr(f"{prefix}/tablolar/{path}.csv.gz", gzip.compress(buffer.getvalue().encode()))
    raw = {"data": [dict(zip(columns, row, strict=True)) for row in rows],
           "metadata": {"exchanges": [exchange] if ham_exchanges is None else ham_exchanges}}
    archive.writestr(f"{prefix}/ham/{path}.json.gz", gzip.compress(json.dumps(raw).encode()))


def split_month(source, priority_value):
    with ZipFile(source / "likidasyon_2026-06_extra.zip", "w") as archive:
        chunk(archive, "liquidation", "2026-06", JUNE, [(JUNE, priority_value, None, 8, 9)], suffix="z")
        later = JUNE + 2 * 86_400
        chunk(archive, "liquidation", "2026-06", later, [(later, 7, 8, 9, 10)])


@pytest.fixture
def prepared_archive(hyblock_source):
    with ZipFile(hyblock_source / "likidasyon_2026-05.zip", "w") as archive:
        chunk(archive, "liquidation", "2026-05", MAY, [(MAY, 0, None, 1, 2)])
    with ZipFile(hyblock_source / "likidasyon_2026-06.zip", "w") as archive:
        for exchange in (BINANCE, BYBIT):
            for variant in ("1", "2"):
                chunk(archive, "liquidation", "2026-06", JUNE,
                      [(JUNE, -1.2345678901234567, 12, None, 2)], exchange=exchange, variant=variant)
        chunk(archive, "liquidation", "2026-06", JUNE, [(JUNE, 0, 1, 2, 3)], coin="ETH", variant="7")
        settings = {"variant": "all_leverage_all_positions"}
        chunk(archive, "liquidationLevels", "2026-06", JUNE,
              [(JUNE, JUNE - 30, 10.0, 1, "long", "100x", 30)], **settings)
        chunk(archive, "liquidationLevels", "2026-06", JUNE,
              [(JUNE, None, 16.0, 3.5, "short", "NA", 12.25),
               (JUNE, JUNE - 72, 14.0, 4, "long", "25x", 72)], suffix="b", **settings)
        second = JUNE + 3_600
        chunk(archive, "liquidationLevels", "2026-06", second,
              [(second, second - 50, 15.0, None, "long", None, 50)], **settings)
        third = second + 3_600
        chunk(archive, "liquidationLevels", "2026-06", third,
              [(third, third - 1, 17, 1, "short", "10x", 1)], **settings)
        chunk(archive, "liquidationLevels", "2026-06", third, [], suffix="b", **settings)
    split_month(hyblock_source, 80)
    with ZipFile(hyblock_source / "oi_ve_oi_degisimi_2026-07.zip", "w") as archive:
        for variant in ("none", "anchor_4h"):
            chunk(archive, "openInterestDelta", "2026-07", JULY,
                  [(JULY, 0), (AFTER_WINDOW, None if variant == "none" else -4.25)], variant=variant)
    return hyblock_source


def entries(root):
    return read_latest(paths_for(root).data_dir / "manifest.jsonl")


def expected(dataset, rows):
    schema = SCHEMAS[dataset]
    return pd.DataFrame(rows, columns=list(schema)).astype(schema)


def test_import_all_columns_exchanges_variants_and_dates(data_root, prepared_archive, capsys):
    result = import_hyblock(data_root, workers=2)
    assert sum(result.values()) == 5 and result["error"] == result["skipped"] == 0
    assert f"missing {LIQUIDATION} {SYMBOL} 2026-06 rows=5" in capsys.readouterr().out
    assert all(path.suffix == ".zip" for path in prepared_archive.iterdir())
    manifest = entries(data_root)
    june = manifest[LIQUIDATION, SYMBOL, "2026-06"]
    t = JUNE * 1000
    v = -1.2345678901234567
    pd.testing.assert_frame_equal(pd.read_parquet(june.path), expected(LIQUIDATION, [
        (t, t + 60_000, BINANCE, "1", 80, np.nan, 8, 9),
        (t, t + 60_000, BINANCE, "2", v, 12, np.nan, 2),
        (t, t + 60_000, BYBIT, "1", v, 12, np.nan, 2),
        (t, t + 60_000, BYBIT, "2", v, 12, np.nan, 2),
        (t + 172_800_000, t + 172_860_000, BINANCE, "1", 7, 8, 9, 10),
    ]), check_exact=True)
    assert june.source_fingerprint and len(june.sources) == 5
    assert any(source.startswith("likidasyon_2026-06_extra.zip!/") for source in june.sources)
    assert june.zone_dir == "data" and "2026-06-02" in june.missing_days
    assert manifest[LIQUIDATION, SYMBOL, "2026-05"].first_ts == MAY * 1000
    assert manifest[LIQUIDATION, SYMBOL, "2026-05"].missing_days == ["2026-05-29", "2026-05-30", "2026-05-31"]
    assert manifest[LIQUIDATION, "ETHUSDT", "2026-06"].rows == 1

    levels = manifest[LEVELS, SYMBOL, "2026-06"]
    pd.testing.assert_frame_equal(pd.read_parquet(levels.path), expected(LEVELS, [
        (t, t + 3_600_000, BINANCE, "all_leverage_all_positions", None, 16.0, 3.5, "short", "NA", 12.25),
        (t, t + 3_600_000, BINANCE, "all_leverage_all_positions", t - 72_000, 14.0, 4, "long", "25x", 72),
        (t + 3_600_000, t + 7_200_000, BINANCE, "all_leverage_all_positions", t + 3_550_000,
         15.0, None, "long", None, 50),
    ]), check_exact=True)
    assert levels.empty_snapshots == {BINANCE: 1}

    locked = manifest[DELTA, SYMBOL, "2026-07"]
    assert locked.zone_dir == "locked" and locked.last_ts == AFTER_WINDOW * 1000
    t1, t2 = JULY * 1000, AFTER_WINDOW * 1000
    pd.testing.assert_frame_equal(pd.read_parquet(locked.path), expected(DELTA, [
        (t1, t1 + 60_000, BINANCE, "anchor_4h", 0),
        (t1, t1 + 60_000, BINANCE, "none", 0),
        (t2, t2 + 60_000, BINANCE, "anchor_4h", -4.25),
        (t2, t2 + 60_000, BINANCE, "none", np.nan),
    ]), check_exact=True)
    with pytest.raises(HoldoutAccessError):
        load(data_root, DELTA, [SYMBOL], t1, t2)
    assert load(data_root, DELTA, [SYMBOL], t1, t1, allow_holdout=True).ts.tolist() == [t1, t1]


def test_only_changed_source_month_is_reimported(data_root, prepared_archive):
    import_hyblock(data_root)
    original = entries(data_root)
    assert import_hyblock(data_root) == {"ok": 0, "missing": 0, "skipped": 5, "error": 0}
    assert entries(data_root) == original

    split_month(prepared_archive, 90)
    totals = import_hyblock(data_root)
    assert totals == {"ok": 0, "missing": 1, "skipped": 4, "error": 0}
    changed = entries(data_root)
    key = LIQUIDATION, SYMBOL, "2026-06"
    assert changed[key].sources == original[key].sources
    assert changed[key].source_fingerprint != original[key].source_fingerprint
    assert pd.read_parquet(changed[key].path).long_liquidation.iloc[0] == 90
    assert all(entry == original[other] for other, entry in changed.items() if other != key)
    assert import_hyblock(data_root, force=True)["skipped"] == 0


def test_selected_import_keeps_symbol_coverage_from_other_imported_endpoints(data_root, prepared_archive):
    with ZipFile(prepared_archive / "liquidation_july.zip", "w") as archive:
        chunk(archive, "liquidation", "2026-07", JULY, [(JULY, 1, 2, 3, 4)])
    assert import_hyblock(data_root)["error"] == 0
    key = LIQUIDATION, SYMBOL, "2026-07"
    entry = entries(data_root)[key]
    assert entry.missing_days == ["2026-07-02", "2026-07-03", "2026-07-04"]
    assert import_hyblock(data_root, datasets=[LIQUIDATION])["skipped"] == 4
    assert entries(data_root)[key] == entry


@pytest.mark.parametrize(("endpoint", "coin", "message"), [
    ("unknownEndpoint", "BTC", "Unknown Hyblock endpoint: unknownEndpoint"),
    ("liquidation", "DOGE", "Unmapped Hyblock coin: DOGE"),
])
def test_import_fails_on_unmapped_inventory(data_root, hyblock_source, endpoint, coin, message):
    with ZipFile(hyblock_source / "bad.zip", "w") as archive:
        chunk(archive, endpoint, "2026-06", JUNE, [(JUNE, 1, 2, 3, 4)], coin=coin)
    with pytest.raises(ValueError, match=message):
        import_hyblock(data_root, datasets=[DELTA])
    assert entries(data_root) == {}


def test_import_reports_unmapped_column_without_dropping_it(data_root, hyblock_source, capsys):
    with ZipFile(hyblock_source / "bad.zip", "w") as archive:
        chunk(archive, "liquidation", "2026-06", JUNE, [(JUNE, 1, 2, 3, 4, 5)],
              header=(*HEADERS["liquidation"], "extra"))
    assert import_hyblock(data_root)["error"] == 1
    assert f"error {LIQUIDATION} {SYMBOL} 2026-06 rows=0" in capsys.readouterr().out
    assert entries(data_root) == {}


def catalogue(source, filename, member, rows):
    database = source / "catalogue.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE tasks(endpoint, coin, exchange, variant, status, rows, null_values)")
        db.executemany("INSERT INTO tasks VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
    db.close()
    with ZipFile(source / filename, "w") as archive:
        archive.write(database, member)
    database.unlink()


def test_verify_catalogue_counts_overlap_and_ham_samples(data_root, hyblock_source, capsys):
    with ZipFile(hyblock_source / "liquidation.zip", "w") as archive:
        chunk(archive, "liquidation", "2026-06", JUNE, [(JUNE, None, 2, 3, 4)])
        chunk(archive, "liquidation", "2026-06", JUNE, [(JUNE, 1, 2, 3, None)], suffix="z")
    oi_zip = hyblock_source / "oi.zip"
    with ZipFile(oi_zip, "w") as archive:
        chunk(archive, "openInterestDelta", "2026-07", AFTER_WINDOW, [(AFTER_WINDOW, 12)], variant="none")
    catalogue(hyblock_source, "00_katalog_ve_araclar.zip", "hyblock_veri_arsivi/_yonetim/archive.sqlite", [
        ("liquidation", "BTC", BINANCE, "1", "done", 1, 1),
        ("liquidation", "BTC", BINANCE, "1", "done", 1, 1),
        ("liquidation", "BTC", BINANCE, "1", "pending", 12, 4),
    ])
    catalogue(hyblock_source, "01_oi_katalog_ve_araclar.zip", "a/different/catalogue.sqlite", [
        ("openInterestDelta", "BTC", BINANCE, "none", "done", 1, 0),
    ])
    assert import_hyblock(data_root)["error"] == 0
    capsys.readouterr()
    assert verify_hyblock(data_root) == 0
    output = capsys.readouterr().out
    assert f"match liquidation BTC {BINANCE} 1 rows=1/2 nulls=1/2" in output
    assert f"match openInterestDelta BTC {BINANCE} none rows=1/1 nulls=0/0" in output
    assert "match ham liquidation" in output and "match ham openInterestDelta" in output
    report = paths_for(data_root).state / "hyblock_verify.md"
    assert "1 satır ve 1 boş hücre" in report.read_text(encoding="utf-8")
    assert list((paths_for(data_root).data_dir / "cache").iterdir()) == []

    with ZipFile(oi_zip, "w") as archive:
        chunk(archive, "openInterestDelta", "2026-07", AFTER_WINDOW, [(AFTER_WINDOW, 12)],
              variant="none", ham_exchanges=[BYBIT])
    assert verify_hyblock(data_root) == 1
    assert "MISMATCH ham openInterestDelta" in capsys.readouterr().out

    delta = entries(data_root)[DELTA, SYMBOL, "2026-07"]
    write_parquet(pd.read_parquet(delta.path).iloc[0:0], paths_for(data_root).locked_dir / "parquet" /
                  DELTA / SYMBOL / "2026-07.parquet")
    assert verify_hyblock(data_root) == 1
    assert f"MISMATCH openInterestDelta BTC {BINANCE} none rows=0/1 nulls=0/0" in capsys.readouterr().out


def test_month_boundary_routes_and_deduplicates_spill_into_holdout(data_root, hyblock_source, capsys):
    with ZipFile(hyblock_source / "liquidation_june.zip", "w") as archive:
        chunk(archive, "liquidation", "2026-06", JULY - 60, [
            (JULY - 60, 1, 0, 1, 0), (JULY, None, 0, 1, 0), (JULY + 60, 3, 0, 1, 0),
        ])
        chunk(archive, "liquidation", "2026-06", JULY - 60, [
            (JULY - 60, 1, 0, 1, 0), (JULY, 2, 0, 1, 0),
        ], coin="ETH")
    with ZipFile(hyblock_source / "liquidation_july.zip", "w") as archive:
        chunk(archive, "liquidation", "2026-07", JULY, [(JULY, 4, 0, 1, 0)])
    catalogue(hyblock_source, "00_katalog_ve_araclar.zip", "hyblock_veri_arsivi/_yonetim/archive.sqlite", [
        ("liquidation", "BTC", BINANCE, "1", "done", 3, 1),
        ("liquidation", "BTC", BINANCE, "1", "done", 1, 0),
        ("liquidation", "ETH", BINANCE, "1", "done", 2, 0),
    ])
    assert import_hyblock(data_root) == {"ok": 4, "missing": 0, "skipped": 0, "error": 0}
    manifest = entries(data_root)
    june = manifest[LIQUIDATION, "BTCUSDT", "2026-06"]
    july = manifest[LIQUIDATION, "BTCUSDT", "2026-07"]
    assert june.zone_dir == "data" and july.zone_dir == "locked" and len(july.sources) == 2
    assert pd.read_parquet(june.path).ts.tolist() == [(JULY - 60) * 1000]
    locked = pd.read_parquet(july.path)
    assert locked.ts.tolist() == [JULY * 1000, (JULY + 60) * 1000]
    assert locked.long_liquidation.tolist() == [4, 3]
    assert manifest[LIQUIDATION, "ETHUSDT", "2026-07"].rows == 1
    assert verify_hyblock(data_root) == 0
    assert f"match liquidation BTC {BINANCE} 1 rows=3/4 nulls=0/1" in capsys.readouterr().out


def test_concat_keeps_categories_when_one_frame_has_an_empty_column():
    import pandas as pd
    from lab.data.hyblock import _concat

    full = pd.DataFrame({"side": pd.Series(["long", "short"], dtype="string").astype("category")})
    empty = pd.DataFrame({"side": pd.Series([pd.NA], dtype="object").astype("category")})
    result = _concat([full, empty])
    assert isinstance(result["side"].dtype, pd.CategoricalDtype)
    assert result["side"].tolist()[:2] == ["long", "short"] and result["side"].isna().iat[2]


def test_import_new_families_preserves_columns_variants_exchanges_and_nulls(data_root, hyblock_source):
    from types import SimpleNamespace
    from lab.data.hyblock_schema import HYBLOCK_ENDPOINTS
    from lab.harness import runner
    from lab.harness.leak import static_check

    t = JUNE * 1000
    t2 = (JUNE + 60) * 1000
    with ZipFile(hyblock_source / "hacim_delta_cvd_2026-06.zip", "w") as archive:
        chunk(archive, "buyVolume", "2026-06", JUNE, [(JUNE, 12.5), (JUNE + 60, None)],
              exchange=BINANCE_SPOT, variant="bucket_1")
        chunk(archive, "sellVolume", "2026-06", JUNE, [(JUNE, 9.25)],
              exchange=BINANCE, variant="bucket_7")
        chunk(archive, "volumeDelta", "2026-06", JUNE, [(JUNE, 3.25)],
              exchange=BINANCE_SPOT, variant="bucket_1")
        chunk(archive, "volumeDelta", "2026-06", JUNE, [(JUNE, None), (JUNE + 60, -4.5)],
              exchange=BINANCE_SPOT, variant="bucket_all_anchor_4h")
    with ZipFile(hyblock_source / "bid_ask_derinligi_2026-06.zip", "w") as archive:
        chunk(archive, "bestBidAsk", "2026-06", JUNE, [(JUNE, 60000.5, 60001.0)],
              exchange=BINANCE_SPOT, variant="quote")
        chunk(archive, "bidAsk", "2026-06", JUNE, [(JUNE, 100.0, 120.5)],
              exchange=BINANCE_SPOT, variant="depth_quote")
        chunk(archive, "bidAsk", "2026-06", JUNE, [(JUNE, None, 250.25)],
              exchange=BINANCE_SPOT, variant="depth_5")
        chunk(archive, "bidAsk", "2026-06", JUNE, [(JUNE, 80.0, 90.0)],
              exchange=BYBIT, variant="depth_5")
        chunk(archive, "bidAskDelta", "2026-06", JUNE, [(JUNE, -15.75)],
              exchange=BYBIT, variant="depth_10")
        chunk(archive, "bidAskRatio", "2026-06", JUNE, [(JUNE, 0.42)],
              exchange=BINANCE_SPOT, variant="depth_full")
        chunk(archive, "bidsAskSpread", "2026-06", JUNE, [(JUNE, 0.25, 1.5), (JUNE + 60, 0.5, None)],
              exchange=BINANCE_SPOT, variant="quote")
    with ZipFile(hyblock_source / "funding_ve_pozisyonlanma_2026-06.zip", "w") as archive:
        chunk(archive, "fundingRate", "2026-06", JUNE, [(JUNE, 0.0001, None)],
              exchange=BINANCE, variant="native")
        chunk(archive, "globalAccounts", "2026-06", JUNE, [(JUNE, 55.5, 44.5, 1.247191)],
              exchange=BINANCE, variant="native")
        chunk(archive, "topTraderAccounts", "2026-06", JUNE, [(JUNE, 60.0, 40.0, 1.5)],
              exchange=BYBIT, variant="native")
        chunk(archive, "topTraderPositions", "2026-06", JUNE, [(JUNE, 62.0, 38.0, None)],
              exchange=BINANCE, variant="native")
        chunk(archive, "whaleRetailDelta", "2026-06", JUNE, [(JUNE, 4.75)],
              exchange=BINANCE, variant="native")

    result = import_hyblock(data_root, workers=2)
    assert sum(result.values()) == 13 and result["error"] == result["skipped"] == 0
    manifest = entries(data_root)
    cases = {
        "hb_buy_volume": [
            (t, t + 60_000, BINANCE_SPOT, "bucket_1", 12.5),
            (t2, t2 + 60_000, BINANCE_SPOT, "bucket_1", np.nan),
        ],
        "hb_sell_volume": [(t, t + 60_000, BINANCE, "bucket_7", 9.25)],
        "hb_volume_delta": [
            (t, t + 60_000, BINANCE_SPOT, "bucket_1", 3.25),
            (t, t + 60_000, BINANCE_SPOT, "bucket_all_anchor_4h", np.nan),
            (t2, t2 + 60_000, BINANCE_SPOT, "bucket_all_anchor_4h", -4.5),
        ],
        "hb_best_bid_ask": [(t, t + 60_000, BINANCE_SPOT, "quote", 60000.5, 60001.0)],
        "hb_bid_ask": [
            (t, t + 60_000, BINANCE_SPOT, "depth_5", np.nan, 250.25),
            (t, t + 60_000, BINANCE_SPOT, "depth_quote", 100.0, 120.5),
            (t, t + 60_000, BYBIT, "depth_5", 80.0, 90.0),
        ],
        "hb_bid_ask_delta": [(t, t + 60_000, BYBIT, "depth_10", -15.75)],
        "hb_bid_ask_ratio": [(t, t + 60_000, BINANCE_SPOT, "depth_full", 0.42)],
        "hb_bid_ask_spread": [
            (t, t + 60_000, BINANCE_SPOT, "quote", 0.25, 1.5),
            (t2, t2 + 60_000, BINANCE_SPOT, "quote", 0.5, np.nan),
        ],
        "hb_funding_rate": [(t, t + 60_000, BINANCE, "native", 0.0001, np.nan)],
        "hb_global_accounts": [(t, t + 60_000, BINANCE, "native", 55.5, 44.5, 1.247191)],
        "hb_top_trader_accounts": [(t, t + 60_000, BYBIT, "native", 60.0, 40.0, 1.5)],
        "hb_top_trader_positions": [(t, t + 60_000, BINANCE, "native", 62.0, 38.0, np.nan)],
        "hb_whale_retail_delta": [(t, t + 60_000, BINANCE, "native", 4.75)],
    }
    for dataset, rows in cases.items():
        pd.testing.assert_frame_equal(
            pd.read_parquet(manifest[dataset, SYMBOL, "2026-06"].path),
            expected(dataset, rows),
            check_exact=True,
        )

    spot = load(data_root, f"hb_bid_ask@{BINANCE_SPOT}", [SYMBOL], t, t)
    assert spot["exchange"].tolist() == [BINANCE_SPOT, BINANCE_SPOT]
    assert spot["variant"].tolist() == ["depth_5", "depth_quote"]
    assert spot["bid"].isna().iat[0] and spot["ask"].tolist() == [250.25, 120.5]

    all_new = [spec.dataset for spec in list(HYBLOCK_ENDPOINTS.values())[7:]]
    source = (
        'TIMEFRAME = "1h"\n'
        f"DATASETS = {[*all_new, f'hb_bid_ask@{BINANCE_SPOT}']!r}\n"
        "def target_weights(ctx, params):\n    return ctx.close * 0\n"
    )
    assert static_check(source) == []
    strategy = SimpleNamespace(TIMEFRAME="1h", DATASETS=[f"hb_bid_ask@{BINANCE_SPOT}", "hb_bid_ask_spread"],
                               SYMBOLS=None)
    bars, _ = runner._context(data_root, SimpleNamespace(symbols=None), strategy)
    bid_ask = bars.ctx.hyblock("hb_bid_ask")
    assert list(bid_ask) == ["symbol", *SCHEMAS["hb_bid_ask"]]
    assert bid_ask["exchange"].tolist() == [BINANCE_SPOT, BINANCE_SPOT]
    spread = bars.ctx.hyblock("hb_bid_ask_spread")
    assert list(spread) == ["symbol", *SCHEMAS["hb_bid_ask_spread"]]
    assert spread["avg_spread"].tolist() == [0.25, 0.5] and spread["max_spread"].isna().iat[1]


def test_import_rejects_wrong_header_order_for_new_family(data_root, hyblock_source, capsys):
    with ZipFile(hyblock_source / "bad_spread.zip", "w") as archive:
        chunk(archive, "bidsAskSpread", "2026-06", JUNE, [(JUNE, 1.5, 0.25)],
              exchange=BINANCE_SPOT, variant="quote", header=("openDate", "max", "avgSpread"))
    assert import_hyblock(data_root)["error"] == 1
    output = capsys.readouterr().out
    assert f"error hb_bid_ask_spread {SYMBOL} 2026-06 rows=0" in output
    assert "Expected CSV columns" in output
    assert entries(data_root) == {}


def test_verify_new_families_catalogue_counts_and_ham_samples(data_root, hyblock_source, capsys):
    with ZipFile(hyblock_source / "hacim.zip", "w") as archive:
        chunk(archive, "volumeDelta", "2026-06", JUNE, [(JUNE, 3.25), (JUNE + 60, None)],
              exchange=BINANCE_SPOT, variant="bucket_all_anchor_4h")
    with ZipFile(hyblock_source / "derinlik.zip", "w") as archive:
        chunk(archive, "bidsAskSpread", "2026-06", JUNE, [(JUNE, 0.25, 1.5)],
              exchange=BINANCE_SPOT, variant="quote")
    with ZipFile(hyblock_source / "funding.zip", "w") as archive:
        chunk(archive, "fundingRate", "2026-06", JUNE, [(JUNE, 0.0001, None)],
              exchange=BINANCE, variant="native")
    catalogue(hyblock_source, "02_hacim_katalog_ve_araclar.zip", "hyblock_veri_arsivi/_yonetim/hacim.sqlite", [
        ("volumeDelta", "BTC", BINANCE_SPOT, "bucket_all_anchor_4h", "done", 2, 1),
    ])
    catalogue(hyblock_source, "03_derinlik_katalog_ve_araclar.zip", "hyblock_veri_arsivi/_yonetim/derinlik.sqlite", [
        ("bidsAskSpread", "BTC", BINANCE_SPOT, "quote", "done", 1, 0),
    ])
    catalogue(hyblock_source, "04_funding_katalog_ve_araclar.zip", "hyblock_veri_arsivi/_yonetim/funding.sqlite", [
        ("fundingRate", "BTC", BINANCE, "native", "done", 1, 1),
    ])
    assert import_hyblock(data_root)["error"] == 0
    capsys.readouterr()
    assert verify_hyblock(data_root) == 0
    output = capsys.readouterr().out
    assert f"match volumeDelta BTC {BINANCE_SPOT} bucket_all_anchor_4h rows=2/2 nulls=1/1" in output
    assert f"match bidsAskSpread BTC {BINANCE_SPOT} quote rows=1/1 nulls=0/0" in output
    assert f"match fundingRate BTC {BINANCE} native rows=1/1 nulls=1/1" in output
    assert "match ham volumeDelta" in output
    assert "match ham bidsAskSpread" in output
    assert "match ham fundingRate" in output
    assert list((paths_for(data_root).data_dir / "cache").iterdir()) == []
