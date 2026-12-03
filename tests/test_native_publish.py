from datetime import UTC, datetime
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess

import pytest

from lab.config import load_system_config
from lab.data.load import zone_range
from lab.harness import candidate
from lab.harness.holdout import HoldoutResult
from lab.native.publish import package_candidate, publish, reproduce_candidate
from lab.paths import paths_for
from lab.policy import evaluation_context
from lab.registry import add_spec, load_card, register_hypothesis
from lab.schemas import EvidenceProtocol, GateVerdict, Metrics, ResultCard, RunRecord, Spec
from lab.store import append_jsonl, atomic_write_json, read_json
from lab.timeutil import utcnow


NATIVE_CONFIG = (
    '[runtime]\nenabled = true\nbranch = "antigravity-native"\ndirectory = ".native-runtime"\n'
    '[evaluation]\nmode = "retrospective_archive"\ngate_policy = "practical_historical_v1"\n'
    'max_drawdown = 0.25\nmax_gross_exposure = 1.0\n'
)


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def write(root, relative, text):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def initialize(root, remote):
    root.mkdir(parents=True, exist_ok=True)
    remote.parent.mkdir(parents=True, exist_ok=True)
    git(remote.parent, "init", "--bare", str(remote))
    git(root, "init", "-b", "antigravity-native")
    git(root, "config", "user.email", "native-test@example.invalid")
    git(root, "config", "user.name", "Native Test")
    write(root, "config/native.toml", NATIVE_CONFIG)
    write(root, "README.md", "Fixture bootstrap\n")
    write(root, "lab/worker.py", "original = True\n")
    git(root, "add", "--", "README.md", "config/native.toml", "lab/worker.py")
    git(root, "commit", "-m", "Fixture bootstrap")
    git(root, "remote", "add", "origin", str(remote))
    git(root, "push", "origin", "HEAD:refs/heads/antigravity-native")


@pytest.fixture
def git_root(tmp_path):
    root, remote = tmp_path / "checkout", tmp_path / "remote.git"
    initialize(root, remote)
    return root, remote


def test_publish_commits_and_pushes_only_scoped_evidence(git_root):
    root, remote = git_root
    expected = {"research/H-0001/card.json", "state/native_lessons.jsonl", "state/native_data/task-data.json",
                "research/native_rounds/round-1/task-1.json"}
    for name in expected:
        write(root, name, '{"fixture": true}\n')
    write(root, "lab/worker.py", "unrelated_work = True\n")
    write(root, ".native-runtime/session.json", '{"private": "never publish"}\n')
    write(root, "install.ps1", "Write-Output private\n")
    write(root, "research/H-0001/private.env", "SECRET=never\n")
    result = publish(root)
    assert result["status"] == "pushed" and result["committed"]
    paths = set(git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines())
    assert paths == expected
    assert git(remote, "rev-parse", "refs/heads/antigravity-native") == git(root, "rev-parse", "HEAD")
    assert git(root, "diff", "--name-only") == "lab/worker.py"
    assert not git(root, "ls-files", ".native-runtime", "install.ps1", "research/H-0001/private.env")
    assert publish(root)["status"] == "no_changes"


@pytest.mark.parametrize("configuration", [
    '[core]\nworktree = G:/other-system\n',
    '[include]\npath = G:/other-config\n',
    '[includeIf "gitdir:H:/other-system/"]\npath = H:/other-config\n',
    '[core]\nhooksPath = G:/other-hooks\n',
    '[remote "origin"]\nurl = file:///G:/other-repository\n',
])
def test_publication_rejects_local_git_redirection_before_starting_git(git_root, monkeypatch, configuration):
    root, _ = git_root
    target = root / ".git/config"
    target.write_text(target.read_text() + configuration)
    before = (root / ".git/refs/heads/antigravity-native").read_bytes()

    def forbidden(*args, **kwargs):
        raise AssertionError("Git must not start with a forbidden local repository context")

    monkeypatch.setattr(subprocess, "run", forbidden)
    result = publish(root)
    assert result["status"] == "error"
    assert result["committed"] is False
    assert (root / ".git/refs/heads/antigravity-native").read_bytes() == before


