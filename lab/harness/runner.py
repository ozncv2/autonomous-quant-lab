"""Run strategy grids, publish evidence, and apply the existing acceptance gate."""

from copy import deepcopy
from contextlib import nullcontext
import ast
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
import hashlib
import importlib.util
from itertools import product
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
from uuid import uuid4

import numpy as np
import pandas as pd

from lab.config import load_data_config, load_gate_profile, load_system_config, load_universe
from lab.data.catalog import HYBLOCK_DATASETS, KNOWN_DATASETS, split_dataset
from lab.data.convert import SCHEMAS, month_starts, write_parquet
from lab.data.external import is_external
from lab.data.load import load, zone_range
from lab.data.manifest import read_latest
from lab.data.spool import concat_and_sort_hyblock, finalize_hyblock_frame
from lab.evidence import selection_trials
from lab.gate import best_result, eligible_result, evaluate
from lab.harness import candidate
from lab.harness.bar_cache import cached_bars
from lab.harness.bars import build_bars
from lab.harness.dsr import deflated_sharpe
from lab.harness.evidence import measure_sample
from lab.harness.leak import static_check, truncation_check
from lab.harness.metrics import daily_returns, zone_metrics
from lab.harness.simulate import InvalidWeights, align_weights, load_brackets, simulate
from lab.ids import next_id
from lab.paths import paths_for
from lab.policy import evaluation_context, load_evaluation_policy
from lab.registry import load_card, transition
from lab.schemas import Event, ImplementationNote, ResultCard, RunRecord, Spec, StressMetrics
from lab.status import write_status
from lab.store import FileLock, append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow


strategy_scope = nullcontext
strategy_validator = None


def _apply_measurement_journal(root, path):
    payload = read_json(path)
    operation = {key: payload[key] for key in ("rows", "result")}
    if payload.get("sha256") != candidate.digest(operation):
        raise ValueError("Native measurement journal content changed")
    rows = [RunRecord.model_validate(item) for item in operation["rows"]]
    if not rows or len(rows) > 2:
        raise ValueError("Invalid native measurement journal")
    first = rows[0]
    paths = paths_for(root)
    expected = paths.hypothesis_dir(first.hypothesis_id) / f".native-measurement-{first.candidate_id}.pending.json"
    if path != expected or any(
        (row.hypothesis_id, row.spec_version, row.variant_id, row.candidate_id, row.trial_number)
        != (first.hypothesis_id, first.spec_version, first.variant_id, first.candidate_id, first.trial_number)
        or row.evaluation_mode != "retrospective_archive" for row in rows
    ) or len({row.run_id for row in rows}) != len(rows):
        raise ValueError("Native measurement journal identity mismatch")
    result = ResultCard.model_validate(operation["result"]) if operation["result"] else None
    if result is not None:
        if result.run_ids != [row.run_id for row in rows] or result.candidate_id != first.candidate_id:
            raise ValueError("Native result and journal runs disagree")
        if result.validation is not None:
            candidate.validation_run(result, rows)
        elif len(rows) != 1 or rows[0].metrics != result.research or result.research.net_return > 0:
            raise ValueError("Invalid cached research screen")
    existing = {item["run_id"]: RunRecord.model_validate(item) for item in read_jsonl(paths.ledger)}
    for row in rows:
        if row.run_id in existing and existing[row.run_id] != row:
            raise ValueError("Reserved native run ID was used by another measurement")
        if row.run_id not in existing:
            append_jsonl(paths.ledger, row)
    if result is not None:
        target = paths.results_dir(first.hypothesis_id) / f"{result.result_id}.json"
        if target.is_file() and ResultCard.model_validate(read_json(target)) != result:
            raise ValueError("Reserved native result ID was used by another measurement")
        if not target.is_file():
            atomic_write_json(target, result)
    path.unlink()


def _recover_measurements_locked(root):
    for path in sorted(paths_for(root).research.glob("H-*/.native-measurement-*.pending.json")):
        _apply_measurement_journal(root, path)


