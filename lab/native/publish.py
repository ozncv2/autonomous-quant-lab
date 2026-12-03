import argparse
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
from typing import Any
from uuid import uuid4

import numpy as np
from pydantic import TypeAdapter

from lab.briefing_parts import load_results
from lab.config import load_system_config
from lab.data.external import catalog
from lab.data.load import zone_range
from lab.harness import candidate, runner
from lab.harness.holdout import HoldoutResult, _select_variant
from lab.harness.leak import static_check
from lab.harness.metrics import zone_metrics
from lab.harness.simulate import align_weights, load_brackets, simulate
from lab.native.contracts import SafeId, canonical_json
from lab.native.results import AuditResult
from lab.native.settings import assert_branch, runtime_dir
from lab.native_disk import resolve_allowed_executable, resolve_allowed_path
from lab.native_host import native_process_environment
from lab.paths import paths_for, repo_root
from lab.registry import load_card
from lab.schemas import HypothesisId, RunRecord, Spec
from lab.store import FileLock, read_jsonl


STATE_FILES = {
    "ledger.jsonl", "decisions.jsonl", "outcomes.jsonl", "events.jsonl", "lessons.jsonl",
    "graveyard.jsonl", "explorations.jsonl", "test_exposures.jsonl", "summary.md",
    "memory_curation.json", "failures.json", "native_decisions.jsonl", "native_lessons.jsonl",
    "native_ownership.json", "native_rounds.jsonl",
}
PRODUCT_FILES = {
    "strategy.py", "spec.json", "card.json", "audit.json", "selected_result.json", "holdout_result.json",
    "parameters.json", "metrics.json", "manifest_refs.json", "run_records.json", "reproduction.json",
    "historical_only.md", "package.json",
}
_PACKAGE_CACHE: dict[tuple[str, str], tuple[tuple, dict[str, Any]]] = {}


def _branch(root: Path) -> str:
    branch = assert_branch(root)
    if branch != "antigravity-native" and not branch.startswith("antigravity-native-"):
        raise ValueError("Publication is restricted to antigravity-native")
    return branch


def _safe_file(root: Path, path: Path) -> bytes:
    path = resolve_allowed_path(path, label="native publication input")
    relative = path.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("Published evidence must not follow symbolic links")
    if not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError("Published evidence must be a regular file inside the B checkout")
    return path.read_bytes()


def _json_bytes(value: Any) -> bytes:
    return (canonical_json(value) + "\n").encode("utf-8")


def _package_signature(root: Path, hid: str, product: Path) -> tuple:
    paths = paths_for(root)
    _safe_file(root, paths.card_path(hid))
    _safe_file(root, product / "package.json")
    files = [*(paths.hypothesis_dir(hid).rglob("*")), *product.rglob("*"),
             *(root / "config" / name for name in ("data.toml", "universe.toml", "gate.toml", "native.toml")),
             paths.data_dir / "manifest.jsonl", paths.data_dir / "external" / "catalog.json"]
    marks = []
    for path in sorted(files, key=str):
        if path.is_symlink():
            raise ValueError("Immutable product bindings must not follow symbolic links")
        if path.is_file():
            stat = path.stat()
            marks.append((str(path), stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns))
    return candidate._engine_id(), tuple(marks)


@dataclass(frozen=True)
class _BoundCandidate:
    spec: Spec
    source: str
    source_path: Path
    result: Any
    exam: HoldoutResult
    validation: RunRecord
    package: candidate.Package
    records: list[RunRecord]
    card: dict[str, Any]
    audit: dict[str, Any]
    native_audits: dict[str, dict[str, Any]]
    engine_id: str


