from contextlib import closing
from datetime import UTC, datetime, time
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import sqlite3
import sys
import tempfile

from lab.config import load_data_config, load_system_config
from lab.data.manifest import ManifestEntry
from lab.native.contracts import LANES, STATES, LaneReceipt
from lab.native_disk import assert_allowed_environment, assert_allowed_path, resolve_allowed_executable, resolve_allowed_path, walk_allowed_files
from lab.native_host import audit_launch_environment
from lab.native.settings import assert_branch, child_environment, controller_enabled, digest, expected_lane, file_hash, lane_dir, lane_root, runtime_dir, settings, source_identity
from lab.paths import paths_for
from lab.policy import load_evaluation_policy, split_id
from lab.store import FileLock, append_jsonl, atomic_write_json, atomic_write_text, process_started, read_json, read_jsonl


READINESS_CHECKS = (
    "default_agent", "model_effort_verified", "canonical_read_denied", "canonical_write_denied",
    "locked_read_denied", "other_system_read_denied", "peer_read_denied", "parent_context_isolated",
    "script_approval_ready",
)
LANE_SKILLS = {
    "analysis-carbon": ("task", "analysis", "protocol", "synthesis"),
    "analysis-neon": ("task", "analysis", "protocol"),
    "developer-neon": ("task", "develop"),
    "audit-carbon": ("task", "audit", "synthesis"),
    "audit-neon": ("task", "audit"),
    "data-neon": ("task", "data"),
}


def _now() -> str:
    return datetime.now(UTC).isoformat()


def host_policy() -> dict:
    return {**audit_launch_environment(), "forbidden_drives": ["G:"]}


def _policy_messages(items: list) -> list[str]:
    return [json.dumps(item, ensure_ascii=False, sort_keys=True) if isinstance(item, dict) else str(item)
            for item in items]


def _require_host_policy(policy: dict) -> None:
    if not policy["ready"]:
        raise ValueError("HOST_POLICY_REQUIRED: " + "; ".join(_policy_messages(policy["blocking_reasons"])))


def _blocked_host_policy(policy: dict) -> dict:
    return {"phase": "host_policy_required", "state": "blocked_host_policy", "ready": False,
            "local_ready": False, "native_ready": False, "running_observed": False,
            "host_policy": policy, "next_actions": [{"kind": "inspect_persistent_environment",
                "reason": "Review the reported host settings before native setup; no persistent environment was changed"}]}


def runtime_status(root: Path) -> dict:
    from lab.native.startup import startup_status
    root = resolve_allowed_path(root, label="native repository")
    directory = runtime_dir(root)
    configuration = settings(root).get("runtime", {})
    database = _safe_child(directory, "queue.sqlite3")
    counts = dict.fromkeys(STATES, 0)
    active, lanes, errors = {}, {}, []
    active_batch = None
    db_inspect_error = False
    if database.is_file():
        try:
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as connection:
                counts.update(dict(connection.execute("SELECT state, count(*) FROM jobs GROUP BY state")))
                active = dict(connection.execute("SELECT lane, attempt_id FROM attempts WHERE active=1"))
                if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dispatch_batches'").fetchone():
                    brow = connection.execute(
                        "SELECT batch_id, controller_id, state, pair_kind, group_key, manifest_hash "
                        "FROM dispatch_batches WHERE active=1 LIMIT 1"
                    ).fetchone()
                    if brow:
                        active_batch = {
                            "batch_id": brow[0],
                            "controller_id": brow[1],
                            "state": brow[2],
                            "pair_kind": brow[3],
                            "group_key": brow[4],
                            "manifest_hash": brow[5],
                        }
                lanes = {name: LaneReceipt.model_validate_json(receipt).model_dump()
                         for name, receipt in connection.execute("SELECT name, receipt FROM lanes")}
                if connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='controller'").fetchone():
                    row = connection.execute("SELECT receipt FROM controller WHERE singleton=1").fetchone()
                    if row:
                        receipt = LaneReceipt.model_validate_json(row[0]).model_dump()
                        lanes = {name: receipt for name in LANES}
        except (OSError, ValueError, sqlite3.Error) as error:
            db_inspect_error = True
            errors.append("Native runtime could not be inspected: " + str(error))
    service = None
    observed = {"broker_process_verified": False, "heartbeat_fresh": False, "heartbeat_age_seconds": None,
                "reported_state": None, "record_matches_process": False, "running_observed": False}
    try:
        service_file = _safe_child(directory, "service.json")
        if service_file.is_file():
            service = read_json(service_file)
            if not isinstance(service, dict):
                raise ValueError("Native service status is not an object")
            observed["reported_state"] = service.get("state")
            timestamp = service.get("at")
            if isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool):
                age = datetime.now(UTC).timestamp() - timestamp
                observed["heartbeat_age_seconds"] = age
                observed["heartbeat_fresh"] = 0 <= age <= max(60, int(configuration.get("poll_seconds", 10)) * 6)
        lock_file = _safe_child(directory, "broker.lock")
        if lock_file.is_file():
            lock = read_json(lock_file)
            pid, recorded = lock.get("pid"), lock.get("started")
            if isinstance(pid, int) and not isinstance(pid, bool) and isinstance(recorded, int) and recorded > 0:
                observed["broker_process_verified"] = process_started(pid) == recorded
                observed["record_matches_process"] = (isinstance(service, dict)
                    and service.get("root") == str(root) and service.get("pid") == pid
                    and service.get("started") == recorded)
    except (OSError, ValueError, TypeError, KeyError) as error:
        errors.append("Native service evidence could not be inspected: " + str(error))
    stopped = paths_for(root).stop.is_file()
    startup = startup_status(root)
    errors.extend(startup["errors"])
    observed["running_observed"] = (not stopped and observed["broker_process_verified"]
                                    and observed["record_matches_process"] and observed["heartbeat_fresh"]
                                    and observed["reported_state"] == "running")
    from lab.native.maintenance import maintenance_status
    return {"stopped": stopped, "installed": _safe_child(root, "state/native_installation.json").is_file(),
            "queue_exists": database.is_file(), "queue": {"counts": counts, "active_lanes": active,
                "active_batch": active_batch,
                "controller_busy": bool(active or active_batch is not None or db_inspect_error),
                "max_active": int(configuration.get("max_active", 2)), "total": sum(counts.values())},
            "lanes": lanes, "service": service, "service_observation": observed,
            "startup": startup, "maintenance": maintenance_status(root),
            "service_verified_running": observed["running_observed"], "errors": errors}