def recover_measurement_writes(root: Path) -> None:
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=load_system_config(root).loop.lock_stale_seconds):
        _recover_measurements_locked(root)


def _publish_native_measurement(root, rows, result):
    payload = {"rows": [row.model_dump(mode="json") for row in rows],
               "result": result.model_dump(mode="json") if result else None}
    path = paths_for(root).hypothesis_dir(rows[0].hypothesis_id) / f".native-measurement-{rows[0].candidate_id}.pending.json"
    atomic_write_json(path, {**payload, "sha256": candidate.digest(payload)})
    _apply_measurement_journal(root, path)


def _cached_native_measurements(root, spec, package):
    from lab.briefing_parts import load_results

    paths = paths_for(root)
    ledger = [RunRecord.model_validate(item) for item in read_jsonl(paths.ledger)]
    variants = dict(_variants(spec))
    expected = evaluation_context(root, spec)
    results, errors = {}, {}
    for result in load_results(paths, spec.hypothesis_id, spec.version):
        if result.variant_id not in variants or result.candidate_id != package.variant(result.variant_id, variants[result.variant_id]):
            raise ValueError("Cached measurement belongs to a different candidate")
        if any(getattr(result, name) != value for name, value in expected.items()):
            raise ValueError("Cached measurement policy or split changed")
        if result.validation is not None:
            candidate.validation_run(result, ledger)
        else:
            rows = [row for row in ledger if row.run_id in result.run_ids and row.zone == "research"
                    and row.status == "ok" and row.candidate_id == result.candidate_id]
            if len(rows) != 1 or rows[0].metrics != result.research or result.research.net_return > 0:
                raise ValueError("Cached research screen is not supported by its ledger")
        if result.variant_id in results:
            raise ValueError("Duplicate cached scientific candidate")
        results[result.variant_id] = result
    for variant, params in variants.items():
        if variant in results:
            continue
        rows = [row for row in ledger if row.hypothesis_id == spec.hypothesis_id and row.spec_version == spec.version
                and row.variant_id == variant and row.candidate_id == package.variant(variant, params)]
        failures = [row for row in rows if row.status in {"crash", "invalid"}]
        if failures and {row.zone for row in failures} == {"research", "validation"}:
            errors[variant] = failures[-1].error or "Recorded failed measurement"
    return results, errors


def recover_backtest(root: Path, hid: str) -> "BacktestOutcome | None":
    if not load_evaluation_policy(root).historical:
        return None
    recover_measurement_writes(root)
    card = load_card(root, hid)
    spec, _, source = _inputs(root, hid, allowed=("implemented", "gate_passed", "gate_failed"))
    if static_check(source, load_system_config(root).harness.timeframes, root=root):
        return None
    declarations = {}
    for node in ast.parse(source).body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name) and target.id in {"TIMEFRAME", "DATASETS", "SYMBOLS"}:
                    declarations[target.id] = ast.literal_eval(node.value)
    strategy = SimpleNamespace(**declarations)
    symbols, datasets, _ = _market_inputs(root, spec, strategy)
    package = candidate.freeze(root, spec, source, symbols, datasets, strategy.TIMEFRAME)
    package.verify_files(locked=False)
    cached, errors = _cached_native_measurements(root, spec, package)
    if set(cached) | set(errors) != {variant for variant, _ in _variants(spec)}:
        if card.status != "implemented":
            raise ValueError("Completed backtest is missing immutable measurement records")
        return None
    results = list(cached.values())
    status = "gate_passed" if eligible_result(results, spec.evidence_protocol) is not None else "gate_failed"
    if card.status == "implemented":
        transition(root, hid, status, "Recovered immutable backtest results", "harness")
    elif card.status != status:
        raise ValueError("Cached backtest verdict does not match the hypothesis status")
    return BacktestOutcome(0, results=results, errors=errors)