def _sealed_engine_id(root: Path, hid: str, candidate_id: str) -> str | None:
    if not isinstance(candidate_id, str) or re.fullmatch(r"[a-f0-9]{64}", candidate_id) is None:
        return None
    products_root = root / "products"
    target = products_root / hid / candidate_id
    if not target.exists() and not target.is_symlink():
        return None
    for ancestor in (products_root, products_root / hid, target):
        if ancestor.is_symlink():
            raise ValueError("Published evidence must not follow symbolic links")
    if not target.resolve().is_relative_to(products_root) or not target.is_dir():
        raise ValueError("Product destination escapes the publication directory")
    package_path = target / "package.json"
    reproduction_path = target / "reproduction.json"
    if package_path.is_symlink() or reproduction_path.is_symlink():
        raise ValueError("Published evidence must not follow symbolic links")
    if not package_path.is_file() or not reproduction_path.is_file():
        return None
    summary_bytes = _safe_file(root, package_path)
    reproduction_bytes = _safe_file(root, reproduction_path)
    try:
        summary = json.loads(summary_bytes)
        reproduction = json.loads(reproduction_bytes)
    except ValueError:
        return None
    if not isinstance(summary, dict) or not isinstance(reproduction, dict):
        return None
    if (summary.get("hypothesis_id") != hid or summary.get("candidate_id") != candidate_id
            or summary.get("qualification") != "qualified_historical"):
        return None
    recorded_files = summary.get("files")
    if not isinstance(recorded_files, dict):
        return None
    if recorded_files.get("reproduction.json") != hashlib.sha256(reproduction_bytes).hexdigest():
        return None
    engine_id = reproduction.get("engine_id")
    if (reproduction.get("candidate_id") != candidate_id
            or not isinstance(engine_id, str)
            or re.fullmatch(r"[a-f0-9]{64}", engine_id) is None):
        return None
    return engine_id


def _bound_candidate(root: Path, hid: str) -> _BoundCandidate:
    TypeAdapter(HypothesisId).validate_python(hid)
    paths = paths_for(root)
    card = load_card(root, hid)
    if card.status != "qualified_historical" or card.current_spec_version is None:
        raise ValueError("Only qualified_historical candidates can be packaged or reproduced")
    version = card.current_spec_version
    folder = paths.hypothesis_dir(hid)
    spec = Spec.model_validate_json(_safe_file(root, paths.spec_path(hid, version)))
    if spec.hypothesis_id != hid or spec.version != version:
        raise ValueError("Current spec does not match the qualified hypothesis")
    source_path = folder / f"strategy_v{version}.py"
    source = _safe_file(root, source_path).decode("utf-8")
    exam = HoldoutResult.model_validate_json(_safe_file(root, folder / f"holdout_v{version}.json"))
    result = _select_variant(load_results(paths, hid, version), spec)
    if (exam.verdict != "pass" or exam.evaluation_mode != "retrospective_archive"
            or exam.hypothesis_id != hid or exam.spec_version != version
            or exam.result_id != result.result_id or exam.variant_id != result.variant_id
            or not exam.candidate_id or exam.candidate_id != result.candidate_id):
        raise ValueError("Historical qualification is not bound to the selected candidate")
    records = [RunRecord.model_validate(item) for item in read_jsonl(paths.ledger)]
    validation = candidate.validation_run(result, records)
    recorded_test = [row for row in records if row.run_id == exam.run_id]
    exam_record = RunRecord.model_validate(exam.model_dump(include=set(RunRecord.model_fields)))
    if recorded_test != [exam_record]:
        raise ValueError("Historical test and scientific ledger disagree")
    audit = json.loads(_safe_file(root, folder / f"audit_v{version}.json"))
    if audit.get("verdict") != "pass" or audit.get("approved") != candidate.approval(result, validation):
        raise ValueError("The selected candidate has no matching aggregate audit")
    if any(item.get("severity") in {"critical", "major"} for item in audit.get("findings", [])):
        raise ValueError("The aggregate audit still contains serious findings")
    sealed_engine = _sealed_engine_id(root, hid, exam.candidate_id)
    engine_id = candidate._engine_id() if sealed_engine is None else sealed_engine
    package = candidate.freeze(root, spec, source, validation.symbols, validation.datasets,
                               validation.timeframe, frozen_locked=candidate.locked_commitment(root, validation),
                               engine_id=sealed_engine)
    candidate.require_variant(package, validation)
    if (package.release_id != exam.market_release_id or exam.params != validation.params
            or exam.locked_manifest_id != validation.locked_manifest_id):
        raise ValueError("Candidate parameters or frozen data bindings changed")
    native_audits = {}
    lanes = set()
    for path in sorted((folder / "native").glob("*.json")):
        record = json.loads(_safe_file(root, path))
        if record.get("kind") != "audit" or record.get("output", {}).get("candidate_id") != exam.candidate_id:
            continue
        task_id = TypeAdapter(SafeId).validate_python(record["task_id"])
        if path.stem != task_id:
            raise ValueError("Native audit filename does not match its immutable task identity")
        lane = record.get("lane")
        if lane not in {"audit-carbon", "audit-neon"}:
            raise ValueError("Audit provenance does not identify a native audit lane")
        report = AuditResult.model_validate(record["output"])
        native_audits[f"{lane}_{task_id}.json"] = {
            key: record[key] for key in ("task_id", "kind", "lane", "payload_hash", "hashes")
        } | {"output": report.model_dump(mode="json")}
        lanes.add(lane)
    if lanes != {"audit-carbon", "audit-neon"}:
        raise ValueError("Both independent native audit artifacts are required")
    return _BoundCandidate(spec, source, source_path, result, exam, validation, package,
                           [row for row in records if row.run_id in {*result.run_ids, exam.run_id}],
                           card.model_dump(mode="json"), audit, native_audits, engine_id)


