"""Bind a measured variant to its executable, protocol and partitioned market data."""

from dataclasses import asdict, dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys

import numpy
import pandas
import pyarrow
import pydantic

from lab.config import load_data_config, load_system_config
from lab.data.catalog import split_dataset
from lab.data.convert import month_starts
from lab.data.manifest import file_digest, read_latest
from lab.paths import paths_for
from lab.policy import evaluation_context, load_evaluation_policy
from lab.schemas import ResultCard, RunRecord, Spec
from lab.store import atomic_write_json, read_json


def digest(value) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _engine_id() -> str:
    lab = Path(__file__).resolve().parents[1]
    sources = [*lab.glob("harness/*.py"), *lab.glob("data/*.py"),
               *(lab / name for name in ("config.py", "schemas.py", "gate.py", "paths.py", "timeutil.py", "policy.py"))]
    evidence = lab / "evidence.py"
    if evidence.is_file():
        sources.append(evidence)
    worker = lab / "native" / "worker.py"
    if worker.is_file():
        sources.append(worker)
    return digest({p.relative_to(lab).as_posix(): file_digest(p) for p in sources})


_LOADED_ENGINE = _engine_id()


def _stamp(path: Path) -> tuple[int, ...]:
    info = path.stat()
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


@lru_cache(maxsize=8192)
def _observed_digest(path: Path, stamp: tuple[int, ...]) -> str:
    result = file_digest(path)
    if _stamp(path) != stamp:
        raise ValueError(f"Doğrulama sırasında Parquet değişti: {path.name}")
    return result


@dataclass
class Package:
    identity: str
    files: dict[Path, tuple[bool, str]]
    locked_partitions: dict[str, str]
    release_id: str

    def variant(self, variant_id: str, params: dict) -> str:
        return digest([self.identity, variant_id, params])

    def verify_files(self, *, locked: bool) -> dict[Path, tuple[int, ...]]:
        """Hash each participating file once per process and observed file version."""
        stamps = {}
        for path, (is_locked, expected) in self.files.items():
            if is_locked and not locked:
                continue
            stamps[path] = _stamp(path)
            if _observed_digest(path, stamps[path]) != expected:
                raise ValueError(f"Parquet içeriği mühürlü manifestle uyuşmuyor: {path.name}")
        return stamps


def confirm_reads(stamps: dict[Path, tuple[int, ...]]) -> None:
    if any(_stamp(path) != before for path, before in stamps.items()):
        raise ValueError("Ölçüm sırasında piyasa verisi değişti.")


def save_locked_commitment(root: Path, hid: str, partitions: dict[str, str]) -> str:
    identity = digest(partitions)
    path = paths_for(root).hypothesis_dir(hid) / f"locked-manifest-{identity}.json"
    if not path.is_file():
        atomic_write_json(path, partitions)
    elif read_json(path) != partitions:
        raise ValueError("Mühürlü veri manifestinin içeriği değişmiş.")
    return identity


def locked_commitment(root: Path, row: RunRecord) -> dict[str, str]:
    if not row.locked_manifest_id:
        raise ValueError("Kilitli veri manifesti adaya bağlı değil. Yeni doğrulama gerekli.")
    path = paths_for(root).hypothesis_dir(row.hypothesis_id) / f"locked-manifest-{row.locked_manifest_id}.json"
    partitions = read_json(path)
    if digest(partitions) != row.locked_manifest_id:
        raise ValueError("Mühürlü veri manifestinin içeriği değişmiş.")
    return partitions


