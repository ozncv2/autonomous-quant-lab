"""Command-line access to the research contracts and registry."""

import argparse
from collections.abc import Iterator
from dataclasses import asdict
import json
import os
from pathlib import Path
import re
import sys
from textwrap import indent
from typing import Any, get_args

from pydantic import ValidationError

from lab.config import load_system_config
from lab.fingerprint import find_similar
from lab.ids import next_hypothesis_id, next_id
from lab.memory import LessonHistory
from lab.paths import paths_for, repo_root
from lab.records import RecordRejected
from lab.registry import (
    RegistrationRejected, SpecRejected, add_spec, load_cards, load_graveyard,
    register_hypothesis, transition,
)
from lab.timeutil import to_iso, utcnow
from lab.schemas import Actor, HypothesisCard, HypothesisStatus, Lesson, MODEL_REGISTRY, RunRecord, Spec, normalize_tokens
from lab.state import IllegalTransition, pick_next
from lab.status import write_status
from lab.store import atomic_write_json, read_json, read_jsonl


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m lab", exit_on_error=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("export-schemas")
    validate = commands.add_parser("validate", exit_on_error=False)
    validate.add_argument("file", type=Path)
    validate.add_argument("--type", choices=MODEL_REGISTRY)
    register = commands.add_parser("register")
    register.add_argument("file", type=Path)
    spec = commands.add_parser("add-spec")
    spec.add_argument("file", type=Path)
    change = commands.add_parser("transition", exit_on_error=False)
    change.add_argument("hid")
    change.add_argument("status", choices=get_args(HypothesisStatus))
    change.add_argument("--reason", required=True)
    change.add_argument("--actor", choices=get_args(Actor), default="cli")
    similar = commands.add_parser("similar")
    similar.add_argument("file", type=Path)
    commands.add_parser("next")
    commands.add_parser("status")
    new_id = commands.add_parser("new-id", exit_on_error=False)
    new_id.add_argument("kind", choices=("H", "D", "R", "Q", "L", "RC"))
    data = commands.add_parser("data", exit_on_error=False)
    data_commands = data.add_subparsers(dest="data_command", required=True)
    download = data_commands.add_parser("download", exit_on_error=False)
    hyblock = data_commands.add_parser("hyblock-import", exit_on_error=False)
    for transfer in (download, hyblock):
        transfer.add_argument("--datasets", nargs="+")
        transfer.add_argument("--symbols", nargs="+")
        transfer.add_argument("--force", action="store_true")
    hyblock.add_argument("--workers", type=int, default=4)
    for name in ("check", "snapshot", "summary", "seal", "hyblock-fetch", "hyblock-verify"):
        data_commands.add_parser(name, exit_on_error=False)
    for name in ("backtest", "leakcheck"):
        harness = commands.add_parser(name, exit_on_error=False)
        harness.add_argument("hid")
    exploration = commands.add_parser("record-exploration", exit_on_error=False)
    exploration.add_argument("file", type=Path)
    decide = commands.add_parser("decide", exit_on_error=False)
    decide.add_argument("file", type=Path)
    ask = commands.add_parser("ask", exit_on_error=False)
    ask.add_argument("hid")
    ask.add_argument("--text", required=True)
    ask.add_argument("--option", action="append", default=[])
    answer = commands.add_parser("answer", exit_on_error=False)
    answer.add_argument("qid")
    answer.add_argument("--text", required=True)
    answer.add_argument("--new-spec-version", type=int)
    lesson = commands.add_parser("lesson", exit_on_error=False)
    lesson.add_argument("--title")
    lesson.add_argument("--text")
    lesson.add_argument("--scope", nargs="+")
    lesson.add_argument("--evidence", nargs="+")
    lesson.add_argument("--strength", choices=("single_run", "multiple_runs", "forward"))
    lesson.add_argument("--id")
    lesson.add_argument("--retire", action="store_true")
    lesson.add_argument("--by", metavar="L-YYYY")
    lesson.add_argument("--supersedes", nargs="+")
    show = commands.add_parser("lesson-show", exit_on_error=False)
    show.add_argument("ids", nargs="*")
    show.add_argument("--scope", nargs="+", action="extend", default=[])
    show.add_argument("--all", action="store_true")
    audit = commands.add_parser("audit", exit_on_error=False)
    audit.add_argument("hid")
    audit.add_argument("--verdict", choices=("pass", "fail"), required=True)
    audit.add_argument("--findings-file", type=Path, required=True)
    context = commands.add_parser("context", exit_on_error=False)
    context.add_argument("actor", choices=("analyst", "developer", "auditor"))
    context.add_argument("--hid")
    cycle = commands.add_parser("cycle", exit_on_error=False)
    cycle.add_argument("--dry-run", action="store_true")
    cycle.add_argument("--json", action="store_true", help="Döngü sonucunu tek satır JSON olarak yaz")
    run = commands.add_parser("run", exit_on_error=False, help="Araştırma turlarını çalıştır")
    run.add_argument("--tours", type=int, required=True, help="Bitirilecek tur sayısı (en az 1)")
    run.add_argument("--max-cycles", type=int, help="Döngü sınırı (varsayılan: 12 × tur + tur // 10 + 1)")
    schedule = commands.add_parser("schedule", exit_on_error=False)
    schedule.add_subparsers(dest="schedule_command", required=True).add_parser("print")
    return parser