def package_candidate(root: Path, hid: str) -> dict[str, Any]:
    root = resolve_allowed_path(root, label="native product repository")
    _branch(root)
    TypeAdapter(HypothesisId).validate_python(hid)
    with FileLock(runtime_dir(root) / "package.lock", stale_seconds=3600, timeout=30):
        cache_key = str(root), hid
        cached = _PACKAGE_CACHE.get(cache_key)
        if cached and _package_signature(root, hid, root / cached[1]["path"]) == cached[0]:
            return deepcopy(cached[1])
        bound = _bound_candidate(root, hid)
        exam, spec = bound.exam, bound.spec
        parts = {**exam.evaluation_metrics, "test": exam.metrics}
        if set(parts) != {"research", "validation", "combined", "test"}:
            raise ValueError("Historical package requires all three splits and combined risk metrics")
        command = f"python -m lab.native.publish reproduce {hid}"
        references = []
        paths = paths_for(root)
        for path, (locked, digest) in sorted(bound.package.files.items(), key=lambda item: str(item[0])):
            base = paths.locked_dir if locked else paths.data_dir
            references.append({"partition": path.relative_to(base / "parquet").as_posix(),
                               "zone": "locked" if locked else "data", "parquet_sha256": digest})
        extra = [{key: release[key] for key in ("dataset", "data_release_id", "source_sha256", "descriptor_sha256", "descriptor")}
                 for release in catalog(root) if release["dataset"] in exam.datasets]
        windows = {zone: {"start_ms": zone_range(root, zone)[0], "end_ms": zone_range(root, zone)[1]}
                   for zone in ("research", "validation", "holdout")}
        reproduction = {
            "command": command, "working_directory": "B repository checkout",
            "required_data": "Original immutable data roots referenced by manifest_refs.json",
            "candidate_id": exam.candidate_id, "engine_id": bound.engine_id, "windows": windows,
            "decision_time": "Completed-bar close; external inputs only from available_ts",
            "execution_time": "Next bar open under the frozen trading cost model",
            "writes_scientific_records": False, "code_commit_at_measurement": exam.code_commit,
        }
        lines = [
            f"# {hid}: üç tarihsel dönemde net pozitif aday", "", "Durum: historical_only.", "",
            "Bu ürün, tekrar kullanılan tarihsel train/validation/test dönemlerine aittir. "
            "Bağımsız ileri sınav, doğrulanmış canlı başarı veya çalışan canlı Hyblock veri beslemesi iddiası taşımaz.", "",
            f"Aday: {exam.candidate_id}", f"Politika: {exam.gate_policy}; split: {exam.split_id}.",
            f"Kaydedilmiş farklı test adayları: {exam.test_exposure_count}.", "",
            "| Bölüm | Net getiri | Azami düşüş |", "|---|---:|---:|",
        ]
        for name in ("research", "validation", "test", "combined"):
            metrics = parts[name]
            lines.append(f"| {name} | {metrics.net_return:.8g} | {metrics.max_drawdown:.8g} |")
        lines.extend(["", "Uyarılar: " + (", ".join(exam.warnings) if exam.warnings else "yok"), "",
                      "## Tekrar üretim", "", f"`{command}`", "",
                      "Komut aynı checkout ve mühürlü veri sürümünde aday kimliğini doğrular, deterministik "
                      "hesabı tekrar yapar ve kayıtlı metriklerle karşılaştırır. Yeni bir araştırma denemesi, "
                      "bağımsız test veya canlı emir oluşturmaz. Veri ve çalışma ortamı pakete kopyalanmaz.", ""])
        documents = {
            "spec.json": spec.model_dump(mode="json"), "card.json": bound.card, "audit.json": bound.audit,
            "selected_result.json": bound.result.model_dump(mode="json"),
            "holdout_result.json": exam.model_dump(mode="json", exclude={"returns_path"}),
            "parameters.json": exam.params, "metrics.json": {name: item.model_dump(mode="json") for name, item in parts.items()},
            "manifest_refs.json": {"market_release_id": exam.market_release_id, "locked_manifest_id": exam.locked_manifest_id,
                                   "partitions": references, "external_sources": extra},
            "run_records.json": [row.model_dump(mode="json", exclude={"returns_path"}) for row in bound.records],
            "reproduction.json": reproduction,
        }
        files = {name: _json_bytes(value) for name, value in documents.items()}
        files.update({"strategy.py": bound.source.encode("utf-8"), "historical_only.md": "\n".join(lines).encode("utf-8")})
        files.update({f"audits/{name}": _json_bytes(value) for name, value in bound.native_audits.items()})
        summary = {"hypothesis_id": hid, "candidate_id": exam.candidate_id, "status": "historical_only",
                   "qualification": "qualified_historical", "files": {name: hashlib.sha256(body).hexdigest() for name, body in files.items()}}
        files["package.json"] = _json_bytes(summary)
        target = root / "products" / hid / exam.candidate_id
        if not target.resolve().is_relative_to(root / "products"):
            raise ValueError("Product destination escapes the publication directory")
        if target.exists():
            stored = {path.relative_to(target).as_posix(): _safe_file(root, path) for path in target.rglob("*") if path.is_file()}
            if stored != files:
                raise ValueError("Immutable candidate product already has different contents")
        else:
            staging = root / "products" / f".staging-{uuid4().hex}"
            try:
                for name, body in files.items():
                    path = staging / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as handle:
                        handle.write(body)
                        handle.flush()
                        os.fsync(handle.fileno())
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(staging, target)
            finally:
                if staging.exists():
                    shutil.rmtree(staging)
        result = {**summary, "status": "packaged", "readiness": "historical_only", "path": target.relative_to(root).as_posix()}
        if len(_PACKAGE_CACHE) >= 128:
            _PACKAGE_CACHE.pop(next(iter(_PACKAGE_CACHE)))
        _PACKAGE_CACHE[cache_key] = _package_signature(root, hid, target), deepcopy(result)
        return result