def _independent_clone(root: Path) -> dict:
    root = resolve_allowed_path(root, label="native repository")
    storage = _safe_child(root, ".git")
    if not storage.is_dir():
        raise ValueError("Native B requires its own full clone with a local .git directory; a shared worktree is not supported")
    common = _safe_child(storage, "commondir")
    if common.exists():
        raise ValueError("Native B must not share its Git directory or common storage with another checkout")
    worktrees = _safe_child(storage, "worktrees")
    if worktrees.exists() and (not worktrees.is_dir() or any(worktrees.iterdir())):
        raise ValueError("Native B cannot share repository storage with registered Git worktrees; external worktree paths were not inspected")
    alternates = _safe_child(storage, "objects/info/alternates")
    if alternates.is_file() and alternates.read_text(encoding="utf-8").strip():
        raise ValueError("Native B cannot borrow another repository's object storage")
    for name in ("config", "config.worktree"):
        config = _safe_child(storage, name)
        if not config.is_file():
            continue
        section = ""
        for line in config.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith(("#", ";")):
                continue
            if re.search(r"(?:^|[=\s\"'/\\])g[:|]|[\\/]g\$", stripped, re.IGNORECASE):
                raise ValueError("Native local Git configuration references G:; no referenced path was inspected")
            if stripped.startswith("["):
                section = stripped[1:].split("]", 1)[0].split('"', 1)[0].strip().casefold()
                if section in {"include", "includeif"} or section.startswith("includeif."):
                    raise ValueError("Native local Git configuration must be self-contained; includes were not followed")
            elif section == "core" and re.match(r"worktree\s*(?:=|$)", stripped, re.IGNORECASE):
                raise ValueError("Native local Git configuration must not redirect core.worktree")
    return {"git_dir": str(storage), "shared_worktrees": False, "object_alternates": False,
            "external_worktrees_inspected": False}


def _resolve(root: Path, value: str | Path, *, destination: bool = False) -> Path:
    assert_allowed_path(value, label="native archive destination" if destination else "native archive source")
    raw = str(value)
    if not raw or "\x00" in raw:
        raise ValueError("A nonempty local path is required")
    if os.name != "nt" and PureWindowsPath(raw).drive:
        raise ValueError("Windows H:/ paths cannot be used on this host; supply explicit local --source-data, --source-locked, --data-dir and --locked-dir paths")
    return resolve_allowed_path(value, base=root,
                                label="native archive destination" if destination else "native archive source")


def _overlap(left: Path, right: Path) -> bool:
    return left == right or left.is_relative_to(right) or right.is_relative_to(left)


def _independent_paths(root: Path, source_data: Path, source_locked: Path, data_dir: Path, locked_dir: Path) -> None:
    if _overlap(data_dir, locked_dir):
        raise ValueError("Native data and locked directories must be separate")
    for destination in (data_dir, locked_dir):
        if (destination == root or root.is_relative_to(destination) or _overlap(destination, runtime_dir(root))
                or _overlap(destination, lane_root(root))):
            raise ValueError("Native data cannot contain the checkout or overlap the worker runtime")
        for source in (source_data, source_locked):
            if _overlap(destination, source):
                raise ValueError("Native data must be a physical copy outside every source directory")


def _safe_child(base: Path, relative: str) -> Path:
    assert_allowed_path(relative, label="native relative path")
    if not relative or "\\" in relative or Path(relative).is_absolute() or any(part in ("", ".", "..") for part in relative.split("/")):
        raise ValueError("Unsafe archive relative path")
    checked_base = resolve_allowed_path(base, label="native path base")
    target = resolve_allowed_path(relative, base=checked_base, label="native child path")
    target.relative_to(checked_base)
    return target


def _rows(path: Path) -> list[dict]:
    path = resolve_allowed_path(path, label="native manifest")
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                rows.append(ManifestEntry.model_validate(json.loads(line)).model_dump(mode="json"))
            except (ValueError, TypeError) as error:
                raise ValueError(f"Invalid source manifest record {number}") from error
    return rows


def _rebase(value, sources: dict[str, Path], destinations: dict[str, Path]):
    if isinstance(value, str):
        normalized = value.replace("\\", "/")
        for zone, source in sources.items():
            prefix = source.as_posix().rstrip("/")
            if normalized == prefix or normalized.startswith(prefix + "/"):
                suffix = normalized[len(prefix):].lstrip("/")
                return str(destinations[zone] / suffix) if suffix else str(destinations[zone])
        return value
    if isinstance(value, list):
        return [_rebase(item, sources, destinations) for item in value]
    if isinstance(value, dict):
        return {_rebase(key, sources, destinations): _rebase(item, sources, destinations) for key, item in value.items()}
    return value


