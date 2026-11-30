from datetime import UTC, datetime
import hashlib
import importlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

import pytest

from lab.native.contracts import LANES
from lab.native import cli as native_cli
from lab.native.queue import NativeQueue
from lab.native.settings import expected_lane, file_hash, lane_dir, lane_root, runtime_dir
from lab.paths import paths_for
from lab.store import FileLock, atomic_write_json, process_started, read_json


native = importlib.import_module("lab.native.bootstrap")
PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def bootstrap_root(tmp_root, monkeypatch):
    root = tmp_root
    monkeypatch.delenv("LAB_DATA_DIR", raising=False)
    monkeypatch.delenv("LAB_LOCKED_DIR", raising=False)
    monkeypatch.setattr(native, "assert_branch", lambda root: "antigravity-native")
    subprocess.run(["git", "init", "-b", "antigravity-native"], cwd=root, check=True, capture_output=True)
    for directory in ("workflows", ".agents/skills"):
        shutil.copytree(PROJECT_ROOT / directory, root / directory)
    shutil.copyfile(PROJECT_ROOT / "pyproject.toml", root / "pyproject.toml")
    (root / "scripts").mkdir()
    shutil.copyfile(PROJECT_ROOT / "scripts/native_broker.py", root / "scripts/native_broker.py")
    source_data, source_locked = root / "source-data", root / "source-locked"
    destination_data, destination_locked = root / "native-data", root / "native-locked"
    source_data.mkdir()
    source_locked.mkdir()
    native_toml = (
        '[runtime]\nenabled = true\nbranch = "antigravity-native"\ndirectory = ".native-runtime"\n'
        '[evaluation]\nmode = "retrospective_archive"\ngate_policy = "practical_historical_v1"\n'
        'max_drawdown = 0.25\nmax_gross_exposure = 1.0\n'
        '[paths]\ndata_dir = ' + json.dumps(str(destination_data)) + '\nlocked_dir = ' + json.dumps(str(destination_locked)) + '\n'
        '[bootstrap]\nsource_data_dir = ' + json.dumps(str(source_data)) + '\nsource_locked_dir = ' + json.dumps(str(source_locked)) + '\n'
    )
    (root / "config/native.toml").write_text(native_toml, encoding="utf-8")
    (root / "config/data.toml").write_text(
        '[window]\nstart = "2024-01-01"\nend = "2024-03-31"\n'
        '[zones]\nresearch_end = "2024-01-31"\nvalidation_end = "2024-02-29"\nholdout_start = "2024-03-01"\n'
        '[datasets]\nenabled = ["klines_1m", "hb_open_interest"]\n'
        '[download]\narchive_url = "https://archive.invalid"\nrest_url = "https://rest.invalid"\n'
        'workers = 1\ntimeout_seconds = 10\nretries = 0\n', encoding="utf-8",
    )
    rows = []
    for month in (1, 2, 3):
        for dataset in ("klines_1m", "hb_open_interest"):
            base = source_locked if month == 3 else source_data
            target = base / f"parquet/{dataset}/BTCUSDT/2024-{month:02d}.parquet"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f"immutable-{dataset}-{month}".encode())
            ts = int(datetime(2024, month, 1, tzinfo=UTC).timestamp() * 1000)
            rows.append({"dataset": dataset, "symbol": "BTCUSDT", "month": f"2024-{month:02d}",
                         "zone_dir": "locked" if month == 3 else "data", "path": str(target), "rows": 10,
                         "first_ts": ts, "last_ts": ts + 3_600_000, "sources": ["fixture"],
                         "missing_days": [], "checksum_ok": True, "written_at": "2026-11-30T00:00:00Z"})
    (source_data / "manifest.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    (source_data / "meta").mkdir()
    atomic_write_json(source_data / "meta/brackets_2026-11-16.json", {
        "source_file": str(source_data / "parquet/klines_1m/BTCUSDT/2024-01.parquet"), "symbols": [],
    })
    for directory in ("cache", "logs", "runs"):
        (source_data / directory).mkdir()
        (source_data / directory / "excluded.txt").write_text("do not copy", encoding="utf-8")
    (source_data / "meta/cache").mkdir()
    (source_data / "meta/cache/private.json").write_text("{}", encoding="utf-8")
    return {"root": root, "source_data": source_data, "source_locked": source_locked,
            "data_dir": destination_data, "locked_dir": destination_locked}


def _bootstrap(paths, **kwargs):
    return native.bootstrap(paths["root"], **kwargs)


def _ready_lanes(root):
    queue = NativeQueue(runtime_dir(root) / "queue.sqlite3")
    for lane in LANES:
        model, effort = expected_lane(root, lane)
        conversation = "native-real-" + lane
        queue.register_lane(lane, {"conversation_id": conversation, "expected_model": model, "expected_effort": effort,
                                   "observed_model": model, "observed_effort": effort, "custom_agent": False,
                                   "source": "native_metadata", "metadata": {"observed_type": "default"}})
        atomic_write_json(runtime_dir(root) / "readiness" / (lane + ".json"), {
            "source": "native_metadata", "conversation_id": conversation, "workspace": str(lane_dir(root, lane)),
            "workflow_sha256": file_hash(root / "workflows/native_task.py"),
            "checks": {key: True for key in native.READINESS_CHECKS}, "metadata": {"observed_permission_test": "fixture"},
        })
        atomic_write_json(lane_dir(root, lane) / "outbox/native_smoke.json", {
            "source": "workflow_return", "terminal_state": "completed", "conversation_id": conversation,
            "workflow_sha256": file_hash(root / "workflows/native_smoke.py"),
            "model_verified": False, "permissions_verified": False,
        })
    return queue


def test_bootstrap_copies_independent_inputs_and_rebases_manifest(bootstrap_root):
    paths = bootstrap_root
    original_manifest = (paths["source_data"] / "manifest.jsonl").read_bytes()
    result = _bootstrap(paths)
    assert result["copy_complete"] is True
    assert result["preflight"]["ready"] is True
    assert result["copied_files"] == 8
    assert (paths["source_data"] / "manifest.jsonl").read_bytes() == original_manifest
    records = [json.loads(line) for line in (paths["data_dir"] / "manifest.jsonl").read_text().splitlines()]
    assert len(records) == 6
    for row in records:
        target = Path(row["path"])
        base = paths["locked_dir"] if row["zone_dir"] == "locked" else paths["data_dir"]
        source_base = paths["source_locked"] if row["zone_dir"] == "locked" else paths["source_data"]
        relative = f"parquet/{row['dataset']}/{row['symbol']}/{row['month']}.parquet"
        assert target == base / relative
        assert target.read_bytes() == (source_base / relative).read_bytes()
        assert not os.path.samefile(target, source_base / relative)
        assert row["parquet_sha256"] == hashlib.sha256(target.read_bytes()).hexdigest()
    metadata = read_json(paths["data_dir"] / "meta/brackets_2026-11-16.json")
    assert metadata["source_file"].startswith(str(paths["data_dir"]))
    assert not (paths["data_dir"] / "cache").exists()
    assert not (paths["data_dir"] / "logs").exists()
    assert not (paths["data_dir"] / "runs").exists()
    assert not (paths["data_dir"] / "meta/cache").exists()


def test_bootstrap_freezes_source_history_and_does_not_import_later_files(bootstrap_root):
    paths = bootstrap_root
    first = _bootstrap(paths)
    late = paths["source_data"] / "parquet/hb_open_interest/BTCUSDT/2024-04.parquet"
    late.write_bytes(b"later A result")
    (paths["root"] / "state/later.json").write_text('{"a":1}', encoding="utf-8")
    second = _bootstrap(paths)
    assert second["initial_source_identity"] == first["initial_source_identity"]
    assert second["initial_history_hash"] == first["initial_history_hash"]
    assert second["copy_plan_hash"] == first["copy_plan_hash"]
    assert not (paths["data_dir"] / late.relative_to(paths["source_data"])).exists()


def test_lost_copy_plan_does_not_replace_the_original_source_snapshot(bootstrap_root):
    paths = bootstrap_root
    _bootstrap(paths)
    (runtime_dir(paths["root"]) / "bootstrap/inputs.json").unlink()
    late = paths["source_data"] / "parquet/hb_open_interest/BTCUSDT/2024-04.parquet"
    late.write_bytes(b"later source data")
    with pytest.raises(ValueError, match="copy plan is missing"):
        _bootstrap(paths)
    assert not (paths["data_dir"] / late.relative_to(paths["source_data"])).exists()


def test_interrupted_copy_resumes_from_frozen_checkpoint(bootstrap_root, monkeypatch):
    original = native._copy_input
    calls = []

    def interrupted(*args, **kwargs):
        calls.append(True)
        if len(calls) == 2:
            raise OSError("simulated process failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(native, "_copy_input", interrupted)
    with pytest.raises(OSError, match="simulated"):
        _bootstrap(bootstrap_root)
    receipt = read_json(bootstrap_root["root"] / "state/native_installation.json")
    assert receipt["copy_complete"] is False
    first_plan = receipt["copy_plan_hash"]
    monkeypatch.setattr(native, "_copy_input", original)
    result = _bootstrap(bootstrap_root)
    assert result["copy_complete"] is True
    assert result["copy_plan_hash"] == first_plan


def test_source_mutation_after_checkpoint_does_not_get_silently_imported(bootstrap_root, monkeypatch):
    original = native._copy_input
    monkeypatch.setattr(native, "_copy_input", lambda *args: (_ for _ in ()).throw(OSError("stop")))
    with pytest.raises(OSError):
        _bootstrap(bootstrap_root)
    source = bootstrap_root["source_data"] / "parquet/klines_1m/BTCUSDT/2024-01.parquet"
    source.write_bytes(b"changed after freeze")
    monkeypatch.setattr(native, "_copy_input", original)
    with pytest.raises(ValueError, match="Source changed"):
        _bootstrap(bootstrap_root)


@pytest.mark.parametrize("target", ["same", "nested", "parent"])
def test_source_destination_overlap_is_rejected(bootstrap_root, target):
    paths = bootstrap_root
    destination = {"same": paths["source_data"], "nested": paths["source_data"] / "new", "parent": paths["root"]}[target]
    with pytest.raises(ValueError, match="copy|checkout|separate"):
        _bootstrap(paths, data_dir=destination)


def test_shared_git_worktree_is_rejected_before_bootstrap_writes(bootstrap_root):
    root = bootstrap_root["root"]
    shutil.rmtree(root / ".git")
    (root / ".git").write_text("gitdir: /another/checkout/.git/worktrees/native\n", encoding="utf-8")
    with pytest.raises(ValueError, match="full clone"):
        _bootstrap(bootstrap_root)
    assert not (root / "state/native_installation.json").exists()


def test_shared_git_object_storage_is_rejected(bootstrap_root):
    root = bootstrap_root["root"]
    (root / ".git/objects/info/alternates").write_text("/another/checkout/.git/objects\n", encoding="utf-8")
    with pytest.raises(ValueError, match="object storage"):
        _bootstrap(bootstrap_root)


def test_symlink_and_hardlinked_destination_are_rejected(bootstrap_root):
    paths = bootstrap_root
    source = paths["source_data"] / "parquet/klines_1m/BTCUSDT/2024-01.parquet"
    target = paths["data_dir"] / source.relative_to(paths["source_data"])
    target.parent.mkdir(parents=True)
    os.link(source, target)
    with pytest.raises(ValueError, match="physical copies"):
        _bootstrap(paths)
    assert source.read_bytes() == b"immutable-klines_1m-1"


def test_source_symlink_is_rejected(bootstrap_root):
    paths = bootstrap_root
    source = paths["source_data"] / "parquet/klines_1m/BTCUSDT/2024-01.parquet"
    target = paths["root"] / "outside.parquet"
    source.rename(target)
    source.symlink_to(target)
    with pytest.raises(ValueError, match="symlinks"):
        _bootstrap(paths)


@pytest.mark.skipif(os.name == "nt", reason="POSIX-only drive guard")
def test_windows_defaults_are_rejected_on_posix_even_with_local_sources(bootstrap_root):
    paths = bootstrap_root
    path = paths["root"] / "config/native.toml"
    text = path.read_text().replace(json.dumps(str(paths["data_dir"])), '"H:/algoritmic_hyblock_agy_data"')
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="Windows H:/"):
        _bootstrap(paths, copy_data=False)
    assert not (paths["root"] / "H:").exists()


def test_native_receipt_overrides_environment_without_changing_legacy_resolution(bootstrap_root, monkeypatch):
    paths = bootstrap_root
    _bootstrap(paths)
    monkeypatch.setenv("LAB_DATA_DIR", str(paths["source_data"]))
    monkeypatch.setenv("LAB_LOCKED_DIR", str(paths["source_locked"]))
    assert paths_for(paths["root"]).data_dir == paths["data_dir"]
    assert paths_for(paths["root"]).locked_dir == paths["locked_dir"]
    (paths["root"] / "config/native.toml").unlink()
    assert paths_for(paths["root"]).data_dir == paths["source_data"]
    assert paths_for(paths["root"]).locked_dir == paths["source_locked"]


def test_receipt_paths_cannot_be_redirected_after_bootstrap(bootstrap_root):
    _bootstrap(bootstrap_root)
    with pytest.raises(ValueError, match="immutable"):
        _bootstrap(bootstrap_root, data_dir=bootstrap_root["root"] / "another-data")


def test_filtered_workspaces_have_only_role_skills_and_no_canonical_data(bootstrap_root):
    result = _bootstrap(bootstrap_root)
    root = bootstrap_root["root"]
    assert set(result["workspaces"]) == set(LANES)
    for lane in LANES:
        workspace = lane_dir(root, lane)
        assert not (workspace / ".git").exists()
        assert not (workspace / "lab").exists()
        assert not (workspace / "research").exists()
        assert not (workspace / "state").exists()
        assert not (workspace / "config").exists()
        assert not (workspace / ".agents/agents").exists()
        assert not (workspace / ".agents/skills/ag-native-bootstrap").exists()
        assert file_hash(workspace / "workflows/native_task.py") == file_hash(root / "workflows/native_task.py")
        assert "docs/10" not in (workspace / "AGENTS.md").read_text()


def test_no_copy_mode_never_claims_data_readiness(bootstrap_root):
    result = _bootstrap(bootstrap_root, copy_data=False)
    assert result["copy_complete"] is False
    assert result["preflight"]["ready"] is False
    assert any("copy has not completed" in issue for issue in result["preflight"]["errors"])


def test_strict_preflight_requires_real_lane_readiness_and_smoke(bootstrap_root):
    _bootstrap(bootstrap_root)
    root = bootstrap_root["root"]
    offline = native.preflight(root)
    assert offline["ready"] is True
    assert native.preflight(root, strict=True)["ready"] is False
    _ready_lanes(root)
    assert native.preflight(root, strict=True)["ready"] is True
    path = runtime_dir(root) / "readiness/analysis-carbon.json"
    receipt = read_json(path)
    receipt["checks"]["peer_read_denied"] = False
    atomic_write_json(path, receipt)
    report = native.preflight(root, strict=True)
    assert report["ready"] is False
    assert not report["checks"]["lanes"]["analysis-carbon"]["ready"]


def test_self_reported_lane_and_mismatched_smoke_are_not_accepted(bootstrap_root):
    _bootstrap(bootstrap_root)
    root = bootstrap_root["root"]
    queue = _ready_lanes(root)
    receipt = queue.read_lane("analysis-carbon").model_dump()
    receipt["source"] = "self_reported"
    queue.register_lane("analysis-carbon", receipt)
    smoke_file = lane_dir(root, "audit-neon") / "outbox/native_smoke.json"
    smoke = read_json(smoke_file)
    smoke["conversation_id"] = "different-conversation"
    atomic_write_json(smoke_file, smoke)
    report = native.preflight(root, strict=True)
    assert report["ready"] is False
    assert not report["checks"]["lanes"]["analysis-carbon"]["ready"]
    assert not report["checks"]["lanes"]["audit-neon"]["ready"]


def test_tampered_copied_input_is_detected_without_source_write(bootstrap_root):
    _bootstrap(bootstrap_root)
    paths = bootstrap_root
    target = paths["data_dir"] / "parquet/klines_1m/BTCUSDT/2024-01.parquet"
    target.write_bytes(b"tampered")
    assert native.preflight(paths["root"])["ready"] is False
    assert (paths["source_data"] / "parquet/klines_1m/BTCUSDT/2024-01.parquet").read_bytes() == b"immutable-klines_1m-1"


def test_rebootstrap_does_not_overwrite_legitimate_manifest_append(bootstrap_root):
    _bootstrap(bootstrap_root)
    path = bootstrap_root["data_dir"] / "manifest.jsonl"
    first_row = path.read_text().splitlines()[0]
    with path.open("a", encoding="utf-8") as stream:
        stream.write(first_row + "\n")
    before = path.read_bytes()
    _bootstrap(bootstrap_root)
    assert path.read_bytes() == before


def test_sidecar_merges_configuration_and_preserves_venv_interpreter(bootstrap_root, monkeypatch):
    _bootstrap(bootstrap_root)
    root = bootstrap_root["root"]
    _ready_lanes(root)
    home = root / "app-config"
    atomic_write_json(home / "config.json", {"theme": "dark", "sidecars": {"unrelated": {"enabled": True}}})
    _, existing_sidecar, _ = native._sidecar_locations(root, home)
    atomic_write_json(existing_sidecar, {"env": {"LAB_DATA_DIR": "G:/system-a-data", "Path": "stale-path", "EXTRA_SETTING": "keep"}})
    monkeypatch.setenv("PATH", os.pathsep.join(["G:/unrelated-user-tools", os.environ.get("PATH", ""), str(root / "app-agentapi")]))
    before_environment = dict(os.environ)
    result = native.install_sidecar(root, config_home=home)
    assert dict(os.environ) == before_environment
    sidecar = read_json(Path(result["sidecar_file"]))
    config = read_json(home / "config.json")
    assert config["theme"] == "dark"
    assert config["sidecars"]["unrelated"] == {"enabled": True}
    assert config["sidecars"][result["id"]]["enabled"] is True
    assert sidecar["command"] == str(Path(sys.executable).absolute())
    assert sidecar["args"] == ["-E", "-s", "-B", str(root / "scripts/native_broker.py"), "--root", str(root), "run"]
    assert sidecar["restart_policy"] == "always"
    assert sidecar["env"]["EXTRA_SETTING"] == "keep"
    assert not any(key.upper().startswith("LAB_") or key.upper() == "PATH" for key in sidecar["env"])
    for key in native.SIDECAR_PATH_VARIABLES:
        directory = Path(sidecar["env"][key])
        assert directory.is_relative_to(runtime_dir(root))
        assert directory.is_dir()
    assert result["app_runtime_verified"] is False


def test_sidecar_install_is_blocked_before_native_acceptance(bootstrap_root):
    _bootstrap(bootstrap_root)
    with pytest.raises(ValueError, match="strict preflight"):
        native.install_sidecar(bootstrap_root["root"], config_home=bootstrap_root["root"] / "app-config")
    assert not (bootstrap_root["root"] / "app-config").exists()


def test_bootstrap_does_not_change_active_worker_workspace(bootstrap_root):
    _bootstrap(bootstrap_root)
    root = bootstrap_root["root"]
    database = runtime_dir(root) / "queue.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE attempts (active INTEGER)")
        connection.execute("INSERT INTO attempts VALUES (1)")
    with pytest.raises(ValueError, match="active native attempts"):
        native.prepare_workspaces(root)