def test_publication_succeeds_with_unrelated_g_entries_in_parent_path(git_root, monkeypatch):
    root, remote = git_root
    write(root, "state/native_rounds.jsonl", '{"round": 1}\n')
    inherited = os.pathsep.join([r"G:\OneDrive - Istanbul Universitesi\Belgeler\IDM Computer Solutions\UltraEdit",
                                os.environ["PATH"], r"G:\Masaüstü\Software\Koplayama dosyalra"])
    monkeypatch.setenv("PATH", inherited)
    before = dict(os.environ)
    original = os.access

    def guarded(path, *args, **kwargs):
        assert "g:" not in os.fsdecode(path).casefold(), "Git discovery must not inspect excluded G entries"
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, "access", guarded)
    result = publish(root)
    assert result["status"] == "pushed"
    assert (remote / "refs/heads/antigravity-native").read_text().strip() == result["commit"]
    assert dict(os.environ) == before


def test_unrelated_staged_work_is_preserved_and_deferred(git_root):
    root, remote = git_root
    before = git(root, "rev-parse", "HEAD")
    write(root, "lab/worker.py", "user_edit = True\n")
    git(root, "add", "--", "lab/worker.py")
    write(root, "state/lessons.jsonl", '{"lesson": "pending"}\n')
    staged = git(root, "diff", "--cached")
    assert publish(root)["status"] == "deferred"
    assert git(root, "rev-parse", "HEAD") == before
    assert git(root, "diff", "--cached") == staged
    assert git(remote, "rev-parse", "refs/heads/antigravity-native") == before


def test_partial_staging_is_preserved_but_complete_evidence_staging_can_resume(git_root):
    root, _ = git_root
    path = write(root, "state/lessons.jsonl", '{"lesson": 1}\n')
    git(root, "add", "--", "state/lessons.jsonl")
    path.write_text('{"lesson": 1}\n{"lesson": 2}\n', encoding="utf-8")
    assert publish(root)["status"] == "deferred"
    assert git(root, "show", ":state/lessons.jsonl") == '{"lesson": 1}'
    git(root, "add", "--", "state/lessons.jsonl")
    assert publish(root)["status"] == "pushed"


def test_wrong_branch_never_commits_or_pushes(git_root):
    root, remote = git_root
    git(root, "checkout", "-b", "main")
    before = git(root, "rev-parse", "HEAD")
    write(root, "state/lessons.jsonl", '{"lesson": 1}\n')
    assert publish(root)["status"] == "error"
    assert git(root, "rev-parse", "HEAD") == before
    assert git(remote, "rev-parse", "refs/heads/antigravity-native") == before
    assert git(root, "diff", "--cached", "--name-only") == ""


def test_native_config_cannot_redirect_publisher_to_main(git_root):
    root, _ = git_root
    git(root, "checkout", "-b", "main")
    write(root, "config/native.toml", NATIVE_CONFIG.replace('branch = "antigravity-native"', 'branch = "main"'))
    write(root, "state/lessons.jsonl", '{}\n')
    assert publish(root)["status"] == "error"
    assert git(root, "log", "--format=%s", "-1") == "Fixture bootstrap"


