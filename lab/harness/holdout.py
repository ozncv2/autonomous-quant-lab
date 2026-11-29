"""Examine one gated variant on locked data and publish its final verdict."""

from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import Literal

from lab.briefing_parts import load_results
from lab.config import (
    HoldoutThresholds, SystemConfig, TradingConfig, load_data_config, load_holdout_thresholds,
    load_system_config,
)
from lab.data.catalog import split_dataset
from lab.data.convert import month_starts
from lab.data.load import zone_range
from lab.data.manifest import read_latest
from lab.evidence import check_holdout_window, selection_trials
from lab.fingerprint import fingerprint, similarity_tokens
from lab.gate import eligible_result
from lab.harness import candidate, runner
from lab.harness.leak import static_check, truncation_check
from lab.harness.evidence import measure_sample
from lab.harness.metrics import daily_returns, zone_metrics
from lab.harness.simulate import load_brackets, simulate
from lab.ids import next_id
from lab.paths import paths_for
from lab.registry import _transition_locked, load_card
from lab.schemas import (
    Contract, Event, EvidenceProtocol, GraveyardEntry, HypothesisCard, Metrics, ResultCard, RunRecord, Spec,
)
from lab.store import FileLock, append_jsonl, atomic_write_json, atomic_write_text, read_json, read_jsonl
from lab.timeutil import to_istanbul, utcnow


# Every simulation needs these for every symbol it trades.
CORE_DATASETS = {"klines_1m", "mark_1m", "funding"}


class HoldoutResult(RunRecord):
    zone: Literal["holdout"]
    status: Literal["ok"]
    metrics: Metrics
    result_id: str
    verdict: Literal["pass", "fail"]
    datasets: list[str]
    trading: TradingConfig
    zone_days: dict[str, int]
    variants_tested: int
    variants_passed: int


def _passes(metrics: Metrics, thresholds: HoldoutThresholds, protocol: EvidenceProtocol | None = None) -> bool:
    if not (metrics.net_return > thresholds.net_return_min and metrics.max_drawdown <= thresholds.max_drawdown_max):
        return False
    if protocol is None:
        return True
    sample = metrics.sample_evidence
    return (sample is not None and sample.observations >= protocol.holdout_min
            and sample.p_value is not None and sample.p_value <= protocol.family_alpha)


def _select_variant(results: list[ResultCard], spec: Spec) -> ResultCard:
    if spec.evidence_protocol is None:
        raise ValueError("İkinci sınav için önceden kayıtlı aday ve kanıt protokolü gerekli.")
    selected = eligible_result(results, spec.evidence_protocol)
    if selected is None:
        raise ValueError("İkinci sınav için önceden kaydedilmiş ve kapıyı geçen aday yok.")
    return selected


def _check_selection(root: Path, spec: Spec, result: ResultCard, ledger: list[RunRecord]) -> None:
    protocol = spec.evidence_protocol
    sample = result.validation.sample_evidence
    if (sample is None or sample.p_value is None
            or sample.p_value > protocol.family_alpha / max(sample.selection_trials, selection_trials(root, spec, ledger))):
        raise ValueError("Adayın doğrulama kanıtı güncel deneme sayısına göre yetersiz.")


def _spec_datasets(spec: Spec) -> list[str]:
    return [split_dataset(name.removeprefix("binance_um_"))[0] for name in spec.data_inputs]


def _check_coverage(root: Path, datasets: set[str], symbols: set[str]) -> None:
    paths = paths_for(root)
    config = load_data_config(root)
    months = [f"{month:%Y-%m}" for month in month_starts(config.holdout_start, config.window_end)]
    manifest = read_latest(paths.data_dir / "manifest.jsonl")
    # The loader skips a dataset a symbol never had (Hyblock covers two symbols): such a pair is not required.
    open_pairs = {(dataset, symbol) for (dataset, symbol, _), entry in manifest.items()
                  if entry.zone_dir == "data"}
    names = {split_dataset(entry)[0] for entry in datasets}
    keys = [(dataset, symbol, month) for dataset in sorted(names) for symbol in sorted(symbols)
            if dataset in CORE_DATASETS or (dataset, symbol) in open_pairs for month in months]
    missing = ["/".join(key) for key in keys if key not in manifest or manifest[key].zone_dir != "locked"]
    if missing:
        raise ValueError("Kilitli veri manifestinde eksik: " + ", ".join(missing))
    parquet = paths.locked_dir / "parquet"
    missing_files = [f"{dataset}/{symbol}/{month}" for dataset, symbol, month in keys
                     if not (parquet / dataset / symbol / f"{month}.parquet").is_file()]
    if missing_files:
        raise ValueError("Kilitli ay dosyası eksik: " + ", ".join(missing_files))