@dataclass(frozen=True)
class BacktestOutcome:
    exit_code: int
    results: list[ResultCard] = field(default_factory=list)
    violations: dict[str, list[str]] = field(
        default_factory=lambda: {"static": [], "runtime": [], "truncation": []})
    errors: dict[str, str] = field(default_factory=dict)


# Order in which violation kinds are reported (the first non-empty kind names the failure).
VIOLATION_KINDS = ("static", "runtime", "truncation")


def _inputs(root, hid, allowed=("implemented",)):
    card = load_card(root, hid)
    if card.status not in allowed:
        raise ValueError(f"{hid} must be in status {' or '.join(allowed)} (current status: {card.status})")
    version = card.current_spec_version
    if version is None:
        raise ValueError(f"{hid} has no current spec version")
    paths = paths_for(root)
    spec = Spec.model_validate(read_json(paths.spec_path(hid, version)))
    note = ImplementationNote.model_validate(read_json(paths.impl_note_path(hid, version)))
    if (spec.hypothesis_id != hid or spec.version != version
            or note.hypothesis_id != hid or note.spec_version != version):
        raise ValueError("Spec/implementation note does not match the card's current version")
    strategy_path = paths.hypothesis_dir(hid) / f"strategy_v{version}.py"
    return spec, strategy_path, strategy_path.read_text(encoding="utf-8")


def _import_strategy(path, source=None):
    name = f"lab_strategy_{uuid4().hex}"
    definition = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(definition)
    sys.modules[name] = module
    try:
        # Compile the same snapshot that passed the static check, even if a .pyc exists.
        if source is None:
            source = path.read_text(encoding="utf-8")
        compiled = compile(source, str(path), "exec", dont_inherit=True)
        with strategy_scope():
            exec(compiled, module.__dict__)
        if strategy_scope is not nullcontext:
            implementation = module.target_weights

            def guarded_weights(ctx, params):
                with strategy_scope():
                    return implementation(ctx, params)

            module.target_weights = guarded_weights
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _variants(spec):
    names = [parameter.name for parameter in spec.parameters]
    return [(f"p{i:02d}", dict(zip(names, values)))
            for i, values in enumerate(product(*(p.values for p in spec.parameters)), start=1)]


def _market_inputs(root, spec, strategy):
    symbols = getattr(strategy, "SYMBOLS", None)
    if symbols is None:
        symbols = spec.symbols if spec.symbols is not None else load_universe(root).symbols
    symbols = tuple(symbols)
    if not symbols or len(set(symbols)) != len(symbols):
        raise ValueError("Strategy must select a nonempty, unique symbol list")
    declared = list(getattr(strategy, "DATASETS", []))
    for entry in declared:
        dataset = split_dataset(entry)[0]
        if dataset not in KNOWN_DATASETS and not is_external(root, dataset):
            raise ValueError(f"Unknown dataset: {entry}")
    # Funding settlements are charged in every simulation, whether or not the signal uses funding.
    datasets = list(dict.fromkeys(["klines_1m", "mark_1m", "funding", *declared]))
    return symbols, datasets, "funding" in declared


def _data_range(root, allow_holdout):
    start, end = zone_range(root, "all_open")
    if allow_holdout:
        end = zone_range(root, "holdout")[1]
    return start, end


def hyblock_mmap_dir(root: Path) -> Path:
    native_runtime = root / ".native-runtime"
    if native_runtime.is_dir():
        return native_runtime / "tmp"
    for var in ("TMPDIR", "TEMP", "TMP"):
        value = os.environ.get(var)
        if value and Path(value).is_dir():
            return Path(value)
    return paths_for(root).data_dir / "cache" / "tmp"