def test_rejected_push_retains_scoped_commit_and_retries_without_duplicate_commit(git_root, monkeypatch):
    root, remote = git_root
    module = import_module("lab.native.publish")
    original = module._git
    before = git(root, "rev-parse", "HEAD")
    write(root, "state/native_rounds.jsonl", '{"round": 1}\n')

    def reject_push(root, *args, **kwargs):
        if args[0] == "push":
            return subprocess.CompletedProcess(args, 1, "", "Offline")
        return original(root, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(module, "_git", reject_push)
        first = publish(root)
    assert first["status"] == "deferred" and first["committed"]
    committed = git(root, "rev-parse", "HEAD")
    assert committed != before
    assert git(remote, "rev-parse", "refs/heads/antigravity-native") == before
    retried = publish(root)
    assert retried["status"] == "pushed" and not retried["committed"]
    assert git(root, "rev-parse", "HEAD") == committed
    assert git(remote, "rev-parse", "refs/heads/antigravity-native") == committed


def test_remote_outage_still_checkpoints_local_evidence(git_root, monkeypatch):
    root, _ = git_root
    module = import_module("lab.native.publish")
    original = module._git
    write(root, "state/native_decisions.jsonl", '{"decision": 1}\n')

    def offline(root, *args, **kwargs):
        return subprocess.CompletedProcess(args, 1, "", "Offline") if args[0] == "ls-remote" else original(root, *args, **kwargs)

    monkeypatch.setattr(module, "_git", offline)
    result = publish(root)
    assert result["status"] == "deferred" and result["committed"]
    assert git(root, "show", "HEAD:state/native_decisions.jsonl") == '{"decision": 1}'


def test_remote_divergence_is_never_merged_or_force_pushed(git_root, tmp_path):
    root, remote = git_root
    peer = tmp_path / "peer"
    git(tmp_path, "clone", "--branch", "antigravity-native", str(remote), str(peer))
    git(peer, "config", "user.email", "peer@example.invalid")
    git(peer, "config", "user.name", "Peer Test")
    write(peer, "state/lessons.jsonl", '{"peer": 1}\n')
    git(peer, "add", "--", "state/lessons.jsonl")
    git(peer, "commit", "-m", "Peer evidence")
    git(peer, "push", "origin", "HEAD:refs/heads/antigravity-native")
    remote_head = git(remote, "rev-parse", "refs/heads/antigravity-native")
    write(root, "state/native_lessons.jsonl", '{"local": 1}\n')
    result = publish(root)
    assert result["status"] == "deferred" and result["committed"]
    assert git(remote, "rev-parse", "refs/heads/antigravity-native") == remote_head
    assert git(root, "branch", "--show-current") == "antigravity-native"
    assert not (root / "state/lessons.jsonl").exists()


def test_unpublished_unrelated_commit_is_not_pushed_even_if_later_deleted(git_root):
    root, remote = git_root
    before = git(remote, "rev-parse", "refs/heads/antigravity-native")
    write(root, "private.txt", "Private local work\n")
    git(root, "add", "--", "private.txt")
    git(root, "commit", "-m", "Private addition")
    git(root, "rm", "private.txt")
    git(root, "commit", "-m", "Private removal")
    assert publish(root)["status"] == "deferred"
    assert git(remote, "rev-parse", "refs/heads/antigravity-native") == before


@pytest.mark.parametrize("broken", [False, True])
def test_publisher_rejects_symlinks_even_at_allowed_paths(git_root, broken):
    root, _ = git_root
    target = root / "private.json"
    if not broken:
        target.write_text('{"secret": 1}', encoding="utf-8")
    link = root / "state/native_ownership.json"
    link.parent.mkdir()
    link.symlink_to(target)
    assert publish(root)["status"] == "error"
    assert git(root, "diff", "--cached", "--name-only") == ""


@pytest.fixture
def qualified(harness_root, draft, spec, tmp_path):
    root = harness_root
    initialize(root, tmp_path / "package-remote.git")
    card = register_hypothesis(root, draft)
    hid = card.id
    protocol = EvidenceProtocol(eligible_variants=["p01"], observation="episode", block_days=1,
                                research_min=1, validation_min=1, holdout_min=1, family_alpha=0.05,
                                rationale="Synthetic fixture protocol for immutable package tests.")
    spec = spec.model_copy(update={"hypothesis_id": hid, "parameters": [], "evidence_protocol": protocol,
                                   "symbols": ["BTCUSDT"], "leverage": 0.5})
    add_spec(root, spec)
    paths = paths_for(root)
    spec = Spec.model_validate(read_json(paths.spec_path(hid, 1)))
    folder = paths.hypothesis_dir(hid)
    source = 'TIMEFRAME="1h"\nDATASETS=[]\nSYMBOLS=["BTCUSDT"]\ndef target_weights(ctx, params):\n    return ctx.close * 0\n'
    (folder / "strategy_v1.py").write_text(source, encoding="utf-8")
    datasets = ["klines_1m", "mark_1m", "funding"]
    frozen = candidate.freeze(root, spec, source, ["BTCUSDT"], datasets, "1h")
    locked_id = candidate.save_locked_commitment(root, hid, frozen.locked_partitions)
    identity = frozen.variant("p01", {})
    metric = Metrics(net_return=0.1, sharpe=0.2, max_drawdown=0.1, max_gross_exposure=0.5, trades=1)
    combined = metric.model_copy(update={"net_return": 0.3})
    common = {"ts": utcnow(), "hypothesis_id": hid, "spec_version": 1, "variant_id": "p01",
              "params": {}, "symbols": ["BTCUSDT"], "timeframe": "1h", "datasets": datasets,
              "candidate_id": identity, "locked_manifest_id": locked_id, "market_release_id": frozen.release_id,
              "code_commit": git(root, "rev-parse", "HEAD"), "harness_hash": "fixture", "data_snapshot": "fixture",
              "status": "ok", "metrics": metric, "trial_number": 1, **evaluation_context(root, spec)}
    records = []
    for number, zone in enumerate(("research", "validation", "holdout"), 1):
        start, end = zone_range(root, zone)
        additional = {} if zone == "research" else {"combined": combined}
        if zone == "holdout":
            additional.update(research=metric, validation=metric)
        row = RunRecord(**common, run_id=f"R-{number:06d}", zone=zone,
                        period_start=datetime.fromtimestamp(start / 1000, UTC),
                        period_end=datetime.fromtimestamp(end / 1000, UTC), evaluation_metrics=additional,
                        returns_path="private/runtime/returns.parquet")
        records.append(row)
        append_jsonl(paths.ledger, row)
    result = ResultCard(result_id="RC-0001", created=utcnow(), hypothesis_id=hid, spec_version=1,
                        variant_id="p01", candidate_id=identity, **evaluation_context(root, spec),
                        run_ids=[row.run_id for row in records[:2]], research=metric, validation=metric,
                        combined=combined, stress=None, trials_at_time=1,
                        gate=GateVerdict(profile="practical_historical_v1", passed=True, checks=[], failed=[], warnings=["underpowered"]))
    atomic_write_json(paths.results_dir(hid) / "RC-0001.json", result)
    exam = HoldoutResult(**records[-1].model_dump(), result_id=result.result_id, verdict="pass",
                         trading=load_system_config(root).trading, zone_days={"research": 23, "validation": 46, "holdout": 2},
                         variants_tested=1, variants_passed=1, warnings=["underpowered"],
                         test_exposure_id="e" * 64, test_exposure_count=12)
    atomic_write_json(folder / "holdout_v1.json", exam)
    atomic_write_json(folder / "audit_v1.json", {"verdict": "pass", "created": utcnow().isoformat(),
                                                "approved": candidate.approval(result, records[1]),
                                                "summary": "Two independent native audits found no serious issue.", "findings": []})
    for lane in ("audit-carbon", "audit-neon"):
        task_id = "task-" + lane
        atomic_write_json(folder / "native" / f"{task_id}.json", {
            "task_id": task_id, "kind": "audit", "lane": lane, "payload_hash": "f" * 64,
            "hashes": {"source_commit": common["code_commit"]},
            "output": {"candidate_id": identity, "summary": "Synthetic native review reports no serious issues.",
                       "findings": [], "warnings": ["underpowered"]},
        })
    atomic_write_json(paths.card_path(hid), load_card(root, hid).model_copy(update={"status": "qualified_historical"}))
    return root, hid, identity


def test_product_contains_bound_evidence_and_honest_historical_label_without_raw_or_runtime(qualified):
    root, hid, identity = qualified
    product = package_candidate(root, hid)
    target = root / product["path"]
    assert product["candidate_id"] == identity and product["status"] == "packaged"
    assert product["readiness"] == "historical_only"
    assert target == root / "products" / hid / identity
    assert "üç tarihsel dönemde" in (target / "historical_only.md").read_text(encoding="utf-8")
    assert "underpowered" in (target / "historical_only.md").read_text(encoding="utf-8")
    assert len(list((target / "audits").glob("*.json"))) == 2
    assert read_json(target / "reproduction.json")["command"] == f"python -m lab.native.publish reproduce {hid}"
    assert read_json(target / "reproduction.json")["writes_scientific_records"] is False
    assert read_json(target / "manifest_refs.json")["partitions"]
    assert not any(path.suffix in {".parquet", ".sqlite3", ".zip", ".env"} for path in target.rglob("*"))
    assert "private/runtime" not in (target / "holdout_result.json").read_text(encoding="utf-8")
    assert "private/runtime" not in (target / "run_records.json").read_text(encoding="utf-8")
    assert package_candidate(root, hid) == product


def test_product_refuses_candidate_source_changed_after_qualification(qualified):
    root, hid, _ = qualified
    path = paths_for(root).hypothesis_dir(hid) / "strategy_v1.py"
    path.write_text(path.read_text(encoding="utf-8").replace("ctx.close * 0", "ctx.close * 0 + 0.1"), encoding="utf-8")
    with pytest.raises(ValueError, match="kimliği"):
        package_candidate(root, hid)
    assert not (root / "products").exists()


def test_product_refuses_wrong_status_and_missing_independent_audit(qualified):
    root, hid, _ = qualified
    paths = paths_for(root)
    card = load_card(root, hid)
    atomic_write_json(paths.card_path(hid), card.model_copy(update={"status": "accepted"}))
    with pytest.raises(ValueError, match="qualified_historical"):
        package_candidate(root, hid)
    atomic_write_json(paths.card_path(hid), card)
    (paths.hypothesis_dir(hid) / "native/task-audit-neon.json").unlink()
    with pytest.raises(ValueError, match="independent"):
        package_candidate(root, hid)


def test_product_is_immutable_and_tampering_is_not_overwritten(qualified):
    root, hid, _ = qualified
    product = package_candidate(root, hid)
    path = root / product["path"] / "strategy.py"
    path.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="different contents"):
        package_candidate(root, hid)
    assert path.read_text(encoding="utf-8") == "tampered\n"


