"""Load the human-owned TOML configuration."""

from dataclasses import dataclass, field, fields
from datetime import date, timedelta
from pathlib import Path
import re
import tomllib
from typing import Any, TypeVar


@dataclass(frozen=True)
class PathConfig:
    research_dir: str
    state_dir: str
    schemas_dir: str
    status_file: str
    notes_file: str
    stop_file: str
    data_dir: str
    locked_dir: str


@dataclass(frozen=True)
class ModelConfig:
    analyst: str
    analyst_effort: str
    developer: str
    developer_effort: str
    auditor: str
    auditor_effort: str


@dataclass(frozen=True)
class AgentConfig:
    claude_command: str
    permission_mode: str
    timeout_minutes_analyst: int
    timeout_minutes_developer: int
    timeout_minutes_auditor: int
    max_consecutive_failures: int
    failure_pause_minutes: int
    rate_limit_pause_minutes: int
    analyst_tools: list[str]
    developer_tools: list[str]
    auditor_tools: list[str]
    disallowed_tools: list[str]


@dataclass(frozen=True)
class LoopConfig:
    status_interval_minutes: int
    git_commit_each_cycle: bool
    git_push_each_cycle: bool
    max_revisions_per_hypothesis: int
    similarity_threshold: float
    max_param_combos_per_spec: int
    lock_stale_seconds: int


@dataclass(frozen=True)
class TradingConfig:
    exchange: str
    initial_capital_usdt: float
    max_leverage: float
    taker_fee: float
    maker_fee: float
    slippage_bps: float
    liquidation_fee: float
    brackets_file: str


@dataclass(frozen=True)
class HarnessConfig:
    timeframes: list[str]
    leak_cut_fractions: list[float]
    runs_dir: str


@dataclass(frozen=True)
class UniverseConfig:
    min_median_daily_quote_volume_usdt: float
    liquidity_lookback_days: int


@dataclass(frozen=True)
class CodexConfig:
    draft_new_hypothesis: bool
    route_script: str
    model: str
    effort: str
    timeout_minutes: int
    example_hypothesis: str


@dataclass(frozen=True)
class MemoryConfig:
    curate_every_tours: int = 10


@dataclass(frozen=True)
class SystemConfig:
    paths: PathConfig
    models: ModelConfig
    agents: AgentConfig
    loop: LoopConfig
    trading: TradingConfig
    universe: UniverseConfig
    harness: HarnessConfig
    codex: CodexConfig
    memory: MemoryConfig = field(default_factory=MemoryConfig)


@dataclass(frozen=True)
class GateProfile:
    research_net_return_min: float
    validation_net_return_min: float
    validation_sharpe_min: float
    validation_to_research_sharpe_ratio_min: float
    max_drawdown_max: float
    trades_total_min: int
    trades_validation_min: int
    cost_stress_net_return_min: float
    cost_stress_multiplier: float
    delay_profit_retained_min: float
    delay_bars: int
    ex_best_month_net_return_min: float
    forward_duration_days: int


T = TypeVar("T")


def _required(data: dict[str, Any], key: str, prefix: str = "") -> Any:
    if key not in data:
        raise ValueError(f"Missing configuration key: {prefix}{key}")
    return data[key]


def _section(
    data: dict[str, Any], name: str, cls: type[T], **extra: Any
) -> T:
    section = _required(data, name)
    values = {
        field.name: _required(section, field.name, f"{name}.")
        for field in fields(cls)
        if field.name not in extra
    }
    return cls(**values, **extra)


def load_system_config(root: Path) -> SystemConfig:
    with (root / "config" / "system.toml").open("rb") as handle:
        data = tomllib.load(handle)
    return SystemConfig(
        paths=_section(data, "paths", PathConfig),
        models=_section(data, "models", ModelConfig),
        agents=_section(data, "agents", AgentConfig),
        loop=_section(data, "loop", LoopConfig),
        trading=_section(data, "trading", TradingConfig),
        universe=_section(data, "universe", UniverseConfig),
        harness=_section(data, "harness", HarnessConfig),
        codex=_section(data, "codex", CodexConfig),
        memory=MemoryConfig(**data.get("memory", {})),
    )


def load_gate_profile(root: Path, name: str = "default") -> GateProfile:
    with (root / "config" / "gate.toml").open("rb") as handle:
        data = tomllib.load(handle)
    profiles = _required(data, "profiles")
    if name not in profiles:
        raise KeyError(f"Unknown gate profile: {name}")
    duration = _required(_required(data, "forward"), "duration_days", "forward.")
    return _section(profiles, name, GateProfile, forward_duration_days=duration)


