from collections.abc import Iterator
from datetime import UTC, datetime
import hashlib
from io import BytesIO
from pathlib import Path
import shutil
import tempfile
from typing import Any
from uuid import uuid4
from zipfile import ZipFile

import pytest

from lab.config import GateProfile, load_gate_profile
from lab.gate import evaluate
from lab.schemas import HypothesisCard, Metrics, ResultCard, RunRecord, Spec, StressMetrics
from lab.store import read_json


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def tmp_path() -> Iterator[Path]:
    parent = Path(tempfile.gettempdir()).resolve() / "hyblock-native-tests"
    parent.mkdir(parents=True, exist_ok=True)
    container = parent / uuid4().hex
    path = container / "root"
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        shutil.rmtree(container)


@pytest.fixture
def tmp_root(tmp_path: Path) -> Path:
    shutil.copytree(PROJECT_ROOT / "config", tmp_path / "config")
    (tmp_path / "config" / "native.toml").unlink(missing_ok=True)
    (tmp_path / "research").mkdir()
    (tmp_path / "state").mkdir()
    return tmp_path


@pytest.fixture
def native_root(tmp_root: Path) -> Path:
    (tmp_root / "config" / "native.toml").write_text(
        '[paths]\ndata_dir = "market"\nlocked_dir = "locked"\n'
        '[evaluation]\nmode = "retrospective_archive"\n'
        'gate_policy = "practical_historical_v1"\n'
        'max_drawdown = 0.25\nmax_gross_exposure = 1.0\n', encoding="utf-8",
    )
    return tmp_root


@pytest.fixture
def card_data() -> dict[str, Any]:
    return read_json(PROJECT_ROOT / "templates" / "hypothesis_card.example.json")


@pytest.fixture
def draft(card_data: dict[str, Any]) -> HypothesisCard:
    return HypothesisCard.model_validate(card_data)


@pytest.fixture
def spec() -> Spec:
    example = Spec.model_validate(read_json(PROJECT_ROOT / "templates" / "spec.example.json"))
    return example.model_copy(update={"evidence_protocol": None})


@pytest.fixture
def gate_profile(tmp_root: Path) -> GateProfile:
    return load_gate_profile(tmp_root)


@pytest.fixture
def research_metrics() -> Metrics:
    return Metrics(net_return=0.2, sharpe=2.0, max_drawdown=0.12, trades=80)


@pytest.fixture
def validation_metrics() -> Metrics:
    return Metrics(
        net_return=0.123, sharpe=1.45, max_drawdown=0.1, trades=40,
        ex_best_month_net_return=0.04,
    )


@pytest.fixture
def stress_metrics() -> StressMetrics:
    return StressMetrics(cost_stress_net_return=0.08, delay_net_return=0.08)


@pytest.fixture
def run_record(research_metrics: Metrics) -> RunRecord:
    return RunRecord(
        run_id="R-000001", ts=datetime(2026, 11, 16, 12, tzinfo=UTC),
        hypothesis_id="H-0001", spec_version=1, variant_id="p01", zone="research",
        symbols=["BTCUSDT"], timeframe="1h",
        period_start=datetime(2025, 1, 1, tzinfo=UTC),
        period_end=datetime(2026, 1, 1, tzinfo=UTC),
        harness_hash="fixture-harness", data_snapshot="fixture-data-v1", status="ok",
        metrics=research_metrics, trial_number=1,
    )


@pytest.fixture
def result_card(
    research_metrics: Metrics, validation_metrics: Metrics,
    stress_metrics: StressMetrics, gate_profile: GateProfile,
) -> ResultCard:
    return ResultCard(
        result_id="RC-0001", created=datetime(2026, 11, 16, 12, tzinfo=UTC),
        hypothesis_id="H-0001", spec_version=1, variant_id="p01",
        run_ids=["R-000001", "R-000002"], research=research_metrics,
        validation=validation_metrics, stress=stress_metrics,
        gate=evaluate(research_metrics, validation_metrics, stress_metrics, gate_profile, "default"),
        trials_at_time=2,
    )


@pytest.fixture
def screened_result(result_card: ResultCard, gate_profile: GateProfile) -> ResultCard:
    research = result_card.research.model_copy(update={"net_return": -0.02, "sharpe": -0.4})
    return result_card.model_copy(update={
        "run_ids": result_card.run_ids[:1], "research": research, "validation": None, "stress": None,
        "gate": evaluate(research, None, None, gate_profile, "default"), "trials_at_time": 1,
    })