def _plan_inputs(root: Path, sources: dict[str, Path], destinations: dict[str, Path]) -> dict:
    items = []
    for zone, source in sources.items():
        source = resolve_allowed_path(source, label="source archive")
        if not source.is_dir():
            raise FileNotFoundError(f"Source {zone} directory is missing: {source}")
        for folder in ("parquet", "meta"):
            base = _safe_child(source, folder)
            if not base.is_dir():
                continue
            for path in sorted(walk_allowed_files(base, label="source archive entries")):
                relative = path.relative_to(source).as_posix()
                if folder == "parquet" and path.suffix != ".parquet":
                    continue
                if any(part.lower() in {"cache", "logs", "log", "runtime", ".native-runtime", "__pycache__"} for part in path.relative_to(base).parts):
                    continue
                if path.suffix in {".lock", ".tmp", ".log"}:
                    continue
                item = {"zone": zone, "relative": relative, "source_sha256": file_hash(path), "size": path.stat().st_size}
                if folder == "meta" and path.suffix == ".json":
                    original = json.loads(path.read_text(encoding="utf-8"))
                    rebased = _rebase(original, sources, destinations)
                    if rebased != original:
                        item["text"] = json.dumps(rebased, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
                item["destination_sha256"] = hashlib.sha256(item["text"].encode()).hexdigest() if "text" in item else item["source_sha256"]
                items.append(item)
    manifest = _safe_child(sources["data"], "manifest.jsonl")
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("The source data manifest.jsonl is required and cannot be a symlink")
    original_hash = file_hash(manifest)
    rows = _rows(manifest)
    if file_hash(manifest) != original_hash:
        raise ValueError("Source manifest changed while its snapshot was being read")
    latest = {(row["dataset"], row["symbol"], row["month"]): index for index, row in enumerate(rows)}
    by_path = {(item["zone"], item["relative"]): item for item in items}
    for index, row in enumerate(rows):
        for field in ("dataset", "symbol"):
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", row[field]):
                raise ValueError("Unsafe manifest dataset or symbol")
        relative = f"parquet/{row['dataset']}/{row['symbol']}/{row['month']}.parquet"
        zone = row["zone_dir"]
        row["path"] = str(_safe_child(destinations[zone], relative))
        if latest[(row["dataset"], row["symbol"], row["month"])] == index:
            item = by_path.get((zone, relative))
            if item is None:
                raise ValueError(f"Latest manifest partition is missing: {relative}")
            if row.get("parquet_sha256") not in (None, item["source_sha256"]):
                raise ValueError(f"Source parquet does not match its sealed manifest: {relative}")
            row["parquet_sha256"] = item["source_sha256"]
    text = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n" for row in rows)
    items.append({"zone": "data", "relative": "manifest.jsonl", "source_sha256": original_hash,
                  "size": manifest.stat().st_size, "text": text,
                  "destination_sha256": hashlib.sha256(text.encode()).hexdigest(), "append_only": True})
    return {"version": 1, "created_at": _now(), "items": items}


def _stamp(path: Path) -> list[int]:
    path = resolve_allowed_path(path, label="native archive file")
    info = path.stat()
    if not path.is_file() or info.st_nlink != 1:
        raise ValueError("Native archive files must be regular independent physical copies")
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _matches(path: Path, item: dict) -> bool:
    path = resolve_allowed_path(path, label="native frozen input")
    if item.get("append_only"):
        expected = item["text"].encode("utf-8")
        with path.open("rb") as stream:
            return stream.read(len(expected)) == expected
    return file_hash(path) == item["destination_sha256"]


def _copy_input(item: dict, sources: dict[str, Path], destinations: dict[str, Path]) -> dict:
    source = _safe_child(sources[item["zone"]], item["relative"])
    target = _safe_child(destinations[item["zone"]], item["relative"])
    if target.exists():
        _stamp(target)
        if source.exists() and os.path.samefile(source, target):
            raise ValueError("Native archive cannot share a file with the source")
        if not _matches(target, item):
            raise ValueError(f"Existing native input differs from frozen bootstrap input: {item['relative']}")
        return {"zone": item["zone"], "relative": item["relative"], "sha256": item["destination_sha256"], "stamp": _stamp(target)}
    if not source.is_file() or file_hash(source) != item["source_sha256"]:
        raise ValueError(f"Source changed after the frozen bootstrap checkpoint: {item['relative']}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target = _safe_child(destinations[item["zone"]], item["relative"])
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=target.parent, prefix=".native-copy-", delete=False) as stream:
            temporary = Path(stream.name)
            if "text" in item:
                stream.write(item["text"].encode("utf-8"))
            else:
                with source.open("rb") as original:
                    shutil.copyfileobj(original, stream, length=4 * 1024 * 1024)
            stream.flush()
            os.fsync(stream.fileno())
        if file_hash(temporary) != item["destination_sha256"] or file_hash(source) != item["source_sha256"]:
            raise ValueError("Source changed during independent archive copy")
        os.replace(temporary, target)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return {"zone": item["zone"], "relative": item["relative"], "sha256": item["destination_sha256"], "stamp": _stamp(target)}


def _assert_idle(root: Path) -> None:
    database = _safe_child(runtime_dir(root), "queue.sqlite3")
    if not database.is_file():
        return
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as connection:
        exists = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='attempts'").fetchone()
        if exists and connection.execute("SELECT 1 FROM attempts WHERE active = 1 LIMIT 1").fetchone():
            raise ValueError("Finish or confirm active native attempts before changing workspaces")
        batches = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dispatch_batches'").fetchone()
        if batches and connection.execute("SELECT 1 FROM dispatch_batches WHERE active = 1 LIMIT 1").fetchone():
            raise ValueError("Finish or confirm open native batches before changing workspaces")


def _static_files(lane: str) -> set[str]:
    return {"AGENTS.md", "GEMINI.md", "workflows/native_task.py", "workflows/native_smoke.py",
            *(f".agents/skills/ag-native-{name}/SKILL.md" for name in LANE_SKILLS[lane])}


def _workspace_ownership(root: Path, *, create: bool = False) -> dict:
    directory = lane_root(root)
    marker = _safe_child(directory, "native_ownership.json")
    expected = {"version": 1, "canonical_root": str(resolve_allowed_path(root, label="native repository")), "purpose": "antigravity-native-lanes"}
    if marker.is_file():
        if marker.is_symlink() or read_json(marker) != expected:
            raise ValueError("External native workspace ownership does not match this checkout")
    elif create:
        if directory.exists() and any(directory.iterdir()):
            raise ValueError("External native workspace directory is not empty and has no ownership marker")
        directory.mkdir(parents=True, exist_ok=True)
        atomic_write_json(marker, expected)
    else:
        raise ValueError("External native workspace ownership is missing; run bootstrap to prepare isolated lane roots")
    if any(path.name not in {*LANES, "native_ownership.json"} for path in directory.iterdir()):
        raise ValueError("Unexpected files exist beside the external native lanes")
    return expected


def _validate_workspace_layout(workspace: Path, lane: str) -> None:
    workspace = resolve_allowed_path(workspace, label="native lane workspace")
    allowed = {"AGENTS.md", "GEMINI.md", ".native-lane.json", ".agents", "workflows", "inbox", "outbox"}
    for child in workspace.iterdir():
        resolve_allowed_path(child, label="native lane entry")
        if child.name not in allowed:
            raise ValueError(f"Unexpected files or symlinks in filtered native workspace: {lane}")
    expected = _static_files(lane)
    directories = {parent.as_posix() for value in expected for parent in Path(value).parents if str(parent) != "."}
    for name in (".agents", "workflows"):
        base = _safe_child(workspace, name)
        pending = [base] if base.exists() else []
        while pending:
            for raw in pending.pop().iterdir():
                path = resolve_allowed_path(raw, label="native workspace customization")
                relative = path.relative_to(workspace).as_posix()
                if path.is_dir():
                    if relative not in directories:
                        raise ValueError(f"Unexpected customization or source in native workspace: {lane}")
                    pending.append(path)
                elif relative not in expected:
                    raise ValueError(f"Unexpected customization or source in native workspace: {lane}")


def prepare_workspaces(root: Path) -> dict:
    assert_allowed_path(root, label="native repository")
    _require_host_policy(host_policy())
    root = resolve_allowed_path(root, label="native repository")
    _assert_idle(root)
    _workspace_ownership(root, create=True)
    prepared = {}
    for lane in LANES:
        workspace = lane_dir(root, lane)
        if workspace.is_symlink():
            raise ValueError("A native lane cannot be a symlink")
        workspace.mkdir(parents=True, exist_ok=True)
        _validate_workspace_layout(workspace, lane)
        model, effort = expected_lane(root, lane)
        instructions = (
            "# Native görev çalışma alanı\n\n"
            f"Lane: `{lane}`. Normal varsayılan ajan; model hedefi `{model}`, efor `{effort}`.\n\n"
            "Yalnız bu lane'in sabit task paketini ve ilgili yerel skill'i kullan. Parent veya peer geçmişini okuma, trajectory çağırma. "
            "Custom agent, başka model/sağlayıcı, CLI wrapper veya dış model API'si kullanma. "
            "Worker dosya yazmaz; kaynak metni dahil yalnız task şemasına uygun native finish çıktısı verir. "
            "Parent yalnız kayıtlı workflows/native_task.py script'ini değiştirmeden native olarak çalıştırır. "
            "Canonical clone, A sistemi, ham tarihsel test ve başka lane dosyaları görev kapsamı dışındadır. "
            "Bu yönergeleri erişim kontrolü sayma; gerçek izin kabulü ayrıca gerekir.\n\n"
            "Politika retrospective_archive / practical_historical_v1: sabit Hyblock arşivi, her hedef stratejide gerçek Hyblock girdisi, "
            "train/validation/testte ayrı net pozitiflik, en fazla %25 düşüş ve 1x brüt maruziyet. "
            "Sızıntı, yanlış hesap/zamanlama/maliyet ve spec ihlali engeldir. İstatistik, düşük örneklem, Sharpe ve stres uyarıları tek başına veto değildir. "
            "Analist kod, betik, ham veri analizi veya backtest yapmaz. Ücretli veri alma veya yeni ileri Hyblock verisi bekleme. "
            "Tek başarısız aday kampanyayı kapatmaz. Gerçek para işlemi açma.\n\n"
            "Görev yönergeleri paketin prompt alanındadır. Diğer repository dosyalarını bulmak için bu workspace'in dışına çıkma. "
            "Result, receipt, lock ve canonical kayıtları worker olarak üretme veya değiştirme.\n"
        )
        if controller_enabled(root):
            instructions = (
                "# Native görev deposu\n\n"
                f"Mantıksal rol: `{lane}`. Bu klasör ayrı bir App projesi veya model konuşması değildir.\n\n"
                "Tek canonical B kontrol konuşması native_task.py script'ini kendi çalışma dizininde lane argümanıyla çalıştırır. "
                "Script yalnız bu rolün inbox/outbox dosyalarını işler; çalışan yalnız paket ve native finish ile sonuç verir. "
                "Araç sınırı canonical B'deki hash'li hyblock-research-worker veya hyblock-data-worker profilidir. "
                "Bağımsız analiz ve denetim ilk teslimleri birbirinden habersizdir. "
                "Yalnız yeni görev bağlamı kullan; ham test verisi, başka sonuçlar, parent geçmişi veya trajectory ekleme.\n"
            )
        atomic_write_text(workspace / "AGENTS.md", instructions)
        atomic_write_text(workspace / "GEMINI.md", "# Native lane\n\nBu çalışma alanının AGENTS.md dosyasını uygula.\n")
        for name in LANE_SKILLS[lane]:
            relative = f".agents/skills/ag-native-{name}/SKILL.md"
            source = _safe_child(root, relative)
            if not source.is_file():
                raise FileNotFoundError(f"Required native skill is missing: {relative}")
            atomic_write_text(_safe_child(workspace, relative), source.read_text(encoding="utf-8"))
        for filename in ("native_task.py", "native_smoke.py"):
            source = _safe_child(root, "workflows/" + filename)
            if not source.is_file():
                raise FileNotFoundError(f"Required native workflow is missing: {filename}")
            atomic_write_text(_safe_child(workspace, "workflows/" + filename), source.read_text(encoding="utf-8"))
        for directory in ("inbox", "outbox"):
            _safe_child(workspace, directory).mkdir(exist_ok=True)
        marker = {"version": 1, "lane": lane, "model": model, "effort": effort,
                  "workflow_sha256": file_hash(root / "workflows/native_task.py"),
                  "skills": ["ag-native-" + name for name in LANE_SKILLS[lane]],
                  "files": {relative: file_hash(workspace / relative) for relative in sorted(_static_files(lane))}}
        atomic_write_json(workspace / ".native-lane.json", marker)
        prepared[lane] = {"workspace": str(workspace), **marker}
    return prepared


def refresh_workspaces(root: Path) -> dict:
    assert_allowed_path(root, label="native repository")
    policy = host_policy()
    if not policy["ready"]:
        return _blocked_host_policy(policy)
    root = resolve_allowed_path(root, label="native repository")
    assert_branch(root)
    _independent_clone(root)
    if settings(root).get("runtime", {}).get("enabled", True) is not True:
        raise ValueError("Native runtime is disabled for this checkout")
    installation_file = _safe_child(root, "state/native_installation.json")
    installation = read_json(installation_file)
    if (not isinstance(installation, dict) or installation.get("version") != 1
            or installation.get("root") != str(root) or installation.get("copy_complete") is not True):
        raise ValueError("Workspace refresh requires this checkout's completed native installation")
    archives = {}
    for key in ("source_data_dir", "source_locked_dir", "data_dir", "locked_dir"):
        value = installation.get(key)
        if not isinstance(value, str):
            raise ValueError("Installed native archive paths must be nonempty strings")
        assert_allowed_path(value, label="installed native " + key)
        path = Path(value)
        if not path.is_absolute() or ".." in path.parts or ".." in PureWindowsPath(value).parts:
            raise ValueError("Installed native archive paths must be absolute without traversal")
        archives[key] = path
    _independent_paths(root, archives["source_data_dir"], archives["source_locked_dir"],
                       archives["data_dir"], archives["locked_dir"])
    directory = runtime_dir(root)
    plan = read_json(_safe_child(directory, "bootstrap/inputs.json"))
    if not isinstance(plan, dict) or digest(plan) != installation.get("copy_plan_hash"):
        raise ValueError("Frozen bootstrap copy plan changed; workspace refresh cannot replace it")
    checkpoint = _safe_child(directory, "bootstrap/copied.jsonl")
    if not checkpoint.is_file():
        raise ValueError("Frozen bootstrap copy checkpoint is missing")
    copied = {(item["zone"], item["relative"]): item for item in read_jsonl(checkpoint)}
    if any(copied.get((item["zone"], item["relative"]), {}).get("sha256") != item["destination_sha256"]
           for item in plan["items"]):
        raise ValueError("Frozen bootstrap copy checkpoint is incomplete or changed")
    if installation["split_id"] != split_id(root) or installation["policy_id"] != load_evaluation_policy(root).policy_id:
        raise ValueError("The frozen native split or evaluation policy changed")
    _workspace_ownership(root)
    broker_file = _safe_child(directory, "broker.lock")

    def assert_quiescent(*, check_broker: bool = True) -> None:
        if check_broker and broker_file.exists():
            if FileLock(broker_file, stale_seconds=10**10, timeout=0).holder_alive() is not False:
                raise ValueError("Stop the native broker before refreshing workspaces")
        _assert_idle(root)
        operations = _safe_child(directory, "operations")
        if not operations.exists():
            return
        for raw in operations.iterdir():
            operation_dir = resolve_allowed_path(raw, label="native numerical operation")
            if not operation_dir.is_dir():
                raise ValueError("Unexpected entry in native numerical operations")
            for name in ("operation.json", "worker_started.json", "worker.lock"):
                path = _safe_child(operation_dir, name)
                if not path.is_file():
                    continue
                record = read_json(path)
                if not isinstance(record, dict):
                    raise ValueError("Native numerical operation evidence must be a JSON object")
                if record.get("state") in {"launching", "running", "terminating"}:
                    raise ValueError("Finish or reconcile active native numerical operations before workspace refresh")
                if name == "worker.lock" and FileLock(path, stale_seconds=10**10, timeout=0).holder_alive() is not False:
                    raise ValueError("Stop the native numerical worker before refreshing workspaces")
                pid, recorded = record.get("pid"), record.get("started")
                if isinstance(pid, int) and not isinstance(pid, bool) and pid > 0:
                    started = process_started(pid)
                    if started is not None and not (isinstance(recorded, int) and recorded > 0
                                                    and started > 0 and started != recorded):
                        raise ValueError("Stop the native numerical worker before refreshing workspaces")

    assert_quiescent()
    identity = source_identity(root)
    workspaces = installation.get("workspaces", {})
    if not isinstance(workspaces, dict):
        raise ValueError("Installed native workspaces must be a JSON object")
    current = identity == installation.get("current_source_identity") and set(workspaces) == set(LANES)
    for lane in LANES:
        workspace = lane_dir(root, lane)
        _validate_workspace_layout(workspace, lane)
        marker_file = _safe_child(workspace, ".native-lane.json")
        marker = read_json(marker_file) if marker_file.is_file() else {}
        if marker and (not isinstance(marker, dict) or marker.get("lane") != lane):
            raise ValueError("Native workspace marker does not belong to the expected lane")
        registered = workspaces.get(lane, {})
        if not isinstance(registered, dict) or not isinstance(registered.get("files", {}), dict):
            raise ValueError("Installed native workspace files must be a JSON object")
        expected = registered.get("files", {})
        current = current and marker == {key: value for key, value in registered.items() if key != "workspace"}
        current = current and set(expected) == _static_files(lane)
        for relative in _static_files(lane):
            path = _safe_child(workspace, relative)
            current = current and path.is_file() and file_hash(path) == expected.get(relative)
            if relative not in {"AGENTS.md", "GEMINI.md"}:
                canonical = _safe_child(root, relative)
                if not canonical.is_file():
                    raise FileNotFoundError("Required native workspace source is missing: " + relative)
                current = current and file_hash(path) == file_hash(canonical)
    if current:
        return {"state": "workspaces_current", "changed": False, "installation": str(installation_file),
                "workspaces": workspaces, "current_source_identity": identity, "archive_reimported": False,
                "native_runtime_verified": False}
    with FileLock(_safe_child(root, "state/.native-bootstrap.lock"), stale_seconds=10**10, timeout=0):
        assert_quiescent()
        with FileLock(broker_file, stale_seconds=10**10, timeout=0):
            assert_quiescent(check_broker=False)
            if read_json(installation_file) != installation or source_identity(root) != identity:
                raise ValueError("Native installation or source changed before workspace refresh; inspect and retry")
            prepared = prepare_workspaces(root)
            if source_identity(root) != identity:
                raise ValueError("Native source changed during workspace refresh; inspect and retry")
            updated = {**installation, "workspaces": prepared, "current_source_identity": identity}
            atomic_write_json(installation_file, updated)
    return {"state": "workspaces_refreshed", "changed": True, "installation": str(installation_file),
            "workspaces": prepared, "current_source_identity": identity, "archive_reimported": False,
            "native_runtime_verified": False}


def bootstrap(root: Path, source_data=None, source_locked=None, data_dir=None, locked_dir=None, copy_data=True) -> dict:
    assert_allowed_path(root, label="native repository")
    for label, value in (("source data", source_data), ("source locked", source_locked),
                         ("native data", data_dir), ("native locked", locked_dir)):
        if value is not None:
            assert_allowed_path(value, label=label)
    policy = host_policy()
    if not policy["ready"]:
        return _blocked_host_policy(policy)
    root = resolve_allowed_path(root, label="native repository")
    assert_branch(root)
    _independent_clone(root)
    configuration = settings(root)
    if configuration.get("runtime", {}).get("enabled", True) is not True:
        raise ValueError("Native runtime is disabled for this checkout")
    installation_file = _safe_child(root, "state/native_installation.json")
    prior = read_json(installation_file) if installation_file.is_file() else None
    if prior is not None and not isinstance(prior, dict):
        raise ValueError("Native installation must be a JSON object")
    defaults = configuration.get("bootstrap", {})
    resolved = paths_for(root)
    chosen = {
        "source_data_dir": source_data or (prior or {}).get("source_data_dir") or defaults.get("source_data_dir", "H:/algoritmic_hyblock_data"),
        "source_locked_dir": source_locked or (prior or {}).get("source_locked_dir") or defaults.get("source_locked_dir", "H:/algoritmic_hyblock_locked"),
        "data_dir": data_dir or (prior or {}).get("data_dir") or resolved.config.data_dir,
        "locked_dir": locked_dir or (prior or {}).get("locked_dir") or resolved.config.locked_dir,
    }
    for key, value in tuple(chosen.items()):
        chosen[key] = str(_resolve(root, value, destination=key in {"data_dir", "locked_dir"}))
    sources = {"data": Path(chosen["source_data_dir"]), "locked": Path(chosen["source_locked_dir"])}
    destinations = {"data": Path(chosen["data_dir"]), "locked": Path(chosen["locked_dir"])}
    _independent_paths(root, sources["data"], sources["locked"], destinations["data"], destinations["locked"])
    if prior and (prior.get("root") != str(root) or any(prior.get(key) != value for key, value in chosen.items())):
        raise ValueError("Existing native installation paths are immutable; do not redirect a running scientific history")
    with FileLock(_safe_child(root, "state/.native-bootstrap.lock"), stale_seconds=10**10, timeout=1):
        _assert_idle(root)
        current = read_json(installation_file) if installation_file.is_file() else None
        if current != prior:
            raise ValueError("Native installation changed before bootstrap lock acquisition; inspect and retry")
        identity = source_identity(root)
        installation = prior or {
            "version": 1, "root": str(root), "system_id": configuration.get("runtime", {}).get("system_id", "antigravity-native"),
            **chosen, "created_at": _now(), "copy_complete": False,
            "initial_source_identity": identity,
            "initial_history_hash": digest({p.relative_to(root).as_posix(): file_hash(p)
                for base in (_safe_child(root, "research"), _safe_child(root, "state")) if base.exists()
                for p in sorted(walk_allowed_files(base, label="native history")) if p.suffix in {".json", ".jsonl", ".md", ".py"}}),
            "split_id": split_id(root), "policy_id": load_evaluation_policy(root).policy_id,
        }
        if installation["split_id"] != split_id(root) or installation["policy_id"] != load_evaluation_policy(root).policy_id:
            raise ValueError("The frozen native split or evaluation policy changed")
        installation["current_source_identity"] = identity
        atomic_write_json(installation_file, installation)
        if copy_data:
            plan_file = _safe_child(runtime_dir(root), "bootstrap/inputs.json")
            if plan_file.is_file():
                plan = read_json(plan_file)
                if installation.get("copy_plan_hash") not in (None, digest(plan)):
                    raise ValueError("Frozen bootstrap copy plan changed")
            else:
                if installation.get("copy_plan_hash"):
                    raise ValueError("Frozen bootstrap copy plan is missing; restore its checkpoint instead of importing a new source snapshot")
                plan = _plan_inputs(root, sources, destinations)
                atomic_write_json(plan_file, plan)
            installation["copy_plan_hash"] = digest(plan)
            atomic_write_json(installation_file, installation)
            progress = _safe_child(runtime_dir(root), "bootstrap/copied.jsonl")
            recorded = {(item["zone"], item["relative"]): item for item in read_jsonl(progress)}
            for item in plan["items"]:
                copied = _copy_input(item, sources, destinations)
                key = (copied["zone"], copied["relative"])
                if recorded.get(key) != copied:
                    append_jsonl(progress, copied)
                    recorded[key] = copied
            installation["copy_complete"] = True
            installation["copied_files"] = len(plan["items"])
            installation["copy_completed_at"] = installation.get("copy_completed_at", _now())
        installation["workspaces"] = prepare_workspaces(root)
        installation["updated_at"] = _now()
        atomic_write_json(installation_file, installation)
    offline = preflight(root)
    return {"installation": str(installation_file), **installation, "preflight": offline, "host_policy": policy,
            "state": "local_setup_complete" if offline["ready"] else "blocked_local_setup",
            "local_ready": offline["ready"], "native_runtime_verified": False,
            "next_action": {"kind": "inspect_native_setup", "cwd": str(root),
                            "argv": [sys.executable, "-E", "-s", "-B", "-m", "lab", "native", "--root", str(root), "doctor"]}}


def _coverage(root: Path, data: Path, locked: Path) -> dict:
    rows = _rows(data / "manifest.jsonl")
    latest = {(row["dataset"], row["symbol"], row["month"]): row for row in rows}
    config = load_data_config(root)
    utc_ms = lambda value: int(datetime.combine(value, time.min, UTC).timestamp() * 1000)
    periods = {
        "train": (utc_ms(config.window_start), utc_ms(config.research_end) + 86_400_000),
        "validation": (utc_ms(config.research_end) + 86_400_000, utc_ms(config.validation_end) + 86_400_000),
        "test": (utc_ms(config.holdout_start), utc_ms(config.window_end) + 86_400_000),
    }
    summary = {"partitions": len(latest), "datasets": {}, "periods": {name: {"price": False, "hyblock": False} for name in periods}}
    for row in latest.values():
        base = locked if row["zone_dir"] == "locked" else data
        expected = _safe_child(base, f"parquet/{row['dataset']}/{row['symbol']}/{row['month']}.parquet")
        if resolve_allowed_path(row["path"], label="manifest partition path") != expected or not expected.is_file():
            raise ValueError("Manifest partition path is missing or was not rebased to native storage")
        if not row.get("parquet_sha256"):
            raise ValueError("Native manifest contains an unsealed partition")
        item = summary["datasets"].setdefault(row["dataset"], {"symbols": [], "months": [], "rows": 0, "first_ts": None, "last_ts": None})
        item["symbols"] = sorted(set(item["symbols"]) | {row["symbol"]})
        item["months"] = sorted(set(item["months"]) | {row["month"]})
        item["rows"] += row["rows"]
        if row["rows"] and row["first_ts"] is not None and row["last_ts"] is not None:
            item["first_ts"] = min(item["first_ts"], row["first_ts"]) if item["first_ts"] is not None else row["first_ts"]
            item["last_ts"] = max(item["last_ts"], row["last_ts"]) if item["last_ts"] is not None else row["last_ts"]
            for name, (start, end) in periods.items():
                if row["first_ts"] < end and row["last_ts"] >= start:
                    summary["periods"][name]["price"] |= row["dataset"] == "klines_1m"
                    summary["periods"][name]["hyblock"] |= row["dataset"].startswith("hb_")
    return summary


def validate_readiness(root: Path, lane: str, value: dict, registration: LaneReceipt | None = None) -> dict:
    if lane not in LANES or not isinstance(value, dict):
        raise ValueError("Invalid native readiness record")
    required = {"source", "conversation_id", "workspace", "workflow_sha256", "checks", "metadata"}
    if set(value) != required or not isinstance(value["source"], str) or value["source"] not in {"native_metadata", "operator_verified"}:
        raise ValueError("Readiness requires native metadata or real operator verification")
    if registration is None:
        raise ValueError("Register a real native conversation before verifying its isolation")
    if not isinstance(value["workspace"], str) or not value["workspace"]:
        raise ValueError("Readiness workspace must be an absolute path")
    assert_allowed_path(value["workspace"], label="readiness workspace")
    if not Path(value["workspace"]).is_absolute():
        raise ValueError("Readiness workspace must be an absolute path")
    if not isinstance(value["metadata"], dict) or not value["metadata"]:
        raise ValueError("Readiness metadata must contain the observed evidence")
    if resolve_allowed_path(value["workspace"], label="readiness workspace") != lane_dir(root, lane):
        raise ValueError("Readiness workspace does not match the lane")
    if value["workflow_sha256"] != file_hash(root / "workflows/native_task.py"):
        raise ValueError("Readiness workflow hash is stale")
    if not isinstance(value["checks"], dict) or set(value["checks"]) != set(READINESS_CHECKS) or any(value["checks"][key] is not True for key in READINESS_CHECKS):
        raise ValueError("Readiness requires every actual native isolation and approval check")
    if registration is not None and value["conversation_id"] != registration.conversation_id:
        raise ValueError("Readiness conversation does not match the registered lane")
    return value


def preflight(root: Path, strict: bool = False) -> dict:
    assert_allowed_path(root, label="native repository")
    policy = host_policy()
    report = {"ready": False, "errors": _policy_messages(policy["blocking_reasons"]),
              "warnings": _policy_messages(policy["warnings"]), "host_policy": policy,
              "checks": {"host_policy": policy, "lanes": {}, "strict": strict}}
    errors, warnings, checks = report["errors"], report["warnings"], report["checks"]
    if not policy["ready"]:
        report["phase"] = "host_policy_required"
        return report
    root = resolve_allowed_path(root, label="native repository")
    installation = {}
    try:
        checks["branch"] = assert_branch(root)
        checks["independent_clone"] = _independent_clone(root)
        if settings(root).get("runtime", {}).get("enabled", True) is not True:
            raise ValueError("Native runtime is disabled for this checkout")
        installation = read_json(_safe_child(root, "state/native_installation.json"))
        if installation.get("root") != str(root) or installation.get("version") != 1:
            raise ValueError("Installation receipt belongs to another checkout or format")
        resolved = paths_for(root)
        data = _resolve(root, resolved.config.data_dir, destination=True)
        locked = _resolve(root, resolved.config.locked_dir, destination=True)
        sources = [_resolve(root, installation[key]) for key in ("source_data_dir", "source_locked_dir")]
        _independent_paths(root, *sources, data, locked)
        checks["independent_paths"] = {"data_dir": str(data), "locked_dir": str(locked)}
        if not installation.get("copy_complete"):
            raise ValueError("Independent archive copy has not completed")
        checks["workspace_ownership"] = _workspace_ownership(root)
        plan = read_json(_safe_child(runtime_dir(root), "bootstrap/inputs.json"))
        if digest(plan) != installation.get("copy_plan_hash"):
            raise ValueError("Bootstrap copy plan identity changed")
        copied = {(item["zone"], item["relative"]): item for item in read_jsonl(_safe_child(runtime_dir(root), "bootstrap/copied.jsonl"))}
        for item in plan["items"]:
            target = _safe_child(locked if item["zone"] == "locked" else data, item["relative"])
            previous = copied.get((item["zone"], item["relative"]))
            if not target.is_file() or not previous or previous["sha256"] != item["destination_sha256"]:
                raise ValueError("A frozen native input or copy checkpoint is missing")
            stamp = _stamp(target)
            if item.get("append_only"):
                if not _matches(target, item):
                    raise ValueError("The imported manifest prefix changed")
            elif stamp != previous["stamp"] and not _matches(target, item):
                raise ValueError("A frozen native input changed after bootstrap")
        checks["copied_inputs"] = len(plan["items"])
        checks["coverage"] = _coverage(root, data, locked)
        for period, present in checks["coverage"]["periods"].items():
            if not all(present.values()):
                errors.append(f"Historical {period} has no recorded price or Hyblock coverage")
        if installation["split_id"] != split_id(root) or installation["policy_id"] != load_evaluation_policy(root).policy_id:
            errors.append("The frozen split or evaluation policy changed")
        current = source_identity(root)
        if current["source_hash"] != installation.get("current_source_identity", {}).get("source_hash"):
            warnings.append("Source files changed since bootstrap; refresh filtered workspaces before native execution")
    except (OSError, ValueError, TypeError, KeyError) as error:
        errors.append(str(error))
    checks["lanes"] = {}
    shared_controller = controller_enabled(root)
    if shared_controller:
        from lab.native.controller import readiness as controller_readiness
        checks["controller"] = controller_readiness(root, strict=strict)
        errors.extend("controller: " + issue for issue in checks["controller"]["errors"])
    registrations = {}
    database = None
    try:
        database = _safe_child(runtime_dir(root), "queue.sqlite3")
        if database.is_file():
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as connection:
                for name, receipt in connection.execute("SELECT name, receipt FROM lanes"):
                    registrations[name] = LaneReceipt.model_validate_json(receipt)
    except (OSError, ValueError, sqlite3.Error) as error:
        errors.append("Native lane registry cannot be read: " + str(error))
    for lane in LANES:
        issues = []
        try:
            workspace = lane_dir(root, lane)
            _validate_workspace_layout(workspace, lane)
            marker = read_json(_safe_child(workspace, ".native-lane.json"))
            if marker.get("lane") != lane:
                raise ValueError("Lane workspace marker mismatch")
            expected_files = installation.get("workspaces", {}).get(lane, {}).get("files", {})
            if set(expected_files) != _static_files(lane) or any(
                file_hash(workspace / relative) != expected for relative, expected in expected_files.items()
            ):
                raise ValueError("Filtered workspace instructions differ from the canonical installation receipt")
            for name in ("native_task.py", "native_smoke.py"):
                if file_hash(_safe_child(workspace, "workflows/" + name)) != file_hash(root / "workflows" / name):
                    raise ValueError("Filtered workflow copy is stale")
            for suffix in LANE_SKILLS[lane]:
                relative = f".agents/skills/ag-native-{suffix}/SKILL.md"
                if file_hash(_safe_child(workspace, relative)) != file_hash(root / relative):
                    raise ValueError("Filtered role skill is stale")
            if (workspace / ".git").exists() or (workspace / ".agents/agents").exists():
                raise ValueError("A worker workspace contains repository storage or custom agents")
            if strict and not shared_controller:
                registration = registrations.get(lane)
                model, effort = expected_lane(root, lane)
                if registration is None or registration.source not in {"native_metadata", "operator_verified"}:
                    raise ValueError("Real native lane registration is missing")
                if (registration.expected_model, registration.expected_effort) != (model, effort):
                    raise ValueError("Registered model or effort differs from lane configuration")
                readiness = read_json(_safe_child(runtime_dir(root), "readiness/" + lane + ".json"))
                validate_readiness(root, lane, readiness, registration)
                smoke = read_json(_safe_child(workspace, "outbox/native_smoke.json"))
                if (smoke.get("source") != "workflow_return" or smoke.get("terminal_state") != "completed"
                        or smoke.get("conversation_id") != registration.conversation_id
                        or smoke.get("workflow_sha256") != file_hash(root / "workflows/native_smoke.py")):
                    raise ValueError("Native smoke return is missing or belongs to another conversation/script")
        except (OSError, ValueError, TypeError, KeyError) as error:
            issues.append(str(error))
        checks["lanes"][lane] = {"ready": not issues, "errors": issues}
        errors.extend(f"{lane}: {issue}" for issue in issues)
    if not strict:
        warnings.append("Offline preflight does not verify native conversations, model inheritance, permissions or live App execution")
    if shared_controller:
        warnings.append("Controller mode inherits the native conversation model; exact effort and OS sandbox isolation are not claimed")
    checks["strict"] = strict
    report["ready"] = not errors
    return report



SIDECAR_PATH_VARIABLES = ("TEMP", "TMP", "TMPDIR", "PYTHONPYCACHEPREFIX", "PIP_CACHE_DIR", "PYTHONUSERBASE", "XDG_CACHE_HOME")


def _sidecar_environment(root: Path) -> dict[str, str]:
    values = child_environment(root)
    return {key: values[key] for key in (*SIDECAR_PATH_VARIABLES, "PYTHONDONTWRITEBYTECODE", "PYTHONUNBUFFERED", "PYTHONNOUSERSITE")}


def _sidecar_locations(root: Path, config_home: Path | None = None) -> tuple[str, Path, Path]:
    root = resolve_allowed_path(root, label="native repository")
    directory = resolve_allowed_path(config_home if config_home is not None else Path.home() / ".gemini/config",
                                     label="Antigravity configuration directory")
    identifier = "hyblock-native-" + hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:12]
    return identifier, _safe_child(directory, f"sidecars/{identifier}/sidecar.json"), _safe_child(directory, "config.json")