def _attach_hyblock(root, bars, selections, start, end, allow_holdout):
    if not selections:
        return bars
    coins = set(load_data_config(root).hyblock_coins.values())
    symbols = [symbol for symbol in bars.ctx.symbols if symbol in coins]
    mmap_dir = hyblock_mmap_dir(root)
    raw = {}
    for dataset, exchanges in selections.items():
        selected = [None] if None in exchanges else exchanges
        cols = ["symbol", *SCHEMAS[dataset]]
        if len(selected) == 1:
            frame = load(
                root, dataset, symbols, start, end,
                allow_holdout=allow_holdout, exchange=selected[0],
                columns=cols, categorical_strings=True,
                mmap_dir=mmap_dir, order_by="available_ts",
            )
            frame = finalize_hyblock_frame(frame, cols, mmap_dir=mmap_dir)
        else:
            parts = [
                load(
                    root, dataset, symbols, start, end,
                    allow_holdout=allow_holdout, exchange=exchange,
                    columns=cols, categorical_strings=True,
                    mmap_dir=mmap_dir, order_by="available_ts",
                )
                for exchange in selected
            ]
            frame = concat_and_sort_hyblock(parts, cols, mmap_dir=mmap_dir)
            del parts
        raw[dataset] = frame
    return replace(bars, ctx=replace(bars.ctx, _hyblock=raw))


def _context(root, spec, strategy, *, allow_holdout=False):
    symbols, datasets, signal = _market_inputs(root, spec, strategy)
    start, end = _data_range(root, allow_holdout)
    market_datasets = []
    hyblock_selections = {}
    external_datasets = []
    for entry in datasets:
        dataset, exchange = split_dataset(entry)
        if dataset in HYBLOCK_DATASETS:
            hyblock_selections.setdefault(dataset, []).append(exchange)
        elif dataset not in KNOWN_DATASETS and is_external(root, dataset):
            external_datasets.append(dataset)
        else:
            market_datasets.append(dataset)

    def build():
        data = {dataset: load(root, dataset, symbols, start, end, allow_holdout=allow_holdout)
                for dataset in market_datasets}
        return build_bars(data, symbols, strategy.TIMEFRAME, start, end, funding_signal=signal)

    if allow_holdout:
        bars = build()
    else:
        bars = cached_bars(root, paths_for(root).data_dir / "cache" / "bars", market_datasets, symbols,
                           strategy.TIMEFRAME, start, end, signal, build)
    bars = _attach_hyblock(root, bars, hyblock_selections, start, end, allow_holdout)
    if external_datasets:
        raw = {dataset: load(root, dataset, symbols, start, end, allow_holdout=allow_holdout)
               .sort_values("available_ts", kind="stable", ignore_index=True) for dataset in external_datasets}
        bars = replace(bars, ctx=replace(bars.ctx, _external=raw))
    return bars, datasets


def _runtime_check(strategy, ctx, params, leverage) -> list[str]:
    """Run the strategy once on the full context and report crashes or contract violations."""
    try:
        weights, _ = align_weights(strategy.target_weights(ctx.copy(), deepcopy(params)),
                                   ctx.index, ctx.symbols)
    except Exception as error:
        return [f"full context raised {type(error).__name__}: {error}"]
    values = weights.to_numpy()
    if not np.isfinite(values).all():
        return ["weights contain infinite values"]
    gross = np.abs(values).sum(axis=1)
    if (gross > leverage + 1e-9).any():
        worst = int(np.argmax(gross))
        return [f"account leverage {gross[worst]:.4f} exceeds spec.leverage={leverage} "
                f"at bar {int(ctx.index[worst])}"]
    return []


