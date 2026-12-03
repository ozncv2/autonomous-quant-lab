import argparse
import ast
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import replace
import hashlib
import importlib
import io
import os
from pathlib import Path
import re
import sys

import numpy as np
from pandas.api.types import is_numeric_dtype

from lab.config import load_system_config
from lab.data.catalog import HYBLOCK_DATASETS, split_dataset
from lab.data.load import zone_range
from lab.data.spool import perturb_numeric_column
from lab.harness import runner
from lab.harness.api import StrategyContext
from lab.harness.holdout import run_holdout
from lab.harness.leak import static_check
from lab.harness.simulate import align_weights
from lab.native_disk import assert_allowed_path, resolve_allowed_path
from lab.paths import paths_for
from lab.policy import load_evaluation_policy
from lab.registry import load_card
from lab.schemas import Spec
from lab.store import FileLock, atomic_write_json, process_started, read_json
from lab.timeutil import utcnow


SAFE_IMPORTS = {
    "numpy", "numpy.linalg", "numpy.fft", "numpy.random", "numpy.typing",
    "pandas", "pandas.api.types", "math", "statistics", "typing", "dataclasses",
    "functools", "itertools", "collections", "collections.abc", "lab.harness.api",
}


class StrategyGuard:
    def __init__(self):
        self.active = ContextVar("native_strategy_scope", default=False)
        sys.addaudithook(self._audit)

    def _audit(self, event, args):
        if not self.active.get():
            return
        if event == "open" or event.startswith((
            "os.", "socket.", "subprocess.", "ctypes.", "shutil.", "urllib.",
            "http.client.", "winreg.", "mmap.", "pty.", "webbrowser.",
        )) or event in {"sys.settrace", "sys.setprofile", "sys.addaudithook", "import"}:
            raise PermissionError(f"Strategy operation blocked: {event}")

    @contextmanager
    def scope(self):
        token = self.active.set(True)
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                yield
        finally:
            self.active.reset(token)


def preload(source: str) -> None:
    imports = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")
    if imports - SAFE_IMPORTS:
        raise ValueError("Unsupported numerical import: " + ", ".join(sorted(imports - SAFE_IMPORTS)))
    for name in sorted(SAFE_IMPORTS | {"pandas.core.reshape.reshape"}):
        importlib.import_module(name)
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            module = importlib.import_module(node.module)
            for alias in node.names:
                if alias.name != "*":
                    getattr(module, alias.name)


def hyblock_requirements(spec: Spec, source: str) -> list[str]:
    declared = None
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "DATASETS" for target in node.targets):
            declared = ast.literal_eval(node.value)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "DATASETS":
            declared = ast.literal_eval(node.value)
    named = {split_dataset(item)[0] for item in declared or []} & HYBLOCK_DATASETS
    required = {split_dataset(item)[0] for item in spec.data_inputs} & HYBLOCK_DATASETS
    called = any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                 and node.func.attr == "hyblock" for node in ast.walk(tree))
    if not named or not named & required or not called:
        return ["Native strategy must declare and actually use a specified Hyblock dataset through ctx.hyblock()."]
    return []


def check_hyblock_dependency(root, spec, strategy, ctx, variants) -> list[str]:
    stop = ctx.index.searchsorted(zone_range(root, "research")[1], side="right")
    research = ctx.copy(stop)
    if not research._hyblock:
        return ["Hyblock dependency cannot be measured without research observations."]
    selected = [item for item in variants if item[0] == "selected"
                or spec.evidence_protocol and item[0] in spec.evidence_protocol.eligible_variants][:2]
    accessed = set()
    original = StrategyContext.hyblock

    def observed(context, name):
        accessed.add(name)
        return original(context, name)

    StrategyContext.hyblock = observed
    try:
        for _, params in selected:
            accessed.clear()
            baseline, _ = align_weights(strategy.target_weights(research.copy(), deepcopy(params)),
                                         research.index, research.symbols)
            used = accessed & set(research._hyblock)
            if not used:
                continue
            mmap_dir = runner.hyblock_mmap_dir(root)
            for perturbation in ("zero", "reverse"):
                changed = dict(research._hyblock)
                altered = False
                for name in used:
                    frame = research._hyblock[name].copy(deep=False)
                    frame_altered = False
                    for column in frame.columns:
                        if column in {"ts", "available_ts", "symbol", "exchange", "variant", "side"} or not is_numeric_dtype(frame[column]):
                            continue
                        perturbed, did_alter = perturb_numeric_column(frame[column], perturbation, mmap_dir=mmap_dir)
                        if did_alter and perturbed is not None:
                            frame[column] = perturbed
                            frame_altered = True
                    if frame_altered:
                        changed[name] = frame
                        altered = True
                if not altered:
                    del changed
                    continue
                altered_ctx = replace(research.copy(), _hyblock=changed)
                try:
                    weights, _ = align_weights(strategy.target_weights(altered_ctx, deepcopy(params)),
                                                research.index, research.symbols)
                    values = weights.to_numpy()
                    if np.isfinite(values).all() and not np.allclose(baseline.to_numpy(), values, rtol=0, atol=1e-9):
                        return []
                except Exception:
                    continue
                finally:
                    del altered_ctx, changed
    finally:
        StrategyContext.hyblock = original
    return ["Hyblock access was not shown to affect eligible target weights in the research sample."]