def freeze(root: Path, spec: Spec, source: str, symbols, datasets, timeframe: str,
           *, frozen_locked: dict[str, str] | None = None,
           engine_id: str | None = None) -> Package:
    paths = paths_for(root)
    data = load_data_config(root)
    system = load_system_config(root)
    manifest = read_latest(paths.data_dir / "manifest.jsonl")
    months = list(month_starts(data.window_start, data.window_end))
    files = {}
    opened = {}
    closed = {}
    for dataset in sorted({split_dataset(name)[0] for name in datasets}):
        for symbol in sorted(set(symbols)):
            for month in months:
                locked = month >= data.holdout_start
                key = (dataset, symbol, f"{month:%Y-%m}")
                base = paths.locked_dir if locked else paths.data_dir
                path = base / "parquet" / dataset / symbol / (key[2] + ".parquet")
                entry = manifest.get(key)
                if entry is None and not path.is_file():
                    continue  # Optional dataset/symbol pairs may have no data.
                if entry is None or entry.zone_dir != ("locked" if locked else "data") or not path.is_file():
                    raise ValueError(f"Veri manifesti veya aylık dosya eksik: {'/'.join(key)}")
                if not entry.parquet_sha256:
                    raise ValueError(f"Parquet içerik kimliği eksik: {'/'.join(key)}. lab data seal çalıştırın.")
                (closed if locked else opened)["/".join(key)] = entry.parquet_sha256
                files[path] = (locked, entry.parquet_sha256)
    if frozen_locked is None:
        frozen_locked = closed
    if load_evaluation_policy(root).historical and frozen_locked != closed:
        raise ValueError("Tarihsel adayın dondurulmuş veri sürümü değişti.")
    for key, expected in frozen_locked.items():
        if closed.get(key) != expected:
            raise ValueError(f"Adayın kilitli veri bölümü değişti: {key}")
    current_engine = _engine_id()
    if current_engine != _LOADED_ENGINE:
        raise ValueError("Yüklü ölçüm kodu diskteki sürümden farklı, süreci yeniden başlatın.")
    if engine_id is not None and (not isinstance(engine_id, str) or not engine_id):
        raise ValueError("Geçersiz ölçüm motoru kimliği.")
    engine = current_engine if engine_id is None else engine_id
    identity = digest({
        "format": 1, "spec": spec.model_dump(mode="json"), "strategy": source, "engine": engine,
        "runtime": [list(sys.version_info[:3]), numpy.__version__, pandas.__version__,
                    pyarrow.__version__, pydantic.__version__],
        "config": {name: file_digest(root / "config" / name)
                   for name in ("data.toml", "universe.toml", "gate.toml")},
        "trading": asdict(system.trading), "harness": asdict(system.harness),
        "brackets": file_digest(paths.data_dir / system.trading.brackets_file),
        "symbols": list(symbols), "datasets": list(datasets), "timeframe": timeframe,
        "open": opened, "locked_at_validation": frozen_locked,
        "evaluation": evaluation_context(root, spec),
    })
    return Package(identity, files, closed, digest([opened, closed]))


def validation_run(result: ResultCard, ledger: list[RunRecord]) -> RunRecord:
    rows = [row for row in ledger if row.run_id in result.run_ids and row.zone == "validation"
            and row.status == "ok" and (row.hypothesis_id, row.spec_version, row.variant_id)
            == (result.hypothesis_id, result.spec_version, result.variant_id)]
    if len(rows) != 1:
        raise ValueError(f"{result.result_id} için tekil doğrulama koşusu bulunamadı.")
    row = rows[0]
    if (not result.candidate_id or result.candidate_id != row.candidate_id or not row.datasets
            or result.validation != row.metrics or result.stress != row.stress
            or any(getattr(result, name) != getattr(row, name) for name in (
                "evaluation_mode", "gate_policy", "policy_id", "protocol_id", "split_id",
            ))):
        raise ValueError(f"{result.result_id} doğrulama kaydı adayla uyuşmuyor. Yeni doğrulama gerekli.")
    if result.evaluation_mode == "retrospective_archive":
        research = [item for item in ledger if item.run_id in result.run_ids and item.zone == "research"
                    and item.status == "ok" and item.candidate_id == row.candidate_id]
        if (len(research) != 1 or research[0].metrics != result.research
                or result.combined is None or result.combined != row.evaluation_metrics.get("combined")):
            raise ValueError(f"{result.result_id} araştırma veya birleşik risk kaydı adayla uyuşmuyor.")
    return row


def require_variant(package: Package, row: RunRecord) -> None:
    if package.variant(row.variant_id, row.params) != row.candidate_id:
        raise ValueError("Aday kimliği doğrulama koşusuyla uyuşmuyor. Yeni doğrulama gerekli.")


def approval(result: ResultCard, row: RunRecord) -> dict[str, str]:
    return {"result_id": result.result_id, "validation_run_id": row.run_id,
            "candidate_id": row.candidate_id, "result_sha256": digest(result.model_dump(mode="json"))}