def _checks(root, hid, allowed=("implemented",), *, freeze_candidate=False):
    spec, path, source = _inputs(root, hid, allowed)
    config = load_system_config(root)
    violations = {"static": static_check(source, config.harness.timeframes, root=root),
                  "runtime": [], "truncation": []}
    policy = load_evaluation_policy(root)
    if policy.historical and spec.leverage > policy.max_gross_exposure:
        violations["static"].append("Spec leverage exceeds historical gross exposure limit")
    if policy.historical and spec.evidence_protocol is None:
        violations["static"].append("Historical candidate requires an evidence protocol")
    if violations["static"]:
        return spec, None, None, [], violations, None
    strategy = _import_strategy(path, source)
    try:
        package = None
        if freeze_candidate:
            symbols, declared, _ = _market_inputs(root, spec, strategy)
            package = candidate.freeze(root, spec, source, symbols, declared, strategy.TIMEFRAME)
            stamps = package.verify_files(locked=False)
        bars, datasets = _context(root, spec, strategy)
        if freeze_candidate:
            candidate.confirm_reads(stamps)
        variants = _variants(spec)
        for variant_id, params in variants:
            violations["runtime"].extend(
                f"{variant_id}: {message}"
                for message in _runtime_check(strategy, bars.ctx, params, spec.leverage)
            )
        if violations["runtime"]:
            return spec, strategy, bars, datasets, violations, package
        if policy.historical and strategy_validator is not None:
            violations["runtime"].extend(strategy_validator(root, spec, strategy, bars.ctx, variants))
            if violations["runtime"]:
                return spec, strategy, bars, datasets, violations, package
        for variant_id, params in variants:
            violations["truncation"].extend(
                f"{variant_id}: {message}" for message in truncation_check(
                    strategy, bars.ctx, params, config.harness.leak_cut_fractions,
                )
            )
        return spec, strategy, bars, datasets, violations, package
    except BaseException:
        sys.modules.pop(strategy.__name__, None)
        raise


def leakcheck(root: Path, hid: str) -> BacktestOutcome:
    # The developer runs this before marking the work done, so spec_ready is allowed too.
    _, strategy, _, _, violations, _ = _checks(root, hid, allowed=("spec_ready", "implemented"))
    if strategy is not None:
        sys.modules.pop(strategy.__name__, None)
    for messages in violations.values():
        for message in messages:
            print(message)
    clean = not any(violations.values())
    if clean:
        print(f"{hid}: leak checks passed")
    return BacktestOutcome(0 if clean else 2, violations=violations)


def harness_hash() -> str:
    lab_dir = Path(__file__).resolve().parents[1]
    files = [*lab_dir.glob("harness/*.py"), *lab_dir.glob("data/*.py"), lab_dir / "gate.py", lab_dir / "policy.py"]
    digest = hashlib.sha256()
    for path in sorted(files, key=lambda p: p.relative_to(lab_dir).as_posix()):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:16]


def data_snapshot(root, datasets, symbols, *, allow_holdout=False) -> str:
    paths = paths_for(root)
    names = {split_dataset(entry)[0] for entry in datasets}
    start, end = _data_range(root, allow_holdout)
    months = {month.strftime("%Y-%m") for month in month_starts(
        datetime.fromtimestamp(start / 1000, UTC).date(), datetime.fromtimestamp(end / 1000, UTC).date(),
    )}
    lines = []
    for entry in read_latest(paths.data_dir / "manifest.jsonl").values():
        if entry.dataset not in names or entry.symbol not in symbols or entry.month not in months:
            continue
        if entry.zone_dir == "locked" and not allow_holdout:
            continue
        base = paths.locked_dir if entry.zone_dir == "locked" else paths.data_dir
        if (base / "parquet" / entry.dataset / entry.symbol / f"{entry.month}.parquet").is_file():
            line = f"{entry.dataset}|{entry.symbol}|{entry.month}|{entry.rows}|{entry.last_ts}"
            if entry.source_fingerprint is not None:
                line += f"|{entry.source_fingerprint}"
            lines.append(line)
    return hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()[:16]


def _code_commit(root):
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                              text=True, check=True, timeout=10).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _event(root, hid, kind, message):
    config = load_system_config(root)
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        append_jsonl(paths.events, Event(ts=utcnow(), type=kind, actor="harness",
                                       hypothesis_id=hid, message=message))