def reproduce_candidate(root: Path, hid: str) -> dict[str, Any]:
    from lab.native.worker import StrategyGuard, preload

    root = resolve_allowed_path(root, label="native reproduction repository")
    _branch(root)
    bound = _bound_candidate(root, hid)
    config = load_system_config(root)
    errors = static_check(bound.source, config.harness.timeframes, root=root)
    if errors:
        raise ValueError("Frozen strategy fails static validation")
    stamps = bound.package.verify_files(locked=True)
    preload(bound.source)
    previous_scope = runner.strategy_scope
    runner.strategy_scope = StrategyGuard().scope
    strategy = None
    try:
        strategy = runner._import_strategy(bound.source_path, bound.source)
        bars, datasets = runner._context(root, bound.spec, strategy, allow_holdout=True)
        symbols = list(bars.ctx.symbols)
        if symbols != bound.validation.symbols or datasets != bound.validation.datasets:
            raise ValueError("Reproduction resolved different symbols or datasets")
        params = bound.validation.params
        weights, _ = align_weights(strategy.target_weights(bars.ctx.copy(), deepcopy(params)), bars.ctx.index, bars.ctx.symbols)
        for zone in ("research", "validation"):
            stop = bars.ctx.index.searchsorted(zone_range(root, zone)[1], side="right")
            prefix = bars.ctx.copy(stop)
            earlier, _ = align_weights(strategy.target_weights(prefix, deepcopy(params)), prefix.index, prefix.symbols)
            if not np.allclose(weights.iloc[:stop], earlier, rtol=0, atol=1e-12):
                raise ValueError("Future data changes prior signal weights during reproduction")
        brackets = load_brackets(paths_for(root).data_dir / config.trading.brackets_file, symbols)
        simulation = simulate(bars, weights, brackets, config.trading, bound.spec.leverage)
        actual = {name: zone_metrics(simulation, *zone_range(root, zone))
                  for name, zone in (("research", "research"), ("validation", "validation"), ("test", "holdout"))}
        actual["combined"] = zone_metrics(simulation, zone_range(root, "research")[0], zone_range(root, "holdout")[1])
        expected = {**bound.exam.evaluation_metrics, "test": bound.exam.metrics}
        mismatches = []
        for zone, value in actual.items():
            for field, observed in value.model_dump(exclude={"sample_evidence"}).items():
                recorded = getattr(expected[zone], field)
                equal = math.isclose(observed, recorded, rel_tol=1e-10, abs_tol=1e-12) if (
                    isinstance(observed, (int, float)) and isinstance(recorded, (int, float))) else observed == recorded
                if not equal:
                    mismatches.append(f"{zone}.{field}")
        candidate.confirm_reads(stamps)
        current = _bound_candidate(root, hid)
        if current.exam.candidate_id != bound.exam.candidate_id or current.package.identity != bound.package.identity:
            raise ValueError("Frozen candidate changed during reproduction")
        return {"hypothesis_id": hid, "candidate_id": bound.exam.candidate_id, "historical_only": True,
                "matches": not mismatches, "mismatches": mismatches,
                "metrics": {name: metrics.model_dump(mode="json") for name, metrics in actual.items()}}
    finally:
        runner.strategy_scope = previous_scope
        if strategy is not None:
            sys.modules.pop(strategy.__name__, None)