def test_unchanged_package_uses_cache_but_changed_source_invalidates_it(qualified, monkeypatch):
    root, hid, _ = qualified
    module = import_module("lab.native.publish")
    product = package_candidate(root, hid)

    def no_rebuild(*args, **kwargs):
        pytest.fail("Unchanged products should not rescan scientific ledgers")

    with monkeypatch.context() as patch:
        patch.setattr(module, "_bound_candidate", no_rebuild)
        assert package_candidate(root, hid) == product
    path = paths_for(root).hypothesis_dir(hid) / "strategy_v1.py"
    path.write_text(path.read_text(encoding="utf-8") + "changed = True\n", encoding="utf-8")
    with pytest.raises(ValueError, match="kimliği"):
        package_candidate(root, hid)


def test_reproduction_recalculates_and_reports_mismatch_without_scientific_writes(qualified):
    root, hid, identity = qualified
    paths = paths_for(root)
    before = {path: path.read_bytes() for folder in (paths.state, paths.research)
              for path in folder.rglob("*") if path.is_file()}
    result = reproduce_candidate(root, hid)
    assert result["candidate_id"] == identity and result["historical_only"]
    assert result["matches"] is False
    assert "test.net_return" in result["mismatches"]
    assert result["metrics"]["test"]["net_return"] == 0
    after = {path: path.read_bytes() for folder in (paths.state, paths.research)
             for path in folder.rglob("*") if path.is_file()}
    assert after == before


