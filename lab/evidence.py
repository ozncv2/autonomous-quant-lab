"""Trial accounting and the calendar boundaries of an independent final exam."""

from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path
from typing import Self

from pydantic import Field, model_validator

from lab.config import load_data_config, load_system_config, load_universe
from lab.paths import paths_for
from lab.schemas import Contract, RunRecord, Spec
from lab.store import FileLock, append_jsonl, read_jsonl
from lab.timeutil import utcnow


class Exploration(Contract):
    scan_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    start: date
    end: date
    trials: int = Field(ge=1, strict=True)
    description: str = Field(min_length=1)

    @model_validator(mode="after")
    def ordered_window(self) -> Self:
        if self.end < self.start:
            raise ValueError("Keşif bitiş tarihi başlangıçtan önce olamaz.")
        return self


class LoggedExploration(Exploration):
    recorded_at: datetime


def _explorations(root: Path) -> list[LoggedExploration]:
    path = paths_for(root).state / "explorations.jsonl"
    return [LoggedExploration.model_validate(row) for row in read_jsonl(path)]


def record_exploration(root: Path, scan: Exploration) -> None:
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=load_system_config(root).loop.lock_stale_seconds):
        for prior in _explorations(root):
            if prior.scan_id == scan.scan_id:
                if prior.model_dump(exclude={"recorded_at"}) != scan.model_dump():
                    raise ValueError(f"{scan.scan_id} farklı keşif içeriğiyle zaten kayıtlı.")
                return
        append_jsonl(paths.state / "explorations.jsonl", LoggedExploration(
            **scan.model_dump(), recorded_at=utcnow(),
        ))


def selection_trials(root: Path, spec: Spec, ledger: Iterable[RunRecord]) -> int:
    config = load_data_config(root)
    # Count a trial only once across its research/validation rows. Include the entire
    # registered grid from the first variant onward so iteration order gives no advantage.
    formal = set()
    current_arms = set()
    for row in ledger:
        if (row.zone not in ("research", "validation")
                or row.period_end.date() < config.window_start
                or row.period_start.date() > config.validation_end):
            continue
        formal.add(row.trial_number)
        if (row.hypothesis_id, row.spec_version) == (spec.hypothesis_id, spec.version):
            current_arms.add(row.variant_id)
    discoveries = sum(scan.trials for scan in _explorations(root)
                      if scan.start <= config.validation_end and config.window_start <= scan.end)
    return len(formal) + max(0, spec.param_combinations() - len(current_arms)) + discoveries


def check_holdout_window(
    root: Path, frozen_at: datetime, ledger: Iterable[RunRecord], *, require_complete: bool = True,
) -> None:
    config = load_data_config(root)
    start = config.evaluation_start or config.holdout_start
    end = config.window_end
    if load_universe(root).selected_on >= start:
        raise ValueError("İşlem evreni sınav başlamadan önce sabitlenmiş olmalı.")
    if frozen_at.date() >= start:
        raise ValueError("Aday sınav başlamadan önce onaylanmış olmalı.")
    for row in ledger:
        if row.period_start.date() <= end and start <= row.period_end.date():
            raise ValueError(f"Sınav dönemi önceki {row.zone} ölçümüyle çakışıyor ({row.run_id}).")
    if any(scan.start <= end and start <= scan.end for scan in _explorations(root)):
        raise ValueError("Sınav dönemi kayıtlı bir keşif taramasıyla çakışıyor.")
    if require_complete and utcnow().date() <= end:
        raise ValueError("İleri sınav dönemi henüz tamamlanmadı.")