def _allowed(path: str) -> bool:
    parts = PurePosixPath(path).parts
    if not parts or any(part in {"", ".", ".."} or part.startswith(".") for part in parts):
        return False
    if parts[0] == "state":
        return (len(parts) == 2 and parts[1] in STATE_FILES or len(parts) == 3 and parts[1] == "native_data"
                and re.fullmatch(r"[A-Za-z0-9_-]+\.json", parts[2]) is not None)
    if parts[0] == "research":
        if len(parts) == 4 and parts[1] == "native_rounds":
            return all(re.fullmatch(r"[A-Za-z0-9_-]+", name) for name in (parts[2], parts[3].removesuffix(".json"))) and parts[3].endswith(".json")
        if len(parts) < 3 or not re.fullmatch(r"H-[0-9]{4,}", parts[1]):
            return False
        if len(parts) == 4:
            return ((parts[2] == "results" and re.fullmatch(r"RC-[0-9]{4,}\.json", parts[3]) is not None)
                    or (parts[2] == "native" and re.fullmatch(r"[A-Za-z0-9_-]+\.json", parts[3]) is not None))
        return len(parts) == 3 and (parts[2] in {"card.json", "questions.jsonl", "qualified_historical.md", "demoya_hazir.md"}
                                   or re.fullmatch(r"(?:spec|impl|audit|leak|holdout)_v[0-9]+\.json|strategy_v[0-9]+\.py|locked-manifest-[a-f0-9]{64}\.json", parts[2]) is not None)
    if parts[0] == "products" and len(parts) in {4, 5} and re.fullmatch(r"H-[0-9]{4,}", parts[1]) and re.fullmatch(r"[a-f0-9]{64}", parts[2]):
        return (len(parts) == 4 and parts[3] in PRODUCT_FILES or len(parts) == 5 and parts[3] == "audits"
                and re.fullmatch(r"audit-(?:carbon|neon)_[A-Za-z0-9_-]+\.json", parts[4]) is not None)
    return False


def _git(root: Path, *args: str, input: str | None = None) -> subprocess.CompletedProcess:
    from lab.native.bootstrap import _independent_clone, _require_host_policy, host_policy
    root = resolve_allowed_path(root, label="native publication repository")
    _require_host_policy(host_policy())
    _independent_clone(root)
    env = native_process_environment()
    executable = shutil.which("git", path=env["PATH"]) if env["PATH"] else None
    if executable is None:
        raise FileNotFoundError("Git is unavailable in the native process PATH")
    resolve_allowed_executable(executable, label="native publication Git")
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_LITERAL_PATHSPECS="1")
    return subprocess.run([executable, *args], cwd=root, env=env, input=input, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=60)


def _paths(result: subprocess.CompletedProcess) -> set[str]:
    if result.returncode:
        raise RuntimeError("Git could not inspect publication paths")
    return {item for item in result.stdout.split("\0") if item}