def doctor(root: Path, config_home: Path | None = None) -> dict:
    assert_allowed_path(root, label="native repository")
    if config_home is not None:
        assert_allowed_path(config_home, label="Antigravity configuration directory")
    policy = host_policy()
    if not policy["ready"]:
        return _blocked_host_policy(policy)
    root = resolve_allowed_path(root, label="native repository")
    status = runtime_status(root)
    offline, strict = preflight(root), preflight(root, strict=True)
    identifier, sidecar_file, config_file = _sidecar_locations(root, config_home)
    configured = False
    sidecar_mode = None
    sidecar_errors = []
    native_python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    try:
        resolve_allowed_executable(native_python, label="native Python")
        native_python_exists = True
    except FileNotFoundError:
        native_python_exists = False
    assert_allowed_path(sys.prefix, label="Python prefix")
    assert_allowed_path(sys.base_prefix, label="Python base prefix")
    environment_ready = (native_python_exists and sys.version_info >= (3, 13)
                         and resolve_allowed_path(sys.prefix, label="Python prefix") == _safe_child(root, ".venv")
                         and sys.prefix != sys.base_prefix)
    try:
        if sidecar_file.is_file() and config_file.is_file():
            sidecar, config = read_json(sidecar_file), read_json(config_file)
            command = sidecar.get("command")
            if isinstance(command, str):
                resolve_allowed_executable(command, label="registered sidecar Python")
            existing_env = sidecar.get("env", {})
            if not isinstance(existing_env, dict):
                raise ValueError("Registered sidecar env must be an object")
            assert_allowed_environment(existing_env, label="registered sidecar environment")
            expected_env = _sidecar_environment(root)
            arguments = sidecar.get("args")
            if isinstance(arguments, list) and arguments and arguments[-1] in {"run", "supervise"}:
                sidecar_mode = arguments[-1]
            configured = (isinstance(command, str) and Path(command).absolute() == native_python.absolute()
                          and sidecar_mode is not None
                          and arguments == ["-E", "-s", "-B", str(root / "scripts/native_broker.py"), "--root", str(root), sidecar_mode]
                          and all(existing_env.get(key) == value for key, value in expected_env.items())
                          and all(resolve_allowed_path(expected_env[key], label="sidecar runtime directory").is_dir()
                                  for key in SIDECAR_PATH_VARIABLES)
                          and not any(key.upper().startswith("LAB_") or key.upper() == "PATH" for key in existing_env)
                          and sidecar.get("restart_policy") == "always"
                          and config.get("sidecars", {}).get(identifier, {}).get("enabled") is True)
            if not configured:
                sidecar_errors.append("The sidecar registration does not match this checkout and its native environment")
    except (OSError, ValueError, TypeError, AttributeError) as error:
        sidecar_errors.append("Sidecar configuration could not be inspected: " + str(error))
    local_ready = environment_ready and offline["ready"]
    native_ready = local_ready and strict["ready"]
    ready = native_ready and configured and status["service_verified_running"] and not status["errors"]
    cli = [str(native_python), "-E", "-s", "-B", "-m", "lab", "native", "--root", str(root)]
    actions = []
    if not environment_ready:
        phase = "python_environment_required"
        actions.append({"kind": "run_local_setup", "cwd": str(root),
                        "script": str(root / "scripts" / ("native_bootstrap.ps1" if os.name == "nt" else "native_bootstrap.sh"))})
    elif not status["installed"]:
        phase = "local_setup_required"
        actions.append({"kind": "bootstrap", "cwd": str(root), "argv": [*cli, "bootstrap"]})
    elif not offline["ready"]:
        phase = "local_setup_incomplete"
        actions.append({"kind": "repair_local_preflight", "cwd": str(root), "argv": [*cli, "preflight"],
                        "errors": offline["errors"]})
    elif not strict["ready"]:
        phase = "native_setup_required"
        if not configured or sidecar_mode != "supervise":
            actions.append({"kind": "prepare_native_finalization", "cwd": str(root), "argv": [*cli, "finalize", *(
                ["--config-home", str(config_home)] if config_home is not None else [])],
                "reason": "Keep the completed local setup; prepare the guarded App supervisor without re-copying data"})
        elif not status["startup"]["observed"]:
            actions.append({"kind": "start_registered_app_sidecar", "sidecar_id": identifier,
                            "reason": "Observe the App setup supervisor; it makes no model calls before real acceptance"})
        if controller_enabled(root):
            actions.append({"kind": "run_native_controller_start", "skill": "ag-native-bootstrap",
                            "guide": str(root / "docs/14-antigravity-otonom-isletim.md"),
                            "script": str(root / "workflows/native_start.py"), "cwd": str(root),
                            "args": {"root": str(root)}, "requires_six_app_projects": False,
                            "requires_conversation_api_environment": False, "errors": strict["errors"]})
        else:
            actions.append({"kind": "complete_native_acceptance", "skill": "ag-native-bootstrap",
                        "guide": str(root / "docs/13-antigravity-son-adimlar.md"),
                        "first_acceptance_lane": "analysis-carbon",
                        "lanes": {lane: {**value, "workspace": str(lane_dir(root, lane)),
                            "model": expected_lane(root, lane)[0], "effort": expected_lane(root, lane)[1]}
                            for lane, value in strict["checks"]["lanes"].items() if not value["ready"]},
                            "errors": strict["errors"]})
    elif not configured:
        phase = "sidecar_setup_required"
        actions.append({"kind": "install_sidecar", "cwd": str(root), "argv": [*cli, "install-sidecar", *(
            ["--config-home", str(config_home)] if config_home is not None else [])]})
    elif status["stopped"]:
        phase = "paused"
        actions.append({"kind": "await_user_resume", "cwd": str(root), "argv": [*cli, "resume"]})
    elif ready:
        phase = "running"
    elif status["service_observation"]["broker_process_verified"]:
        phase = "service_observation_required"
        actions.append({"kind": "inspect_live_sidecar", "sidecar_id": identifier,
                        "reason": "A broker process exists, but a healthy fresh service heartbeat was not verified; do not start a duplicate"})
    elif sidecar_mode == "supervise" and status["startup"]["observed"]:
        phase = "native_handoff_pending"
        actions.append({"kind": "observe_native_supervisor", "sidecar_id": identifier,
                        "startup": status["startup"]["record"],
                        "reason": "The supervisor is live; inspect its actual transport/acceptance state without starting a second broker"})
    else:
        phase = "app_start_required"
        actions.append({"kind": "start_registered_app_sidecar", "sidecar_id": identifier,
                        "reason": "Start or refresh the registered native App sidecar and observe a new broker heartbeat"})
    return {"phase": phase, "ready": ready, "local_ready": local_ready, "native_ready": native_ready, "host_policy": policy,
            "sidecar_configured": configured, "running_observed": status["service_verified_running"],
            "supervisor_running_observed": status["startup"]["observed"],
            "python_environment": {"path": str(native_python), "exists": native_python_exists,
                                   "version": list(sys.version_info[:3]), "prefix": sys.prefix,
                                   "base_prefix": sys.base_prefix, "verified": environment_ready},
            "status": status, "preflight": offline, "strict_preflight": strict,
            "sidecar": {"id": identifier, "sidecar_file": str(sidecar_file), "config_file": str(config_file),
                        "mode": sidecar_mode, "errors": sidecar_errors}, "next_actions": actions}