def _record_variant(root, spec, variant_id, params, bars, metadata, metrics, stress, daily, status, error, profile):
    config = load_system_config(root)
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        historical = load_evaluation_policy(root).historical
        if historical:
            _recover_measurements_locked(root)
        ledger = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)]
        trial = max((row.trial_number for row in ledger), default=0) + 1
        first_id = next_id(root, "R")
        validation = metrics.get("validation")
        screened_out = status == "ok" and validation is None
        zones = ("research",) if screened_out else ("research", "validation")
        run_ids = []
        planned = []
        returns_path = None
        if status == "ok":
            target = paths.data_dir / config.harness.runs_dir / f"{first_id}.parquet"
            daily_frame = pd.concat([series.reset_index().assign(zone=zone)
                                     for zone, series in daily.items()], ignore_index=True)
            write_parquet(daily_frame[["date", "zone", "ret"]], target)
            returns_path = str(target)
        for number, zone in enumerate(zones, start=int(first_id[2:])):
            run_id = f"R-{number:06d}"
            start, end = zone_range(root, zone)
            row = RunRecord(
                run_id=run_id, ts=utcnow(), hypothesis_id=spec.hypothesis_id,
                spec_version=spec.version, variant_id=variant_id, params=params, zone=zone,
                symbols=list(bars.ctx.symbols), timeframe=bars.ctx.timeframe,
                period_start=datetime.fromtimestamp(start / 1000, UTC),
                period_end=datetime.fromtimestamp(end / 1000, UTC), **metadata,
                status=status, error=error, metrics=metrics.get(zone),
                evaluation_metrics={"combined": metrics["combined"]}
                    if zone == "validation" and metrics.get("combined") is not None else {},
                # Stress runs measure the validation zone only.
                stress=stress if zone == "validation" else None,
                returns_path=returns_path, trial_number=trial,
            )
            if historical:
                planned.append(row)
            else:
                append_jsonl(paths.ledger, row)
            ledger.append(row)
            run_ids.append(run_id)
        if status != "ok":
            if historical:
                _publish_native_measurement(root, planned, None)
            # ResultCard requires actual metrics; invalid/crashed trials stay in the ledger.
            return None
        verdict = evaluate(metrics["research"], validation, stress, profile, spec.gate_profile, spec.evidence_protocol,
                           policy=load_evaluation_policy(root), combined=metrics.get("combined"))
        result = ResultCard(
            result_id=next_id(root, "RC"), created=utcnow(), hypothesis_id=spec.hypothesis_id,
            spec_version=spec.version, variant_id=variant_id, run_ids=run_ids,
            candidate_id=metadata["candidate_id"],
            **{name: metadata.get(name) for name in (
                "evaluation_mode", "gate_policy", "policy_id", "protocol_id", "split_id",
            )},
            research=metrics["research"], validation=validation, combined=metrics.get("combined"), stress=stress,
            gate=verdict, deflated_sharpe=deflated_sharpe(daily.get("validation"), ledger),
            trials_at_time=len({row.trial_number for row in ledger}),
        )
        excluded = {"validation", "stress", "deflated_sharpe"} if screened_out else None
        if historical:
            _publish_native_measurement(root, planned, result)
        else:
            atomic_write_json(paths.results_dir(spec.hypothesis_id) / f"{result.result_id}.json",
                              result.model_dump(mode="json", exclude=excluded))
        return result


def _print_table(rows):
    print("variant | params | research return | validation return | Sharpe | max drawdown | trades | gate")
    for variant, params, result, error in rows:
        if result is None:
            print(f"{variant} | {params} | - | - | - | - | - | {error}")
            continue
        research, validation = result.research, result.validation
        if validation is None:
            print(f"{variant} | {params} | {research.net_return:.4%} | - | - | - | - | FAIL (research screen)")
            continue
        print(f"{variant} | {params} | {research.net_return:.4%} | {validation.net_return:.4%} | "
              f"{validation.sharpe:.3f} | {validation.max_drawdown:.4%} | {validation.trades} | "
              f"{'PASS' if result.gate.passed else 'FAIL'}")


