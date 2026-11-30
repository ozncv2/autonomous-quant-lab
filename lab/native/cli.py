import argparse
import json
from pathlib import Path
import sys

from lab.native.contracts import LANES, LaneReceipt, TerminalEvidence
from lab.native.settings import assert_branch, expected_lane, runtime_dir
from lab.native.tasks import queue_for
from lab.native_disk import resolve_allowed_path
from lab.paths import paths_for, repo_root
from lab.store import atomic_write_json, atomic_write_text, read_json


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="python -m lab native")
    result.add_argument("--root", type=Path)
    commands = result.add_subparsers(dest="command", required=True)
    bootstrap = commands.add_parser("bootstrap")
    for key in ("source-data", "source-locked", "data-dir", "locked-dir"):
        bootstrap.add_argument("--" + key, type=Path)
    bootstrap.add_argument("--no-copy", action="store_true")
    preflight = commands.add_parser("preflight")
    preflight.add_argument("--strict", action="store_true")
    doctor = commands.add_parser("doctor")
    doctor.add_argument("--config-home", type=Path)
    for name in ("register-lane", "verify-lane", "verify-isolation"):
        command = commands.add_parser(name)
        command.add_argument("lane", choices=LANES)
        command.add_argument("--receipt", type=Path, required=True)
    sidecar = commands.add_parser("install-sidecar")
    sidecar.add_argument("--config-home", type=Path)
    finalizing = commands.add_parser("finalize")
    finalizing.add_argument("--config-home", type=Path)
    commands.add_parser("refresh-workspaces")
    supervisor = commands.add_parser("supervise")
    supervisor.add_argument("--once", action="store_true")
    running = commands.add_parser("run")
    running.add_argument("--once", action="store_true")
    for name in ("status", "stop", "resume"):
        commands.add_parser(name)
    terminal = commands.add_parser("confirm-terminal")
    terminal.add_argument("task_id")
    terminal.add_argument("--receipt", required=True, type=Path)
    free = commands.add_parser("import-free")
    free.add_argument("descriptor", type=Path)
    package = commands.add_parser("package")
    package.add_argument("hid")
    commands.add_parser("publish")
    return result


def execute(root: Path, args) -> dict:
    root = resolve_allowed_path(root, label="native repository")
    for name in ("source_data", "source_locked", "data_dir", "locked_dir", "config_home", "receipt", "descriptor"):
        value = getattr(args, name, None)
        if value is not None:
            setattr(args, name, resolve_allowed_path(value, base=root, label=name))
    if args.command not in {"status", "doctor"}:
        assert_branch(root)
    if args.command == "bootstrap":
        from lab.native.bootstrap import bootstrap
        return bootstrap(root, source_data=args.source_data, source_locked=args.source_locked,
                         data_dir=args.data_dir, locked_dir=args.locked_dir, copy_data=not args.no_copy)
    if args.command == "preflight":
        from lab.native.bootstrap import preflight
        return preflight(root, strict=args.strict)
    if args.command == "doctor":
        from lab.native.bootstrap import doctor
        return doctor(root, config_home=args.config_home)
    if args.command in {"register-lane", "verify-lane"}:
        receipt = LaneReceipt.model_validate(read_json(args.receipt))
        model, effort = expected_lane(root, args.lane)
        if (receipt.expected_model, receipt.expected_effort) != (model, effort):
            raise ValueError("Lane receipt does not match the configured model and effort")
        if receipt.source == "self_reported":
            raise ValueError("A model's self report is not native verification")
        queue_for(root).register_lane(args.lane, receipt)
        return {"lane": args.lane, "registered": True, "conversation_id": receipt.conversation_id}
    if args.command == "verify-isolation":
        from lab.native.bootstrap import validate_readiness
        value = read_json(args.receipt)
        validate_readiness(root, args.lane, value, queue_for(root).read_lane(args.lane))
        atomic_write_json(runtime_dir(root) / "readiness" / f"{args.lane}.json", value)
        return {"lane": args.lane, "isolation_verified": True}
    if args.command == "install-sidecar":
        from lab.native.bootstrap import install_sidecar
        return install_sidecar(root, config_home=args.config_home)
    if args.command == "refresh-workspaces":
        from lab.native.bootstrap import refresh_workspaces
        return refresh_workspaces(root)
    if args.command == "finalize":
        from lab.native.startup import finalize
        return finalize(root, config_home=args.config_home)
    if args.command == "supervise":
        from lab.native.startup import supervise
        return supervise(root, once=args.once)
    if args.command == "run":
        from lab.native.broker import run
        return run(root, once=args.once)
    if args.command == "status":
        from lab.native.bootstrap import runtime_status
        return runtime_status(root)
    if args.command == "stop":
        atomic_write_text(paths_for(root).stop, "Native dispatch paused by user. Existing attempts retain their real state.\n")
        return {"state": "stopped", "message": "New work paused; running native attempts are not declared terminated"}
    if args.command == "resume":
        from lab.native.bootstrap import preflight
        ready = preflight(root, strict=True)
        if not ready["ready"]:
            return {"state": "blocked_bootstrap", "preflight": ready}
        paths_for(root).stop.unlink(missing_ok=True)
        return {"state": "ready", "message": "Installed sidecar will resume from durable task receipts"}
    if args.command == "confirm-terminal":
        receipt = TerminalEvidence.model_validate(read_json(args.receipt))
        if receipt.task_id != args.task_id:
            raise ValueError("Receipt does not identify the requested task")
        queue = queue_for(root)
        attempt = queue.get_attempt(receipt.attempt_id)
        if receipt.metadata.get("conversation_id") != attempt.lane_receipt.conversation_id:
            raise ValueError("Receipt does not identify the registered native conversation")
        queue.confirm_terminal(args.task_id, receipt.attempt_id, receipt)
        return {"task": queue.get(args.task_id).model_dump()}
    if args.command == "import-free":
        from lab.native.free_data import FreeSource, import_free_source
        return import_free_source(root, FreeSource.model_validate(read_json(args.descriptor))).model_dump(mode="json")
    if args.command == "package":
        from lab.native.publish import package_candidate
        return package_candidate(root, args.hid)
    if args.command == "publish":
        from lab.native.publish import publish
        return publish(root)
    raise ValueError("Unknown native command")


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        result = execute(args.root or repo_root(), args)
    except (ValueError, OSError, RuntimeError) as error:
        print(json.dumps({"ok": False, "error": f"{type(error).__name__}: {error}"}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    if result.get("ready") is False or str(result.get("state", "")).startswith("blocked"):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