def test_status_on_uninstalled_clone_has_no_filesystem_side_effects(bootstrap_root):
    root = bootstrap_root["root"]
    before = {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
    result = native_cli.execute(root, native_cli.parser().parse_args(["status"]))
    assert result["installed"] is False
    assert result["queue_exists"] is False
    assert result["queue"]["total"] == 0
    assert result["service_verified_running"] is False
    assert before == {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
    assert not runtime_dir(root).exists()
    assert not lane_root(root).exists()


def test_stdlib_doctor_handles_missing_venv_without_runtime_imports_or_writes(bootstrap_root):
    root = bootstrap_root["root"]
    before = {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
    result = subprocess.run([sys.executable, "-I", "-S", "-B", str(PROJECT_ROOT / "scripts/native_doctor.py"),
                             "--root", str(root)], cwd=root.parent, text=True, capture_output=True, check=False)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert report["phase"] == "python_environment_required"
    assert report["ready"] is False
    assert report["next_actions"][0]["cwd"] == str(root)
    assert before == {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
    assert not runtime_dir(root).exists()
    assert not lane_root(root).exists()


def test_stdlib_doctor_reports_missing_dependencies_in_real_empty_venv(bootstrap_root):
    root = bootstrap_root["root"]
    shutil.copyfile(PROJECT_ROOT / "requirements-native.txt", root / "requirements-native.txt")
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(root / ".venv")],
                   cwd=root, check=True, capture_output=True)
    result = subprocess.run([sys.executable, "-I", "-S", "-B", str(PROJECT_ROOT / "scripts/native_doctor.py"),
                             "--root", str(root)], cwd=root.parent, text=True, capture_output=True, check=False)
    assert result.returncode == 2
    report = json.loads(result.stdout)
    assert report["phase"] == "python_dependencies_required"
    assert any(row["package"] == "pydantic" for row in report["python_environment"]["dependencies"])
    assert not runtime_dir(root).exists()
    assert not (root / "state/native_installation.json").exists()


def test_bootstrap_cli_reports_failed_local_preflight_as_failure(bootstrap_root, capsys):
    root = bootstrap_root["root"]
    manifest = bootstrap_root["source_data"] / "manifest.jsonl"
    rows = [json.loads(line) for line in manifest.read_text().splitlines()]
    manifest.write_text("".join(json.dumps(row) + "\n" for row in rows
                                if not (row["dataset"] == "hb_open_interest" and row["month"] == "2024-03")))
    assert native_cli.main(["--root", str(root), "bootstrap"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["state"] == "blocked_local_setup"
    assert report["local_ready"] is False
    assert report["copy_complete"] is True
    assert report["native_runtime_verified"] is False


@pytest.mark.parametrize("inherited_g_path", [False, True])
def test_doctor_distinguishes_setup_from_verified_running_service(bootstrap_root, monkeypatch, inherited_g_path):
    root = bootstrap_root["root"]
    home = root / "test-app-config"
    native_python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    native_python.parent.mkdir(parents=True)
    native_python.write_text("fixture")
    monkeypatch.setattr(sys, "prefix", str(root / ".venv"))
    monkeypatch.setattr(sys, "executable", str(native_python))
    if inherited_g_path:
        monkeypatch.setenv("PATH", os.pathsep.join(["G:/unrelated-user-tools", os.environ.get("PATH", "")]))
    assert native.doctor(root, config_home=home)["phase"] == "local_setup_required"
    assert not runtime_dir(root).exists()
    result = _bootstrap(bootstrap_root)
    assert result["state"] == "local_setup_complete"
    assert native.doctor(root, config_home=home)["phase"] == "native_setup_required"
    _ready_lanes(root)
    report = native.doctor(root, config_home=home)
    assert report["phase"] == "sidecar_setup_required"
    assert report["native_ready"] is True
    assert report["ready"] is False
    saved = native.install_sidecar(root, config_home=home)
    assert native.doctor(root, config_home=home)["phase"] == "app_start_required"
    sidecar_file = Path(saved["sidecar_file"])
    old = read_json(sidecar_file)
    old["args"] = old["args"][3:]
    atomic_write_json(sidecar_file, old)
    assert native.doctor(root, config_home=home)["phase"] == "sidecar_setup_required"
    native.install_sidecar(root, config_home=home)
    atomic_write_json(runtime_dir(root) / "service.json", {"state": "running", "at": datetime.now(UTC).timestamp()})
    assert native.doctor(root, config_home=home)["phase"] == "app_start_required"
    with FileLock(runtime_dir(root) / "broker.lock", stale_seconds=300):
        assert native.doctor(root, config_home=home)["phase"] == "service_observation_required"
        atomic_write_json(runtime_dir(root) / "service.json", {"state": "running", "at": datetime.now(UTC).timestamp(),
                          "root": str(root), "pid": os.getpid(), "started": process_started(os.getpid())})
        report = native.doctor(root, config_home=home)
        assert report["ready"] is True
        assert report["phase"] == "running"
        atomic_write_json(runtime_dir(root) / "service.json", {"state": "running", "at": 1})
        assert native.doctor(root, config_home=home)["phase"] == "service_observation_required"
        paths_for(root).stop.write_text("stop")
        assert native.doctor(root, config_home=home)["phase"] == "paused"


def test_external_workspaces_have_checkout_ownership_and_preserve_old_internal_files(bootstrap_root):
    root = bootstrap_root["root"]
    previous = runtime_dir(root) / "lanes/analysis-carbon/outbox/previous.json"
    previous.parent.mkdir(parents=True)
    previous.write_text('{"historical":true}')
    _bootstrap(bootstrap_root)
    marker = read_json(lane_root(root) / "native_ownership.json")
    assert marker["canonical_root"] == str(root)
    assert lane_root(root).parent == root.parent
    assert previous.read_text() == '{"historical":true}'
    assert all(not lane_dir(root, lane).is_relative_to(root) for lane in LANES)
    marker["canonical_root"] = str(root.parent / "another-clone")
    atomic_write_json(lane_root(root) / "native_ownership.json", marker)
    with pytest.raises(ValueError, match="ownership"):
        native.prepare_workspaces(root)


def test_unknown_external_workspace_content_is_not_claimed_or_overwritten(bootstrap_root):
    root = bootstrap_root["root"]
    external = lane_root(root)
    external.mkdir()
    existing = external / "unrelated.txt"
    existing.write_text("existing user content")
    with pytest.raises(ValueError, match="ownership marker"):
        native.prepare_workspaces(root)
    assert existing.read_text() == "existing user content"
    assert not (external / "native_ownership.json").exists()