def _execute_backtest_body(root: Path, hid: str, spec, strategy, bars, datasets, package) -> BacktestOutcome:
    config = load_system_config(root)
    profile = load_gate_profile(root, spec.gate_profile)
    policy = load_evaluation_policy(root)
    brackets = load_brackets(paths_for(root).data_dir / config.trading.brackets_file, bars.ctx.symbols)
    current_spec, _, current_source = _inputs(root, hid)
    if package.identity != candidate.freeze(
            root, current_spec, current_source, bars.ctx.symbols, datasets, bars.ctx.timeframe,
            frozen_locked=package.locked_partitions).identity:
        raise ValueError("Aday girdileri veri yüklenirken değişti. Yeniden doğrulama gerekli.")
    metadata = {"code_commit": _code_commit(root), "harness_hash": harness_hash(),
                "data_snapshot": data_snapshot(root, datasets, bars.ctx.symbols), "datasets": datasets,
                "market_release_id": package.release_id,
                **evaluation_context(root, spec),
                "locked_manifest_id": candidate.save_locked_commitment(root, hid, package.locked_partitions)}
    research_bounds = zone_range(root, "research")
    research_stop = bars.ctx.index.searchsorted(research_bounds[1], side="right")
    valuation_stop = research_stop + 1
    research_bars = replace(
        bars, ctx=bars.ctx.copy(valuation_stop), mark_low=bars.mark_low.iloc[:valuation_stop],
        mark_high=bars.mark_high.iloc[:valuation_stop],
    )
    protocol = spec.evidence_protocol
    paths = paths_for(root)
    trials = selection_trials(root, spec, (
        RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)
    )) if protocol is not None else 1
    results, errors, rows = [], {}, []
    cached, previous_errors = _cached_native_measurements(root, spec, package) if policy.historical else ({}, {})
    for variant_id, params in _variants(spec):
        if variant_id in cached:
            results.append(cached[variant_id])
            rows.append((variant_id, params, cached[variant_id], None))
            continue
        if variant_id in previous_errors:
            errors[variant_id] = previous_errors[variant_id]
            rows.append((variant_id, params, None, previous_errors[variant_id]))
            continue
        metrics, daily, stress, status, error = {}, {}, None, "ok", None
        try:
            research_ctx = bars.ctx.copy(research_stop)
            research_weights, _ = align_weights(
                strategy.target_weights(research_ctx, deepcopy(params)), research_ctx.index, research_ctx.symbols,
            )
            research_sim = simulate(research_bars, research_weights, brackets, config.trading, spec.leverage)
            metrics["research"] = zone_metrics(research_sim, *research_bounds)
            daily["research"] = daily_returns(research_sim, *research_bounds)
            if protocol is not None:
                metrics["research"].sample_evidence = measure_sample(
                    research_sim, daily["research"], research_bounds, protocol, trials,
                )
            screened_out = metrics["research"].net_return <= (0.0 if policy.historical else profile.research_net_return_min)
            if not screened_out:
                weights, _ = align_weights(
                    strategy.target_weights(bars.ctx.copy(), deepcopy(params)), bars.ctx.index, bars.ctx.symbols,
                )
                weights.iloc[:research_stop] = research_weights
                base = simulate(bars, weights, brackets, config.trading, spec.leverage)
                cost = simulate(bars, weights, brackets, config.trading, spec.leverage,
                                cost_multiplier=profile.cost_stress_multiplier)
                delay = simulate(bars, weights, brackets, config.trading, spec.leverage,
                                 extra_delay=profile.delay_bars)
                bounds = zone_range(root, "validation")
                metrics["validation"] = zone_metrics(base, *bounds)
                if policy.historical:
                    metrics["combined"] = zone_metrics(base, research_bounds[0], bounds[1])
                daily["validation"] = daily_returns(base, *bounds)
                if protocol is not None:
                    metrics["validation"].sample_evidence = measure_sample(
                        base, daily["validation"], bounds, protocol, trials,
                    )
                stress = StressMetrics(cost_stress_net_return=zone_metrics(cost, *bounds).net_return,
                                       delay_net_return=zone_metrics(delay, *bounds).net_return)
        except Exception as exception:
            status = "invalid" if isinstance(exception, InvalidWeights) else "crash"
            error = f"{type(exception).__name__}: {exception}"
            errors[variant_id] = error
            metrics, daily, stress = {}, {}, None
        variant_metadata = {**metadata, "candidate_id": package.variant(variant_id, params)}
        result = _record_variant(root, spec, variant_id, params, bars, variant_metadata,
                                 metrics, stress, daily, status, error, profile)
        if result is not None:
            results.append(result)
        rows.append((variant_id, params, result, error))
    passing = [result.result_id for result in results if result.gate.passed]
    selected = eligible_result(results, protocol)
    can_advance = selected is not None if protocol is not None else bool(passing)
    if selected is not None:
        reason = f"Pre-registered candidate: {selected.result_id} ({selected.variant_id})"
    elif passing and protocol is not None:
        reason = "Only control variants passed: " + ", ".join(passing)
    elif passing:
        reason = "Passing results: " + ", ".join(passing)
    elif results:
        best = best_result(results)
        reason = f"Best variant {best.variant_id}: failed {', '.join(best.gate.failed)}"
    else:
        reason = "No valid variants: " + "; ".join(f"{key}: {value}" for key, value in errors.items())
    transition(root, hid, "gate_passed" if can_advance else "gate_failed", reason, "harness")
    screened_count = sum(result.validation is None for result in results)
    message = f"Completed {len(rows)} variants, {len(errors)} errors, {screened_count} screened out"
    _event(root, hid, "harness_run", message)
    _event(root, hid, "gate_run", reason)
    write_status(root)
    _print_table(rows)
    print(message)
    return BacktestOutcome(0, results=results, errors=errors)