@pytest.fixture
def data_root(tmp_root: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    system = tmp_root / "config" / "system.toml"
    system.write_text(system.read_text(encoding="utf-8")
                      .replace('"H:/algoritmic_hyblock_data"', '"market"')
                      .replace('"H:/algoritmic_hyblock_locked"', '"locked"'), encoding="utf-8")
    monkeypatch.setenv("LAB_DATA_DIR", str(tmp_root / "market"))
    monkeypatch.setenv("LAB_LOCKED_DIR", str(tmp_root / "locked"))
    (tmp_root / "config" / "universe.toml").write_text(
        'selected_on = "2026-11-16"\nsymbols = ["BTCUSDT", "ETHUSDT"]\n', encoding="utf-8",
    )
    (tmp_root / "config" / "data.toml").write_text('''
[window]
start = "2026-05-30"
end = "2026-07-02"
[zones]
research_end = "2026-05-31"
validation_end = "2026-06-30"
holdout_start = "2026-07-01"
[datasets]
enabled = ["klines_1m", "mark_1m", "funding", "metrics_5m"]
[download]
archive_url = "https://archive.invalid/um"
rest_url = "https://rest.invalid"
workers = 3
timeout_seconds = 60
retries = 0
'''.lstrip(), encoding="utf-8")
    return tmp_root


@pytest.fixture
def hyblock_source(data_root: Path) -> Path:
    from lab.data.hyblock_schema import HYBLOCK_ENDPOINTS

    path = data_root / "config" / "data.toml"
    datasets = ", ".join(f'"{spec.dataset}"' for spec in HYBLOCK_ENDPOINTS.values())
    text = path.read_text(encoding="utf-8").replace('"metrics_5m"]', f'"metrics_5m", {datasets}]')
    path.write_text(text + '''
[hyblock]
source_dir = "archive"
drive_folder_id = "test-folder"
coins = { BTC = "BTCUSDT", ETH = "ETHUSDT" }
''', encoding="utf-8")
    source = data_root / "archive"
    source.mkdir()
    return source


class FakeFetch:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.calls: list[str] = []

    def __call__(self, url: str) -> bytes:
        from lab.data.download import NotFound

        self.calls.append(url)
        if url not in self.files:
            raise NotFound(url)
        return self.files[url]

    def add_zip(self, url: str, csv: str) -> None:
        filename = url.rsplit("/", 1)[-1]
        buffer = BytesIO()
        with ZipFile(buffer, "w") as archive:
            archive.writestr(filename.removesuffix(".zip") + ".csv", csv)
        payload = buffer.getvalue()
        self.files[url] = payload
        self.files[url + ".CHECKSUM"] = f"{hashlib.sha256(payload).hexdigest()}  {filename}\n".encode()


@pytest.fixture
def fake_fetch() -> FakeFetch:
    return FakeFetch()


@pytest.fixture
def candle_row():
    def row(ts: int, close: float = 100, high: float = 101, low: float = 99, volume: float = 1) -> str:
        return f"{ts},100,{high},{low},{close},{volume},{ts + 59_999},1000,10,0.5,500,0\n"

    return row


@pytest.fixture
def write_month(data_root: Path):
    from datetime import date

    from lab.config import load_data_config
    from lab.data.convert import write_parquet
    from lab.paths import paths_for

    def write(dataset, symbol, month, frame):
        paths = paths_for(data_root)
        base = paths.locked_dir if date.fromisoformat(month + "-01") >= load_data_config(data_root).holdout_start else paths.data_dir
        path = base / "parquet" / dataset / symbol / f"{month}.parquet"
        write_parquet(frame, path)
        return path

    return write


@pytest.fixture
def harness_root(data_root: Path) -> Path:
    """Seventy synthetic days, including a locked month, with no real data access."""
    from datetime import date

    import numpy as np
    import pandas as pd

    from lab.data.convert import SCHEMAS, midnight_ms, month_starts, write_parquet
    from lab.data.manifest import ManifestEntry, append_entry
    from lab.paths import paths_for
    from lab.store import atomic_write_json
    from lab.timeutil import utcnow

    config_path = data_root / "config" / "data.toml"
    config_path.write_text(config_path.read_text(encoding="utf-8")
                           .replace('start = "2026-05-30"', 'start = "2026-04-23"')
                           .replace('research_end = "2026-05-31"', 'research_end = "2026-05-15"'),
                           encoding="utf-8")
    paths = paths_for(data_root)
    rng = np.random.default_rng(1701)
    times = np.arange(midnight_ms(date(2026, 4, 23)), midnight_ms(date(2026, 7, 2)), 60_000)
    months = list(month_starts(date(2026, 4, 23), date(2026, 7, 1)))
    for s, symbol in enumerate(("BTCUSDT", "ETHUSDT")):
        prices = (100 + s * 100) * np.exp(np.cumsum(rng.normal(0, 0.00015, len(times) + 1)))
        frame = pd.DataFrame({"ts": times, "open": prices[:-1], "close": prices[1:],
                              "high": np.maximum(prices[:-1], prices[1:]) * 1.0001,
                              "low": np.minimum(prices[:-1], prices[1:]) * 0.9999,
                              "volume": 10.0, "quote_volume": 1000.0, "trades": 10,
                              "taker_buy_volume": 5.0, "taker_buy_quote_volume": 500.0})
        funding_ts = times[::480]
        metric_ts = times[::5]
        data = {
            "klines_1m": frame,
            "mark_1m": frame[["ts", "open", "high", "low", "close"]],
            "funding": pd.DataFrame({"ts": funding_ts, "funding_interval_hours": 8,
                                     "funding_rate": 0.0003 * np.sin(np.arange(len(funding_ts))),
                                     "source": "synthetic"}),
            "metrics_5m": pd.DataFrame({"ts": metric_ts, "available_ts": metric_ts + 300_000,
                                        "oi": 100.0, "oi_value": 10000.0,
                                        "top_account_ls_ratio": 1.0, "top_position_ls_ratio": 1.1,
                                        "global_account_ls_ratio": 1.2, "taker_buy_sell_ratio": 1.3}),
        }
        for dataset, values in data.items():
            values = values.astype(SCHEMAS[dataset])
            for month in months:
                month_name = month.strftime("%Y-%m")
                selected = values.loc[pd.to_datetime(values.ts, unit="ms", utc=True).dt.strftime("%Y-%m") == month_name]
                locked = month >= date(2026, 7, 1)
                base = paths.locked_dir if locked else paths.data_dir
                target = base / "parquet" / dataset / symbol / f"{month_name}.parquet"
                write_parquet(selected, target)
                append_entry(paths.data_dir / "manifest.jsonl", ManifestEntry(
                    dataset=dataset, symbol=symbol, month=month_name, zone_dir="locked" if locked else "data",
                    path=str(target), rows=len(selected), first_ts=int(selected.ts.min()),
                    last_ts=int(selected.ts.max()), sources=["synthetic"], missing_days=[],
                    checksum_ok=True, written_at=utcnow(),
                ))
    bracket = {"bracketSeq": 1, "bracketNotionalFloor": 0, "bracketNotionalCap": 1e12,
               "bracketMaintenanceMarginRate": 0.004, "cumFastMaintenanceAmount": 0,
               "minOpenPosLeverage": 1, "maxOpenPosLeverage": 75}
    atomic_write_json(paths.data_dir / "meta" / "brackets_2026-11-16.json", {
        "symbols": [{"symbol": symbol, "riskBrackets": [bracket]}
                    for symbol in ("BTCUSDT", "ETHUSDT")],
    })
    return data_root


@pytest.fixture
def bars_factory():
    import numpy as np
    import pandas as pd

    from lab.harness.api import StrategyContext
    from lab.harness.bars import Bars, period_ms

    def make(opens, *, close=None, low=None, high=None, mark_low=None, mark_high=None,
             funding=None, start=0, timeframe="1h"):
        array = np.asarray(opens, dtype=float)
        if array.ndim == 1:
            array = array[:, None]
        symbols = ("BTCUSDT", "ETHUSDT")[:array.shape[1]]
        period = period_ms(timeframe)
        index = pd.Index(start + np.arange(len(array), dtype="int64") * period, name="ts")
        def frame(values):
            return pd.DataFrame(np.asarray(values, dtype=float).reshape(array.shape), index=index, columns=symbols)
        open_frame = frame(array)
        ctx = StrategyContext(
            symbols=symbols, timeframe=timeframe, period_ms=period, index=index,
            bar_close_ts=pd.Series(index.to_numpy() + period, index=index), open=open_frame,
            close=frame(array if close is None else close), low=frame(array if low is None else low),
            high=frame(array if high is None else high), mark_close=open_frame.copy(),
            **{name: frame(np.zeros_like(array)) for name in (
                "volume", "quote_volume", "trades", "taker_buy_volume", "taker_buy_quote_volume",
            )},
        )
        return Bars(ctx, frame(np.full_like(array, np.nan) if mark_low is None else mark_low),
                    frame(np.full_like(array, np.nan) if mark_high is None else mark_high),
                    pd.DataFrame(funding or [], columns=["ts", "symbol", "funding_rate"]))
    return make


@pytest.fixture
def brackets():
    return {symbol: [{"bracketNotionalFloor": 0, "bracketNotionalCap": 1e12,
                      "bracketMaintenanceMarginRate": 0.004, "cumFastMaintenanceAmount": 0,
                      "maxOpenPosLeverage": 75}] for symbol in ("BTCUSDT", "ETHUSDT")}


@pytest.fixture
def trading(tmp_root: Path):
    from lab.config import load_system_config

    return load_system_config(tmp_root).trading