def test_reproduction_guard_blocks_import_time_io_and_restores_previous_scope(qualified, monkeypatch):
    from lab.harness import runner

    root, hid, _ = qualified
    old_scope = runner.strategy_scope

    def attempt_io(path, source):
        with runner.strategy_scope():
            return (root / "README.md").read_text(encoding="utf-8")

    monkeypatch.setattr(runner, "_import_strategy", attempt_io)
    with pytest.raises(PermissionError, match="blocked"):
        reproduce_candidate(root, hid)
    assert runner.strategy_scope is old_scope


def test_sealed_product_verifies_after_engine_upgrade_while_still_catching_tampering(qualified, monkeypatch):
    root, hid, identity = qualified
    module = import_module("lab.native.publish")
    product = package_candidate(root, hid)
    target = root / product["path"]
    original_engine = read_json(target / "reproduction.json")["engine_id"]
    upgraded_engine = "a" * 64
    assert upgraded_engine != original_engine

    monkeypatch.setattr(candidate, "_engine_id", lambda: upgraded_engine)
    monkeypatch.setattr(candidate, "_LOADED_ENGINE", upgraded_engine)
    module._PACKAGE_CACHE.clear()

    assert package_candidate(root, hid) == product
    assert read_json(target / "reproduction.json")["engine_id"] == original_engine

    with monkeypatch.context() as patch:
        patch.setattr(module, "_bound_candidate", lambda *a, **kw: pytest.fail("Cache should serve unchanged sealed product"))
        assert package_candidate(root, hid) == product

    reproduced = reproduce_candidate(root, hid)
    assert reproduced["candidate_id"] == identity and reproduced["historical_only"]

    # Tampering with any sealed product file is still rejected after engine upgrade.
    product_strategy = target / "strategy.py"
    original_product_strategy = product_strategy.read_bytes()
    product_strategy.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="different contents"):
        package_candidate(root, hid)
    product_strategy.write_bytes(original_product_strategy)

    # Tampering with reproduction.json engine_id is still rejected.
    repro_path = target / "reproduction.json"
    original_repro = repro_path.read_bytes()
    tampered_repro = read_json(repro_path)
    tampered_repro["engine_id"] = "b" * 64
    atomic_write_json(repro_path, tampered_repro)
    with pytest.raises(ValueError, match="kimliği"):
        package_candidate(root, hid)
    repro_path.write_bytes(original_repro)

    # Symlink in sealed product is still rejected.
    repro_path.unlink()
    repro_path.symlink_to(root / "README.md")
    with pytest.raises(ValueError, match="symbolic links"):
        package_candidate(root, hid)
    repro_path.unlink()
    repro_path.write_bytes(original_repro)

    # Tampering with the underlying research source is still rejected after engine upgrade.
    research_strategy = paths_for(root).hypothesis_dir(hid) / "strategy_v1.py"
    research_strategy.write_text(research_strategy.read_text(encoding="utf-8") + "tampered = True\n", encoding="utf-8")
    with pytest.raises(ValueError, match="kimliği"):
        package_candidate(root, hid)


def test_unpackaged_qualified_candidate_still_requires_current_engine(qualified, monkeypatch):
    root, hid, _ = qualified
    upgraded_engine = "b" * 64
    monkeypatch.setattr(candidate, "_engine_id", lambda: upgraded_engine)
    monkeypatch.setattr(candidate, "_LOADED_ENGINE", upgraded_engine)
    with pytest.raises(ValueError, match="kimliği"):
        package_candidate(root, hid)
    assert not (root / "products").exists()