def _crash_log(root: Path, *, announce: bool) -> None:
    """Leave a trace when a cycle process dies.

    The start line (with the process id) goes to the cycle log, and faulthandler writes the stack
    of every thread to crash.log if Python itself crashes (an access violation, for example).
    A process killed from outside or a power loss still leaves only the start line; the next cycle
    then records the interrupted one.
    """
    import faulthandler
    import os

    from lab.paths import paths_for
    from lab.timeutil import to_iso, utcnow

    logs = paths_for(root).data_dir / "logs"
    try:
        logs.mkdir(parents=True, exist_ok=True)
        handle = (logs / "crash.log").open("a", encoding="utf-8")
        handle.write(f"{to_iso(utcnow())} cycle pid={os.getpid()}\n")
        handle.flush()
        faulthandler.enable(handle, all_threads=True)
    except OSError:
        pass  # Diagnostics must never stop a cycle.
    if announce:
        print(f"{to_iso(utcnow())} cycle start pid={os.getpid()}", flush=True)


def _infer_type(path: Path) -> str:
    if path.name == "card.json":
        return "hypothesis_card"
    for pattern, name in (
        (r"spec_v\d+\.json", "spec"),
        (r"impl_v\d+\.json", "implementation_note"),
        (r"RC-\d+\.json", "result_card"),
    ):
        if re.fullmatch(pattern, path.name):
            return name
    names = {
        "ledger.jsonl": "run_record", "decisions.jsonl": "decision",
        "outcomes.jsonl": "outcome", "lessons.jsonl": "lesson",
        "graveyard.jsonl": "graveyard_entry", "events.jsonl": "event",
        "questions.jsonl": "questions",
    }
    if path.name in names:
        return names[path.name]
    if path.parent.name == "templates" and path.name.endswith(".example.json"):
        name = path.name.removesuffix(".example.json")
        if name in MODEL_REGISTRY:
            return name
    raise ValueError(f"Cannot infer model for {path}; use --type NAME")


def _validate_record(record: dict[str, Any], name: str) -> None:
    if name == "questions":
        name = record.get("type", "question")
        if name not in {"question", "answer"}:
            raise ValueError(f"Unknown question record type: {name}")
    MODEL_REGISTRY[name].model_validate(record)


def _validate_file(root: Path, path: Path, name: str | None) -> None:
    path = root / path
    name = name or _infer_type(path)
    if path.suffix == ".jsonl":
        with path.open(encoding="utf-8") as handle:
            for number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except ValueError as error:
                    raise ValueError(f"{path}: invalid JSONL at line {number}: {error}") from error
                if not isinstance(record, dict):
                    raise ValueError(f"{path}: expected a JSON object at line {number}")
                _validate_record(record, name)
    else:
        _validate_record(read_json(path), name)


def _lesson_trail(history: LessonHistory, root: Lesson) -> Iterator[str]:
    ancestors = {root.lesson_id}
    stack = [(root, iter(history.predecessors.get(root.lesson_id, {}).items()))]
    while stack:
        parent, sources = stack[-1]
        source = next(sources, None)
        if source is None:
            ancestors.remove(parent.lesson_id)
            stack.pop()
            continue
        old_id, original = source
        if old_id in ancestors:
            continue
        old = history.latest.get(old_id)
        label = "birleştirilen" if old_id in parent.supersedes else "yerine geçtiği"
        if original is None:
            original = old.text if old else "Bilinmeyen ders."
        yield indent(f"{label} {old_id}: {original}", "  " * len(stack))
        if old is not None and old_id in history.predecessors:
            ancestors.add(old_id)
            stack.append((old, iter(history.predecessors[old_id].items())))


