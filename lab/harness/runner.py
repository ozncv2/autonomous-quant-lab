"""Run strategy grids, publish evidence, and apply the existing acceptance gate."""

from copy import deepcopy
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
import hashlib
import importlib.util
from itertools import product
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import numpy as np
import pandas as pd

from lab.config import load_data_config, load_gate_profile, load_system_config, load_universe
from lab.data.catalog import HYBLOCK_DATASETS, KNOWN_DATASETS, split_dataset
from lab.data.convert import SCHEMAS, month_starts, write_parquet
from lab.data.load import load, zone_range
from lab.data.manifest import read_latest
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
from lab.registry import load_card, transition
from lab.schemas import Event, ImplementationNote, ResultCard, RunRecord, Spec, StressMetrics
from lab.status import write_status
from lab.store import FileLock, append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow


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
        exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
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
        if split_dataset(entry)[0] not in KNOWN_DATASETS:
            raise ValueError(f"Unknown dataset: {entry}")
    # Funding settlements are charged in every simulation, whether or not the signal uses funding.
    datasets = list(dict.fromkeys(["klines_1m", "mark_1m", "funding", *declared]))
    return symbols, datasets, "funding" in declared


def _data_range(root, allow_holdout):
    start, end = zone_range(root, "all_open")
    if allow_holdout:
        end = zone_range(root, "holdout")[1]
    return start, end


def _attach_hyblock(root, bars, selections, start, end, allow_holdout):
    if not selections:
        return bars
    coins = set(load_data_config(root).hyblock_coins.values())
    symbols = [symbol for symbol in bars.ctx.symbols if symbol in coins]
    raw = {}
    for dataset, exchanges in selections.items():
        selected = [None] if None in exchanges else exchanges
        if len(selected) == 1:
            frame = load(root, dataset, symbols, start, end, allow_holdout=allow_holdout, exchange=selected[0])
        else:
            frame = pd.concat([
                load(root, dataset, symbols, start, end, allow_holdout=allow_holdout, exchange=exchange)
                for exchange in selected
            ], ignore_index=True)
        frame = frame.loc[:, ["symbol", *SCHEMAS[dataset]]]
        strings = {name: "category" for name, dtype in frame.dtypes.items() if isinstance(dtype, pd.StringDtype)}
        frame = frame.astype(strings)
        if frame["available_ts"].is_monotonic_increasing:
            frame = frame.reset_index(drop=True)
        else:
            frame = frame.sort_values("available_ts", kind="stable", ignore_index=True)
        raw[dataset] = frame
    return replace(bars, ctx=replace(bars.ctx, _hyblock=raw))


def _context(root, spec, strategy, *, allow_holdout=False):
    symbols, datasets, signal = _market_inputs(root, spec, strategy)
    start, end = _data_range(root, allow_holdout)
    market_datasets = []
    hyblock_selections = {}
    for entry in datasets:
        dataset, exchange = split_dataset(entry)
        if dataset in HYBLOCK_DATASETS:
            hyblock_selections.setdefault(dataset, []).append(exchange)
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
    return _attach_hyblock(root, bars, hyblock_selections, start, end, allow_holdout), datasets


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
    violations = {"static": static_check(source, config.harness.timeframes),
                  "runtime": [], "truncation": []}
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
    files = [*lab_dir.glob("harness/*.py"), *lab_dir.glob("data/*.py"), lab_dir / "gate.py"]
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
        ledger = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)]
        trial = max((row.trial_number for row in ledger), default=0) + 1
        first_id = next_id(root, "R")
        validation = metrics.get("validation")
        screened_out = status == "ok" and validation is None
        zones = ("research",) if screened_out else ("research", "validation")
        run_ids = []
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
                # Stress runs measure the validation zone only.
                stress=stress if zone == "validation" else None,
                returns_path=returns_path, trial_number=trial,
            )
            append_jsonl(paths.ledger, row)
            ledger.append(row)
            run_ids.append(run_id)
        if status != "ok":
            # ResultCard requires actual metrics; invalid/crashed trials stay in the ledger.
            return None
        verdict = evaluate(metrics["research"], validation, stress, profile, spec.gate_profile, spec.evidence_protocol)
        result = ResultCard(
            result_id=next_id(root, "RC"), created=utcnow(), hypothesis_id=spec.hypothesis_id,
            spec_version=spec.version, variant_id=variant_id, run_ids=run_ids,
            candidate_id=metadata["candidate_id"],
            research=metrics["research"], validation=validation, stress=stress,
            gate=verdict, deflated_sharpe=deflated_sharpe(daily.get("validation"), ledger),
            trials_at_time=len({row.trial_number for row in ledger}),
        )
        excluded = {"validation", "stress", "deflated_sharpe"} if screened_out else None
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


def run_backtest(root: Path, hid: str) -> BacktestOutcome:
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
        config = load_system_config(root)
        profile = load_gate_profile(root, spec.gate_profile)
        brackets = load_brackets(paths_for(root).data_dir / config.trading.brackets_file, bars.ctx.symbols)
        current_spec, _, current_source = _inputs(root, hid)
        if package.identity != candidate.freeze(
                root, current_spec, current_source, bars.ctx.symbols, datasets, bars.ctx.timeframe,
                frozen_locked=package.locked_partitions).identity:
            raise ValueError("Aday girdileri veri yüklenirken değişti. Yeniden doğrulama gerekli.")
        metadata = {"code_commit": _code_commit(root), "harness_hash": harness_hash(),
                    "data_snapshot": data_snapshot(root, datasets, bars.ctx.symbols), "datasets": datasets,
                    "market_release_id": package.release_id,
                    "locked_manifest_id": candidate.save_locked_commitment(root, hid, package.locked_partitions)}
        research_bounds = zone_range(root, "research")
        research_stop = bars.ctx.index.searchsorted(research_bounds[1], side="right")
        # The extra row is for valuation and settlement at the first validation open.
        # The strategy receives only the research bars.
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
        for variant_id, params in _variants(spec):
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
                screened_out = metrics["research"].net_return <= profile.research_net_return_min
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
    finally:
        if strategy is not None:
            sys.modules.pop(strategy.__name__, None)