def _pending_scope(root: Path, remote: str, head: str) -> bool:
    commits = _git(root, "rev-list", f"{remote}..{head}")
    if commits.returncode:
        return False
    for commit in commits.stdout.splitlines():
        changed = _paths(_git(root, "diff-tree", "--root", "-m", "--no-commit-id", "--name-only", "-z", "-r", commit))
        if any(not _allowed(path) for path in changed):
            return False
    return True


def publish(root: Path) -> dict[str, Any]:
    committed = False
    try:
        root = resolve_allowed_path(root, label="native publication repository")
        branch = _branch(root)
        with FileLock(runtime_dir(root) / "publish.lock", stale_seconds=3600, timeout=30):
            staged = _paths(_git(root, "diff", "--cached", "--name-only", "-z"))
            unstaged = _paths(_git(root, "diff", "--name-only", "-z"))
            if any(not _allowed(path) for path in staged) or staged & unstaged:
                return {"status": "deferred", "reason": "Existing unrelated or partially staged work is preserved"}
            changed = _paths(_git(root, "diff", "HEAD", "--name-only", "-z"))
            changed |= _paths(_git(root, "ls-files", "--others", "--exclude-standard", "-z"))
            selected = sorted(path for path in changed if _allowed(path))
            for relative in selected:
                path = root / relative
                if path.exists() or path.is_symlink():
                    _safe_file(root, path)
            if selected:
                pathspec = "\0".join(selected) + "\0"
                if _git(root, "add", "--pathspec-from-file=-", "--pathspec-file-nul", input=pathspec).returncode:
                    return {"status": "error", "reason": "Scoped evidence staging failed"}
                if any(not _allowed(path) for path in _paths(_git(root, "diff", "--cached", "--name-only", "-z"))):
                    return {"status": "deferred", "reason": "Unrelated staging appeared during publication"}
                result = _git(root, "commit", "--only", "-m", "native: publish research evidence",
                              "--pathspec-from-file=-", "--pathspec-file-nul", input=pathspec)
                if result.returncode:
                    return {"status": "deferred", "reason": "Evidence commit could not complete; scoped staging is retained"}
                committed = True
            _branch(root)
            remote_check = _git(root, "ls-remote", "--exit-code", "--heads", "origin", f"refs/heads/{branch}")
            if remote_check.returncode:
                return {"status": "deferred", "reason": "Native remote branch is unavailable; bootstrap publication must exist", "committed": committed}
            remote = remote_check.stdout.split()[0]
            fetched = _git(root, "fetch", "--no-tags", "--no-recurse-submodules", "origin", f"refs/heads/{branch}")
            if fetched.returncode:
                return {"status": "deferred", "reason": "Remote synchronization is unavailable", "committed": committed}
            fetched_head = _git(root, "rev-parse", "FETCH_HEAD")
            current = _git(root, "rev-parse", "HEAD")
            if fetched_head.returncode or current.returncode or fetched_head.stdout.strip() != remote:
                return {"status": "deferred", "reason": "Remote branch changed during synchronization", "committed": committed}
            if _git(root, "merge-base", "--is-ancestor", remote, current.stdout.strip()).returncode:
                return {"status": "deferred", "reason": "Remote branch needs explicit reconciliation; no automatic merge or force push", "committed": committed}
            if not _pending_scope(root, remote, current.stdout.strip()):
                return {"status": "deferred", "reason": "Pending history changed outside the evidence scope", "committed": committed}
            if current.stdout.strip() == remote:
                return {"status": "no_changes", "committed": False}
            result = _git(root, "push", "--porcelain", "origin", f"HEAD:refs/heads/{branch}")
            if result.returncode:
                return {"status": "deferred", "reason": "Push unavailable or rejected; local evidence commit will be retried",
                        "committed": committed, "commit": current.stdout.strip()}
            return {"status": "pushed", "committed": committed, "commit": current.stdout.strip(), "paths": selected}
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        return {"status": "error", "reason": type(error).__name__, "committed": committed}


def _main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["reproduce"])
    parser.add_argument("hypothesis_id")
    args = parser.parse_args()
    result = reproduce_candidate(repo_root(), args.hypothesis_id)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if result["matches"] else 2


if __name__ == "__main__":
    raise SystemExit(_main())