def _check_open(root: Path, config: SystemConfig, spec: Spec, strategy, params: dict) -> None:
    bars, _ = runner._context(root, spec, strategy)
    errors = runner._runtime_check(strategy, bars.ctx, params, spec.leverage)
    if not errors:
        errors = truncation_check(strategy, bars.ctx, params, config.harness.leak_cut_fractions)
    if errors:
        raise ValueError(f"İkinci sınav sızıntı kontrolü: {errors[0]}")


def candidate_for_audit(root: Path, hid: str, version: int) -> dict[str, str]:
    paths = paths_for(root)
    spec = Spec.model_validate(read_json(paths.spec_path(hid, version)))
    result = _select_variant(load_results(paths, hid, version), spec)
    spec, _, source = runner._inputs(root, hid, allowed=("gate_passed",))
    ledger = [RunRecord.model_validate(item) for item in read_jsonl(paths.ledger)]
    _check_selection(root, spec, result, ledger)
    row = candidate.validation_run(result, ledger)
    package = candidate.freeze(root, spec, source, row.symbols, row.datasets, row.timeframe,
                               frozen_locked=candidate.locked_commitment(root, row))
    candidate.require_variant(package, row)
    package.verify_files(locked=False)
    return candidate.approval(result, row)


def _measure(root: Path, hid: str, config: SystemConfig, validation: RunRecord) -> tuple[RunRecord, list[str]]:
    spec, path, source = runner._inputs(root, hid, allowed=("holdout_test",))
    errors = static_check(source, config.harness.timeframes)
    if errors:
        raise ValueError(f"İkinci sınav statik kontrolü: {errors[0]}")
    strategy = runner._import_strategy(path, source)
    try:
        symbols, datasets, _ = runner._market_inputs(root, spec, strategy)
        _check_coverage(root, set(datasets) | set(_spec_datasets(spec)), set(symbols) | set(spec.symbols or []))
        sealed = candidate.locked_commitment(root, validation)
        package = candidate.freeze(root, spec, source, symbols, datasets, strategy.TIMEFRAME,
                                   frozen_locked=sealed)
        candidate.require_variant(package, validation)
        params = validation.params
        stamps = package.verify_files(locked=True)
        _check_open(root, config, spec, strategy, params)
        brackets = load_brackets(paths_for(root).data_dir / config.trading.brackets_file, symbols)
        snapshot = runner.data_snapshot(root, datasets, symbols, allow_holdout=True)
        start, end = zone_range(root, "holdout")
        try:
            bars, _ = runner._context(root, spec, strategy, allow_holdout=True)
            weights = strategy.target_weights(bars.ctx.copy(), deepcopy(params))
            base = simulate(bars, weights, brackets, config.trading, spec.leverage)
            metrics = zone_metrics(base, start, end)
            metrics.sample_evidence = measure_sample(
                base, daily_returns(base, start, end), (start, end), spec.evidence_protocol, 1,
            )
        except Exception as error:
            # Errors enter shared logs. A strategy exception can include values from its context.
            raise RuntimeError(f"Kilitli veri hesabı tamamlanamadı ({type(error).__name__}).") from None
        candidate.confirm_reads(stamps)
        current_spec, _, current_source = runner._inputs(root, hid, allowed=("holdout_test",))
        current = candidate.freeze(root, current_spec, current_source, symbols, datasets, strategy.TIMEFRAME,
                                   frozen_locked=sealed)
        candidate.require_variant(current, validation)
        if package.release_id != current.release_id:
            raise ValueError("İkinci sınav sırasında veri sürümü değişti.")
        return RunRecord(
            run_id=next_id(root, "R"), ts=utcnow(), hypothesis_id=hid, spec_version=spec.version,
            variant_id=validation.variant_id, params=params, zone="holdout", symbols=list(symbols),
            timeframe=bars.ctx.timeframe, period_start=datetime.fromtimestamp(start / 1000, UTC),
            period_end=datetime.fromtimestamp(end / 1000, UTC),
            code_commit=runner._code_commit(root), harness_hash=runner.harness_hash(), data_snapshot=snapshot,
            candidate_id=validation.candidate_id, locked_manifest_id=validation.locked_manifest_id,
            market_release_id=package.release_id, datasets=datasets,
            status="ok", metrics=metrics, trial_number=validation.trial_number,
        ), datasets
    finally:
        sys.modules.pop(strategy.__name__, None)


