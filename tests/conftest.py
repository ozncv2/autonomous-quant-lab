from collections.abc import Iterator
from datetime import UTC, datetime
import hashlib
from io import BytesIO
from pathlib import Path
import shutil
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
    # Python 3.13 mode-0700 temp directories exclude the Windows sandbox token.
    parent = PROJECT_ROOT / ".pytest_cache" / "tmp"
    parent.mkdir(parents=True, exist_ok=True)
    path = parent / uuid4().hex
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path)


@pytest.fixture
def tmp_root(tmp_path: Path) -> Path:
    shutil.copytree(PROJECT_ROOT / "config", tmp_path / "config")
    (tmp_path / "research").mkdir()
    (tmp_path / "state").mkdir()
    return tmp_path


@pytest.fixture
def card_data() -> dict[str, Any]:
    return read_json(PROJECT_ROOT / "templates" / "hypothesis_card.example.json")


@pytest.fixture
def draft(card_data: dict[str, Any]) -> HypothesisCard:
    return HypothesisCard.model_validate(card_data)


@pytest.fixture
def spec() -> Spec:
    return Spec.model_validate(read_json(PROJECT_ROOT / "templates" / "spec.example.json"))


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
def data_root(tmp_root: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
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
