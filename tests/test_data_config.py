from dataclasses import FrozenInstanceError
from datetime import date
from pathlib import Path

import pytest

from lab.config import load_data_config, load_universe
from lab.paths import paths_for


def test_data_config_and_path_overrides(data_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = load_data_config(data_root)
    assert config.window_start == date(2026, 5, 30)
    assert config.holdout_start == date(2026, 7, 1)
    assert config.datasets == ("klines_1m", "mark_1m", "funding", "metrics_5m")
    assert (config.hyblock_dir, config.hyblock_drive_folder_id, config.hyblock_coins) == (None, None, {})
    assert load_universe(data_root).symbols == ("BTCUSDT", "ETHUSDT")
    with pytest.raises(FrozenInstanceError):
        config.workers = 1
    paths = paths_for(data_root)
    assert paths.data_dir == (data_root / "market").resolve()
    assert paths.locked_dir == (data_root / "locked").resolve()
    assert paths.data_quality_report == data_root / "state" / "data_quality.md"
    monkeypatch.delenv("LAB_DATA_DIR")
    monkeypatch.delenv("LAB_LOCKED_DIR")
    paths = paths_for(data_root)
    assert paths.data_dir == (data_root / paths.config.data_dir).resolve()
    assert paths.locked_dir == (data_root / paths.config.locked_dir).resolve()


def test_hyblock_config_and_universe_validation(data_root: Path, hyblock_source: Path) -> None:
    path = data_root / "config" / "data.toml"
    text = path.read_text(encoding="utf-8")
    config = load_data_config(data_root)
    assert config.datasets[4:] == (
        "hb_liquidation", "hb_liq_levels_count", "hb_liq_levels_size",
        "hb_liquidation_levels", "hb_liquidation_heatmap",
        "hb_open_interest", "hb_open_interest_delta",
        "hb_buy_volume", "hb_sell_volume", "hb_volume_delta",
        "hb_best_bid_ask", "hb_bid_ask", "hb_bid_ask_delta",
        "hb_bid_ask_ratio", "hb_bid_ask_spread",
        "hb_funding_rate", "hb_global_accounts", "hb_top_trader_accounts",
        "hb_top_trader_positions", "hb_whale_retail_delta",
    )
    assert config.hyblock_dir == hyblock_source.name and config.hyblock_drive_folder_id == "test-folder"
    assert config.hyblock_coins == {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}
    path.write_text(text.replace('ETH = "ETHUSDT"', 'ETH = "SOLUSDT"'), encoding="utf-8")
    with pytest.raises(ValueError, match="hyblock.coins: SOLUSDT"):
        load_data_config(data_root)


@pytest.mark.parametrize(("old", "new", "message"), [
    ('research_end = "2026-05-31"', 'research_end = "2026-07-01"', "Zones must satisfy"),
    ('start = "2026-05-30"', 'start = "2026-06-01"', "Zones must satisfy"),
    ('end = "2026-07-02"', 'end = "2026-06-30"', "Zones must satisfy"),
    ('holdout_start = "2026-07-01"', 'holdout_start = "2026-07-02"', "day after"),
    ('validation_end = "2026-06-30"', 'validation_end = "2026-06-29"', "day after"),
    ('workers = 3', 'workers = 0', "workers must be >= 1"),
    ('"metrics_5m"', '"unknown"', "Unknown dataset"),
    ('start = "2026-05-30"', 'start = "not-a-date"', "ISO calendar date"),
])
def test_invalid_data_config(data_root: Path, old: str, new: str, message: str) -> None:
    path = data_root / "config" / "data.toml"
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_data_config(data_root)


def test_holdout_must_start_on_first_of_month(data_root: Path) -> None:
    path = data_root / "config" / "data.toml"
    text = path.read_text(encoding="utf-8").replace('validation_end = "2026-06-30"', 'validation_end = "2026-06-29"')
    path.write_text(text.replace('holdout_start = "2026-07-01"', 'holdout_start = "2026-06-30"'), encoding="utf-8")
    with pytest.raises(ValueError, match="first day of a month"):
        load_data_config(data_root)


@pytest.mark.parametrize("symbols", [
    '["BTCUSDT", "BTCUSDT"]', '["btcusdt"]', '["BTCUSD"]', '["BTC-USDT"]', '[1]',
])
def test_invalid_universe(data_root: Path, symbols: str) -> None:
    (data_root / "config" / "universe.toml").write_text(
        f'selected_on = "2026-11-16"\nsymbols = {symbols}\n', encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_universe(data_root)