def _freeze(root: Path, config: SystemConfig, thresholds: HoldoutThresholds, row: RunRecord,
            result: ResultCard, datasets: list[str], tested: int, passed: int, spec: Spec) -> HoldoutResult:
    if row.zone != "holdout" or row.metrics is None or row.status != "ok":
        raise ValueError(f"Geçersiz ikinci sınav kaydı {row.run_id}.")
    bounds = {zone: zone_range(root, zone) for zone in ("research", "validation", "holdout")}
    days = {zone: (end - start + 1) // 86_400_000 for zone, (start, end) in bounds.items()}
    return HoldoutResult(
        **row.model_dump(exclude={"datasets"}), result_id=result.result_id,
        verdict="pass" if _passes(row.metrics, thresholds, spec.evidence_protocol) else "fail",
        datasets=datasets, trading=config.trading, zone_days=days,
        variants_tested=tested, variants_passed=passed,
    )


def _demo_ready(card: HypothesisCard, spec: Spec, result: ResultCard, exam: HoldoutResult) -> str:
    strategy = f"strategy_v{spec.version}.py"
    params = json.dumps(exam.params, ensure_ascii=False) if exam.params else "parametresiz"
    t = exam.trading
    selection = "Tek sürüm geçti."
    if exam.variants_tested > 1:
        selection = (f"{exam.variants_tested} sürümden {exam.variants_passed} tanesi geçti. "
                     "Sınava önceden kaydedilen sıradaki ilk geçen aday girdi.")
    lines = [
        f"# Demoya hazır · {card.title}", "",
        f"- Hipotez `{card.id}` · {to_istanbul(exam.ts):%Y-%m-%d}",
        f"- Sabitlenen varyant `spec v{spec.version}` · `{exam.variant_id}` · {params} · `{result.result_id}`",
        f"- Kod [{strategy}]({strategy}) · commit `{exam.code_commit or 'bilinmiyor'}`",
        f"- Veri girdileri {', '.join(exam.datasets)}",
        f"- Semboller {', '.join(exam.symbols)} · {exam.timeframe} · kaldıraç {spec.leverage:g}×",
        f"- Başlangıç sermayesi {t.initial_capital_usdt:g} USDT. Taker ücreti %{t.taker_fee * 100:g}, "
        f"kayma {t.slippage_bps:g} baz puan, likidasyon ücreti %{t.liquidation_fee * 100:g}. "
        "Fonlama gerçekleşen oranlarla hesaplandı.",
        "", "## Mekanizma", "", card.mechanism,
        "", "## Giriş kuralları", "", *(f"- {rule}" for rule in spec.entry_rules),
        "", "## Çıkış kuralları", "", *(f"- {rule}" for rule in spec.exit_rules),
        "", "## Sonuçlar", "",
        "| Bölge | Net getiri | Sharpe | En büyük düşüş | İşlem |",
        "|---|---|---|---|---|",
    ]
    for name, metrics in (("Araştırma", result.research), ("Doğrulama", result.validation),
                          ("Kilitli veri", exam.metrics)):
        lines.append((f"| {name} | %{metrics.net_return * 100:.2f} | {metrics.sharpe:.2f} | "
                      f"%{metrics.max_drawdown * 100:.2f} | {metrics.trades} |").replace(".", ","))
    days = exam.zone_days
    lines.extend([
        "", selection, "", "## Bilinen sınırlar", "",
        f"Araştırma {days['research']}, doğrulama {days['validation']}, kilitli veri {days['holdout']} gün. "
        "İleri test yapılmadı.", "",
    ])
    return "\n".join(lines)


def _append_record(path: Path, record: Contract) -> None:
    append_jsonl(path, record)


def run_holdout(root: Path, hid: str) -> str:
    paths = paths_for(root)
    config = load_system_config(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        card = load_card(root, hid)
        version = card.current_spec_version
        if card.status != "holdout_test" or version is None:
            raise ValueError(f"{hid} ikinci sınava hazır değil ({card.status}).")
        ledger = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)]
        looks = [row for row in ledger if row.hypothesis_id == hid and row.zone == "holdout"]
        if len(looks) > 1 or (looks and looks[0].spec_version != version):
            raise ValueError(f"{hid} için tutarsız ikinci sınav kaydı.")
        stored = looks[0] if looks else None
        results = load_results(paths, hid, version)
        spec = Spec.model_validate(read_json(paths.spec_path(hid, version)))
        target = paths.hypothesis_dir(hid) / f"holdout_v{version}.json"
        saved = target.is_file()
        selected = _select_variant(results, spec)
        validation = candidate.validation_run(selected, ledger)
        audit_path = paths.hypothesis_dir(hid) / f"audit_v{version}.json"
        audit = read_json(audit_path) if audit_path.is_file() else {}
        if audit.get("verdict") != "pass" or audit.get("approved") != candidate.approval(selected, validation):
            raise ValueError("Seçilen aday için eşleşen denetim onayı bulunamadı. Yeniden denetim gerekli.")
        if saved:
            exam = HoldoutResult.model_validate(read_json(target))
            result = next((item for item in results if item.result_id == exam.result_id), None)
            if (exam.hypothesis_id != hid or exam.spec_version != version or result is None
                    or not result.gate.passed or result.validation is None or result.variant_id != exam.variant_id):
                raise ValueError(f"{hid} için tutarsız ikinci sınav sonucu.")
        else:
            result = selected
            thresholds = load_holdout_thresholds(root)
            if stored is None:
                _check_selection(root, spec, result, ledger)
                approved_at = datetime.fromisoformat(audit["created"])
                check_holdout_window(root, max(approved_at, card.updated), ledger)
                row, datasets = _measure(root, hid, config, validation)
            else:
                row, datasets = stored, stored.datasets
            tested = {item.variant_id for item in results}
            tested.update(item.variant_id for item in ledger if item.hypothesis_id == hid
                          and item.spec_version == version and item.zone == "research")
            passed = {item.variant_id for item in results if item.gate.passed}
            exam = _freeze(root, config, thresholds, row, result, datasets, len(tested), len(passed), spec)

        if (exam.result_id != selected.result_id or exam.candidate_id != selected.candidate_id
                or exam.locked_manifest_id != validation.locked_manifest_id or not exam.market_release_id):
            raise ValueError("İkinci sınav kaydı onaylanan adayla uyuşmuyor.")
        if saved or stored is not None:
            spec, _, source = runner._inputs(root, hid, allowed=("holdout_test",))
            package = candidate.freeze(root, spec, source, validation.symbols, validation.datasets,
                                       validation.timeframe, frozen_locked=candidate.locked_commitment(root, validation))
            candidate.require_variant(package, validation)
            if package.release_id != exam.market_release_id:
                raise ValueError("İkinci sınav kaydındaki veri sürümü değişti.")
        if stored is None and any(row.run_id == exam.run_id for row in ledger):
            exam = exam.model_copy(update={"run_id": next_id(root, "R")})
            saved = False
        row = RunRecord.model_validate(exam.model_dump(include=set(RunRecord.model_fields)))
        if stored is not None and row != stored:
            raise ValueError(f"{hid} için ledger ve ikinci sınav sonucu uyuşmuyor.")

        passed = exam.verdict == "pass"
        status = "accepted" if passed else "rejected"
        demo = _demo_ready(card, spec, result, exam) if passed else None
        grave = None if passed else GraveyardEntry(
            hypothesis_id=hid, ts=exam.ts, fingerprint=card.fingerprint or fingerprint(card),
            tokens=similarity_tokens(card), title=card.title, cause_of_death="İkinci sınavı geçemedi.",
            reopen_condition="never",
        )
        reason = f"{result.result_id} ikinci sınavı {'geçti' if passed else 'geçemedi'}."
        event = Event(ts=utcnow(), type="gate_run", actor="gate", hypothesis_id=hid,
                      ref=exam.run_id, message=reason)

        # The result is the recovery record, so retries can finish every later write without data.
        if not saved:
            atomic_write_json(target, exam)
        if stored is None:
            _append_record(paths.ledger, row)
        if demo is not None:
            atomic_write_text(target.with_name("demoya_hazir.md"), demo)
        if grave is not None and not any(item["hypothesis_id"] == hid for item in read_jsonl(paths.graveyard)):
            _append_record(paths.graveyard, grave)
        if not any(item.get("type") == "gate_run" and item.get("ref") == row.run_id
                   for item in read_jsonl(paths.events)):
            _append_record(paths.events, event)
        _transition_locked(root, hid, status, reason, "gate")
        return status