def _show_lessons(root: Path, args: argparse.Namespace) -> int:
    history = LessonHistory.read(paths_for(root))
    lessons = history.latest
    scopes = set(normalize_tokens(args.scope))
    matches = [item.lesson_id for item in lessons.values()
               if item.status == "active" and (args.all or not scopes.isdisjoint(item.scope))]
    blocks = []
    found = False
    for lesson_id in dict.fromkeys([*args.ids, *matches]):
        item = lessons.get(lesson_id)
        if item is None:
            blocks.append(f"Unknown lesson id: {lesson_id}")
            continue
        found = True
        lines = [item.lesson_id, f"status: {item.status}", f"strength: {item.evidence_strength}",
                 f"scope: {', '.join(item.scope)}", f"evidence: {', '.join(item.evidence_refs)}",
                 f"title: {item.title or '—'}", f"text: {item.text}"]
        if item.supersedes:
            lines.append("supersedes: " + ", ".join(item.supersedes))
        if item.retired_by:
            lines.append(f"retired_by: {item.retired_by}")
        lines.extend(_lesson_trail(history, item))
        blocks.append("\n".join(lines))
    print("\n\n".join(blocks) or "No matching lessons.")
    return 0 if found else 1


def _data_command(root: Path, args: argparse.Namespace) -> int:
    if args.data_command == "summary":
        from lab.data.manifest import print_summary

        print_summary(root)
    elif args.data_command == "seal":
        from lab.data.manifest import seal_manifest

        print(f"SHA-256 ile mühürlenen Parquet sayısı: {seal_manifest(root)}")
    elif args.data_command == "check":
        from lab.data.quality import run_checks

        run_checks(root)
        print(paths_for(root).data_quality_report)
    elif args.data_command == "hyblock-import":
        from lab.data.hyblock import import_hyblock

        totals = import_hyblock(root, datasets=args.datasets, symbols=args.symbols,
                                force=args.force, workers=args.workers)
        return 1 if totals["error"] else 0
    elif args.data_command == "hyblock-fetch":
        from lab.data.hyblock_fetch import fetch_hyblock

        return int(bool(fetch_hyblock(root)["failed"]))
    elif args.data_command == "hyblock-verify":
        from lab.data.hyblock_verify import verify_hyblock

        return verify_hyblock(root)
    else:
        from lab.config import load_data_config
        from lab.data.download import download, http_fetch, retrying

        config = load_data_config(root)
        fetch = http_fetch(config.timeout_seconds)
        if args.data_command == "download":
            totals = download(root, fetch, datasets=args.datasets, symbols=args.symbols, force=args.force)
            return 1 if totals["error"] else 0
        from lab.data.snapshot import snapshot_exchange_info

        print(snapshot_exchange_info(root, retrying(fetch, config.retries)))
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "native":
        from lab.native.cli import main as native_main
        return native_main(arguments[1:])
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        args = _parser().parse_args(argv)
        root = repo_root()
        if args.command in {"run", "cycle", "schedule"}:
            from lab.native.settings import refuse_external_provider
            refuse_external_provider(root)
        if args.command == "transition" and args.status in {"accepted", "qualified_historical", "rejected"}:
            raise IllegalTransition("İkinci sınav durumunu yalnızca kapı belirler.")

        from os import environ

        source = getattr(args, "file", None) or getattr(args, "findings_file", None)
        if source is not None and environ.get("LAB_AGENT_TASK") == "1":
            # Claude file rules do not cover indirect reads by lab subprocesses.
            paths = paths_for(root)
            path = (root / source).resolve()
            if path.suffix.lower() == ".tmp":
                path = path.with_suffix("")
            if (path in {paths.ledger, paths.status} or path.is_relative_to(paths.locked_dir)
                    or path == root / "reports/2026-11-29-bagimsiz-denetim.md"
                    or (path.parent.parent == paths.research and re.fullmatch(
                        r"holdout_v\d+\.json|demoya_hazir\.md", path.name, re.IGNORECASE))):
                raise PermissionError("Bu dosya ajanlara kapalı.")

        if args.command == "export-schemas":
            paths = paths_for(root)
            for name, model in MODEL_REGISTRY.items():
                target = paths.schemas / f"{name}.schema.json"
                atomic_write_json(target, model.model_json_schema())
                print(target.name)
        elif args.command == "validate":
            _validate_file(root, args.file, args.type)
            print(f"OK {args.file}")
        elif args.command == "register":
            data = read_json(root / args.file)
            # The registry stamps the times; a draft does not have to carry them.
            data.setdefault("created", to_iso(utcnow()))
            data.setdefault("updated", data["created"])
            draft = HypothesisCard.model_validate(data)
            print(register_hypothesis(root, draft).id)
        elif args.command == "add-spec":
            data = read_json(root / args.file)
            data.setdefault("created", to_iso(utcnow()))
            spec = Spec.model_validate(data)
            if spec.evidence_protocol is None:
                raise SpecRejected("Yeni spec için evidence_protocol gerekli.")
            add_spec(root, spec)
            print(f"{spec.spec_id} spec_ready")
        elif args.command == "transition":
            if args.status == "holdout_test":
                from lab.evidence import check_holdout_window

                ledger = (RunRecord.model_validate(row) for row in read_jsonl(paths_for(root).ledger))
                check_holdout_window(root, utcnow(), ledger, require_complete=False)
            card = transition(root, args.hid, args.status, args.reason, args.actor)
            print(f"{card.id} {card.status}")
        elif args.command == "similar":
            card = HypothesisCard.model_validate(read_json(root / args.file))
            threshold = load_system_config(root).loop.similarity_threshold
            for ref in find_similar(card, load_cards(root), load_graveyard(root), threshold):
                print(f"{ref.id} {ref.source} {ref.similarity:.3f}")
        elif args.command == "next":
            actor, hid = pick_next(load_cards(root))
            print(f"{actor} {hid or '-'}")
        elif args.command == "status":
            print(write_status(root))
        elif args.command == "new-id":
            print(next_hypothesis_id(root) if args.kind == "H" else next_id(root, args.kind))
        elif args.command == "data":
            return _data_command(root, args)
        elif args.command == "lesson-show":
            return _show_lessons(root, args)
        elif args.command in {"backtest", "leakcheck"}:
            from lab.harness.runner import leakcheck, run_backtest

            run = run_backtest if args.command == "backtest" else leakcheck
            return run(root, args.hid).exit_code
        elif args.command == "record-exploration":
            from lab.evidence import Exploration, record_exploration

            if os.environ.get("LAB_AGENT_TASK") == "1":
                raise PermissionError("Keşif denemelerini yalnız veri operatörü kaydeder.")
            scan = Exploration.model_validate(read_json(root / args.file))
            record_exploration(root, scan)
            print(scan.scan_id)
        elif args.command in {"decide", "ask", "answer", "lesson", "audit"}:
            from lab import records

            if args.command == "decide":
                print(records.decide(root, read_json(root / args.file)).decision_id)
            elif args.command == "ask":
                print(records.ask(root, args.hid, args.text, args.option).question_id)
            elif args.command == "answer":
                print(records.answer(root, args.qid, args.text, args.new_spec_version).question_id)
            elif args.command == "lesson":
                print(records.lesson(root, args.text, args.scope, args.evidence, args.strength,
                                     args.id, args.retire, title=args.title, supersedes=args.supersedes,
                                     by=args.by).lesson_id)
            else:
                print(records.audit(root, args.hid, args.verdict, read_json(root / args.findings_file)))
        elif args.command == "context":
            from lab.context import build_context

            print(build_context(root, args.actor, args.hid), end="")
        elif args.command == "cycle":
            from lab.orchestrator import run_cycle

            if not args.dry_run:
                _crash_log(root, announce=not args.json)
            result = run_cycle(root, dry_run=args.dry_run)
            if args.json:
                print(json.dumps(asdict(result)))
            else:
                print(f"{result.action} {result.hid or 'new'}")
                if result.message:
                    print(result.message)
            return 0 if result.ok else 1
        elif args.command == "run":
            from lab.run import report_console_close, run_tours

            report_console_close()
            print(f"RUN START: pid {os.getpid()}, {args.tours} tur", flush=True)
            try:
                return run_tours(root, args.tours, max_cycles=args.max_cycles)
            except KeyboardInterrupt:
                print("RUN STOPPED: Ctrl+C", flush=True)
                return 130
        elif args.command == "schedule":
            from lab.schedule import print_schedule

            print_schedule(root)
        return 0
    except (RegistrationRejected, SpecRejected, IllegalTransition, RecordRejected) as error:
        print(f"Rejected: {error}", file=sys.stderr)
        return 2
    except ValidationError as error:
        print("Error: validation failed", file=sys.stderr)
        print(error, file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, argparse.ArgumentError) as error:
        message = str(error).replace("\n", " ")
        print(f"Error: {message}", file=sys.stderr)
        return 1
    except SystemExit as error:
        return 0 if error.code == 0 else 1