def execute(root: Path, action: str, hid: str) -> dict:
    card = load_card(root, hid)
    paths = paths_for(root)
    if card.current_spec_version is None:
        raise ValueError("The hypothesis has no registered spec")
    source = (paths.hypothesis_dir(hid) / f"strategy_v{card.current_spec_version}.py").read_text(encoding="utf-8")
    violations = {"static": static_check(source, load_system_config(root).harness.timeframes, root=root),
                  "runtime": [], "truncation": []}
    spec = Spec.model_validate(read_json(paths.spec_path(hid, card.current_spec_version)))
    historical = load_evaluation_policy(root).historical
    if historical and not violations["static"]:
        violations["static"].extend(hyblock_requirements(spec, source))
    result = {"action": action, "hid": hid, "root": str(root), "status": card.status,
              "source_sha256": hashlib.sha256(source.encode()).hexdigest(), "result_ids": [],
              "violations": violations, "ok": False, "exit_code": 2, "error_type": None, "error": None}
    if violations["static"]:
        return result
    preload(source)
    guard = StrategyGuard()
    runner.strategy_scope = guard.scope
    runner.strategy_validator = check_hyblock_dependency
    if action == "holdout":
        result["status"] = run_holdout(root, hid)
        result.update(ok=True, exit_code=0)
    else:
        if action == "leakcheck":
            measured = runner.leakcheck(root, hid)
        else:
            measured = runner.recover_backtest(root, hid) or runner.run_backtest(root, hid)
        result.update(ok=measured.exit_code == 0, exit_code=measured.exit_code,
                      status=load_card(root, hid).status, violations=measured.violations,
                      result_ids=[item.result_id for item in measured.results])
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--action", choices=("leakcheck", "backtest", "holdout"), required=True)
    parser.add_argument("--hid", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if not re.fullmatch(r"H-\d{4,}", args.hid):
        return 4
    try:
        assert_allowed_path(args.root, label="native worker repository")
        assert_allowed_path(args.output, label="native worker output")
        root = resolve_allowed_path(args.root, label="native worker repository")
        output = resolve_allowed_path(args.output, base=root, label="native worker output")
        if output == root or not output.is_relative_to(root):
            raise ValueError("Native worker output must remain inside the B checkout")
        lock_file = resolve_allowed_path(output.parent / "worker.lock", label="native worker lock")
        started_file = resolve_allowed_path(output.parent / "worker_started.json", label="native worker receipt")
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 4
    lock = FileLock(lock_file, stale_seconds=315360000, timeout=0)
    try:
        lock.acquire()
    except TimeoutError:
        return 3
    try:
        if output.exists():
            previous = read_json(output)
            if (previous.get("action"), previous.get("hid"), previous.get("root")) != (args.action, args.hid, str(root)):
                return 4
            return int(previous["exit_code"])
        atomic_write_json(started_file, {
            "pid": os.getpid(), "started": process_started(os.getpid()), "ts": utcnow().isoformat(),
            "root": str(root), "action": args.action, "hid": args.hid,
        })
        log = io.StringIO()
        try:
            with redirect_stdout(log), redirect_stderr(log):
                result = execute(root, args.action, args.hid)
        except Exception as error:
            result = {"ok": False, "exit_code": 1, "action": args.action, "hid": args.hid,
                      "root": str(root), "status": None, "result_ids": [],
                      "violations": {"static": [], "runtime": [], "truncation": []},
                      "error_type": type(error).__name__, "error": str(error)[:2000]}
        result["log"] = log.getvalue()[-16000:]
        atomic_write_json(output, result)
        return int(result["exit_code"])
    finally:
        lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
