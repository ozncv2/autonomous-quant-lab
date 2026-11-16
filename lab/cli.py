"""Command-line access to the research contracts and registry."""

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, get_args

from pydantic import ValidationError

from lab.config import load_system_config
from lab.fingerprint import find_similar
from lab.ids import next_hypothesis_id, next_id
from lab.paths import paths_for, repo_root
from lab.registry import (
    RegistrationRejected, SpecRejected, add_spec, load_cards, load_graveyard,
    register_hypothesis, transition,
)
from lab.schemas import Actor, HypothesisCard, HypothesisStatus, MODEL_REGISTRY, Spec
from lab.state import IllegalTransition, pick_next
from lab.status import write_status
from lab.store import atomic_write_json, read_json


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
    download.add_argument("--datasets", nargs="+")
    download.add_argument("--symbols", nargs="+")
    download.add_argument("--force", action="store_true")
    for name in ("check", "snapshot", "summary"):
        data_commands.add_parser(name, exit_on_error=False)
    for name in ("backtest", "leakcheck"):
        harness = commands.add_parser(name, exit_on_error=False)
        harness.add_argument("hid")
    return parser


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


def _data_command(root: Path, args: argparse.Namespace) -> int:
    if args.data_command == "summary":
        from lab.data.manifest import print_summary

        print_summary(root)
    elif args.data_command == "check":
        from lab.data.quality import run_checks

        run_checks(root)
        print(paths_for(root).data_quality_report)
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
    try:
        args = _parser().parse_args(argv)
        root = repo_root()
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
            draft = HypothesisCard.model_validate(read_json(root / args.file))
            print(register_hypothesis(root, draft).id)
        elif args.command == "add-spec":
            spec = Spec.model_validate(read_json(root / args.file))
            add_spec(root, spec)
            print(f"{spec.spec_id} spec_ready")
        elif args.command == "transition":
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
        elif args.command in {"backtest", "leakcheck"}:
            from lab.harness.runner import leakcheck, run_backtest

            run = run_backtest if args.command == "backtest" else leakcheck
            return run(root, args.hid).exit_code
        return 0
    except (RegistrationRejected, SpecRejected, IllegalTransition) as error:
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