def run_backtest(root: Path, hid: str) -> BacktestOutcome:
    if load_evaluation_policy(root).historical:
        recover_measurement_writes(root)
    spec, strategy, bars, datasets, violations, package = _checks(root, hid, freeze_candidate=True)
    try:
        if any(violations.values()):
            paths = paths_for(root)
            atomic_write_json(paths.hypothesis_dir(hid) / f"leak_v{spec.version}.json", violations)
            kind = next(name for name in VIOLATION_KINDS if violations.get(name))
            reason = f"{kind} check failed: {violations[kind][0]}"
            transition(root, hid, "spec_ready", reason, "harness")
            _event(root, hid, "harness_run", reason)
            for messages in violations.values():
                for message in messages:
                    print(message)
            return BacktestOutcome(2, violations=violations)
        return _execute_backtest_body(root, hid, spec, strategy, bars, datasets, package)
    finally:
        if strategy is not None:
            sys.modules.pop(strategy.__name__, None)


def verify_and_backtest(root: Path, hid: str) -> BacktestOutcome:
    if load_evaluation_policy(root).historical:
        recover_measurement_writes(root)
    spec, strategy, bars, datasets, violations, package = _checks(
        root, hid, allowed=("spec_ready",), freeze_candidate=True
    )
    try:
        if any(violations.values()):
            paths = paths_for(root)
            atomic_write_json(paths.hypothesis_dir(hid) / f"leak_v{spec.version}.json", violations)
            for messages in violations.values():
                for message in messages:
                    print(message)
            return BacktestOutcome(2, violations=violations)
        if load_card(root, hid).status == "spec_ready":
            transition(root, hid, "implemented", "Trusted native leakcheck passed", "developer")
        return _execute_backtest_body(root, hid, spec, strategy, bars, datasets, package)
    finally:
        if strategy is not None:
            sys.modules.pop(strategy.__name__, None)