@dataclass(frozen=True)
class HoldoutThresholds:
    net_return_min: float
    max_drawdown_max: float


def load_holdout_thresholds(root: Path) -> HoldoutThresholds:
    with (root / "config" / "gate.toml").open("rb") as handle:
        return _section(tomllib.load(handle), "holdout", HoldoutThresholds)


@dataclass(frozen=True)
class DataConfig:
    window_start: date
    window_end: date
    research_end: date
    validation_end: date
    holdout_start: date
    datasets: tuple[str, ...]
    archive_url: str
    rest_url: str
    workers: int
    timeout_seconds: int
    retries: int
    evaluation_start: date | None = None
    hyblock_dir: str | None = None
    hyblock_drive_folder_id: str | None = None
    hyblock_coins: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class UniverseFile:
    selected_on: date
    symbols: tuple[str, ...]


def _date(value: Any, key: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as error:
        raise ValueError(f"{key} must be an ISO calendar date") from error


def load_data_config(root: Path) -> DataConfig:
    from lab.data.catalog import KNOWN_DATASETS

    with (root / "config" / "data.toml").open("rb") as handle:
        data = tomllib.load(handle)
    window = _required(data, "window")
    zones = _required(data, "zones")
    download = _required(data, "download")
    hyblock = data.get("hyblock", {})
    for key in ("source_dir", "drive_folder_id"):
        if key in hyblock and not isinstance(hyblock[key], str):
            raise ValueError(f"hyblock.{key} must be a string")
    coins = hyblock.get("coins", {})
    if not isinstance(coins, dict) or any(not isinstance(symbol, str) for symbol in coins.values()):
        raise ValueError("hyblock.coins must map coin names to universe symbols")
    if len(set(coins.values())) != len(coins):
        raise ValueError("hyblock.coins must map to distinct symbols")
    config = DataConfig(
        window_start=_date(_required(window, "start"), "window.start"),
        window_end=_date(_required(window, "end"), "window.end"),
        research_end=_date(_required(zones, "research_end"), "zones.research_end"),
        validation_end=_date(_required(zones, "validation_end"), "zones.validation_end"),
        holdout_start=_date(_required(zones, "holdout_start"), "zones.holdout_start"),
        datasets=tuple(_required(_required(data, "datasets"), "enabled")),
        evaluation_start=_date(zones["evaluation_start"], "zones.evaluation_start")
        if "evaluation_start" in zones else None,
        hyblock_dir=hyblock.get("source_dir"),
        hyblock_drive_folder_id=hyblock.get("drive_folder_id"),
        hyblock_coins=coins,
        **{key: _required(download, key, "download.") for key in (
            "archive_url", "rest_url", "workers", "timeout_seconds", "retries",
        )},
    )
    if not config.window_start <= config.research_end < config.validation_end < config.window_end:
        raise ValueError("Zones must satisfy start <= research_end < validation_end < end")
    if config.holdout_start != config.validation_end + timedelta(days=1):
        raise ValueError("holdout_start must be the day after validation_end")
    if config.holdout_start.day != 1:
        raise ValueError("holdout_start must be the first day of a month")
    if config.evaluation_start is not None and not config.holdout_start <= config.evaluation_start <= config.window_end:
        raise ValueError("evaluation_start must be within the locked window")
    if config.workers < 1:
        raise ValueError("download.workers must be >= 1")
    if config.timeout_seconds <= 0 or config.retries < 0:
        raise ValueError("download.timeout_seconds must be > 0 and retries must be >= 0")
    unknown = set(config.datasets) - KNOWN_DATASETS
    if unknown:
        raise ValueError(f"Unknown dataset names: {', '.join(sorted(unknown))}")
    if coins:
        unknown_symbols = set(coins.values()) - set(load_universe(root).symbols)
        if unknown_symbols:
            raise ValueError(f"Unknown symbols in hyblock.coins: {', '.join(sorted(unknown_symbols))}")
    return config


def load_universe(root: Path) -> UniverseFile:
    with (root / "config" / "universe.toml").open("rb") as handle:
        data = tomllib.load(handle)
    symbols = tuple(_required(data, "symbols"))
    if any(not isinstance(symbol, str) or not re.fullmatch(r"[0-9A-Z]+USDT", symbol)
           for symbol in symbols):
        raise ValueError("Universe symbols must match ^[0-9A-Z]+USDT$")
    if len(set(symbols)) != len(symbols):
        raise ValueError("Universe symbols must be unique")
    return UniverseFile(_date(_required(data, "selected_on"), "selected_on"), symbols)