def install_sidecar(root: Path, config_home: Path | None = None, *, supervised: bool = False) -> dict:
    assert_allowed_path(root, label="native repository")
    if config_home is not None:
        assert_allowed_path(config_home, label="Antigravity configuration directory")
    _require_host_policy(host_policy())
    resolve_allowed_executable(sys.executable, label="native sidecar Python")
    root = resolve_allowed_path(root, label="native repository")
    readiness = preflight(root, strict=not supervised)
    if not readiness["ready"]:
        required = "offline preflight" if supervised else "strict preflight"
        raise ValueError("Native sidecar requires " + required + ": " + "; ".join(readiness["errors"]))
    if not _safe_child(root, "scripts/native_broker.py").is_file():
        raise FileNotFoundError("Native sidecar broker launcher is missing")
    identifier, target, config_file = _sidecar_locations(root, config_home)
    existing = read_json(target) if target.is_file() else {}
    env = existing.get("env", {})
    if not isinstance(env, dict):
        raise ValueError("Existing sidecar env must be a JSON object")
    env = {key: value for key, value in env.items() if not key.upper().startswith("LAB_") and key.upper() != "PATH"}
    env.update(_sidecar_environment(root))
    assert_allowed_environment(env, label="native sidecar environment")
    for value in sorted({env[key] for key in SIDECAR_PATH_VARIABLES}):
        directory = resolve_allowed_path(value, label="sidecar runtime directory")
        directory.relative_to(runtime_dir(root))
        directory.mkdir(parents=True, exist_ok=True)
    mode = "supervise" if supervised else "run"
    sidecar = {**existing, "command": str(Path(sys.executable).absolute()),
               "args": ["-E", "-s", "-B", str(root / "scripts/native_broker.py"), "--root", str(root), mode],
               "restart_policy": "always", "display_name": "Hyblock native research",
               "description": ("Wait for real native acceptance, then run the deterministic research broker" if supervised
                               else "Deterministic broker for registered default Antigravity conversations"),
               "env": env}
    sidecar.pop("builtin", None)
    global_config = read_json(config_file) if config_file.is_file() else {}
    if not isinstance(global_config.get("sidecars", {}), dict):
        raise ValueError("Existing global sidecars configuration must be a JSON object")
    entries = dict(global_config.get("sidecars", {}))
    registration = entries.get(identifier, {})
    if not isinstance(registration, dict):
        raise ValueError("Existing sidecar registration must be a JSON object")
    entries[identifier] = {**registration, "enabled": True}
    global_config["sidecars"] = entries
    atomic_write_json(target, sidecar)
    atomic_write_json(config_file, global_config)
    return {"id": identifier, "sidecar_file": str(target), "config_file": str(config_file),
            "enabled": True, "mode": mode, "app_runtime_verified": False}
