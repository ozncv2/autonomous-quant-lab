"""AST screening and prefix-invariance checks; these are not a security sandbox."""

import ast
from copy import deepcopy
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd

from lab.data.catalog import HYBLOCK_DATASETS, split_dataset
from lab.data.external import is_external
from lab.harness.api import StrategyContext
from lab.harness.bars import TIMEFRAMES
from lab.harness.simulate import InvalidWeights, align_weights


ALLOWED = {"numpy", "pandas", "math", "statistics", "typing", "dataclasses", "functools",
           "itertools", "collections", "lab.harness.api"}
FORBIDDEN = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "input", "breakpoint",
             "getattr", "setattr", "delattr", "vars", "dir"}
FORBIDDEN_ATTRIBUTES = {"sys", "os", "subprocess", "socket", "ctypes", "threading", "_thread",
                        "multiprocessing", "builtins", "importlib", "modules", "f_globals", "f_locals",
                        "f_builtins", "gi_frame", "cr_frame", "query"}


def _negative(node):
    try:
        value = ast.literal_eval(node)
        return isinstance(value, (int, float)) and value < 0
    except (ValueError, TypeError):
        return False


def static_check(source: str, timeframes=TIMEFRAMES, *, root: Path | None = None) -> list[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return [f"line {error.lineno}: {error.msg}"]
    errors = []
    numpy_names = {"numpy", "np"}
    roll_names = set()
    file_methods = {
        "load", "loadtxt", "genfromtxt", "fromfile", "memmap", "save", "savez", "savetxt",
        "to_csv", "to_parquet", "to_pickle", "to_hdf", "to_feather", "to_excel", "to_sql", "to_json",
    }
    def report(node, text):
        errors.append(f"line {node.lineno}: {text}")
    for node in ast.walk(tree):
        # Reject file accessors before they can be bound to another name.
        accessors = []
        if isinstance(node, ast.Attribute):
            accessors = [node.attr]
            if node.attr.startswith("__") or node.attr in FORBIDDEN_ATTRIBUTES:
                report(node, f"Unsafe attribute is not allowed: {node.attr}")
        elif isinstance(node, ast.ImportFrom):
            accessors = [alias.name for alias in node.names]
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            report(node, "Dunder names are not allowed")
        for accessor in accessors:
            if accessor.startswith("__") or accessor in FORBIDDEN:
                report(node, f"Unsafe accessor is not allowed: {accessor}")
            if accessor.startswith("read_") or accessor in file_methods:
                report(node, f"File I/O is not allowed: {accessor}")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for module in modules:
                if (getattr(node, "level", 0) or not any(
                    module == allowed or (allowed != "lab.harness.api" and module.startswith(allowed + "."))
                    for allowed in ALLOWED
                )):
                    report(node, f"Import is not allowed: {module}")
            if isinstance(node, ast.Import):
                numpy_names.update(alias.asname or alias.name for alias in node.names if alias.name == "numpy")
            elif node.module == "numpy":
                roll_names.update(alias.asname or alias.name for alias in node.names if alias.name == "roll")
        if isinstance(node, ast.Attribute) and node.attr in {"bfill", "backfill"}:
            report(node, f"Future fill is not allowed: .{node.attr}")
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute) and node.value.attr in {"iloc", "iat"}:
            indices = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
            if any(_negative(index) for index in indices):
                report(node, "Negative iloc/iat index is not allowed")
        if not isinstance(node, ast.Call):
            continue
        name = node.func.id if isinstance(node.func, ast.Name) else None
        attr = node.func.attr if isinstance(node.func, ast.Attribute) else None
        keywords = {kw.arg: kw.value for kw in node.keywords}
        if name in FORBIDDEN:
            report(node, f"Forbidden call: {name}")
        if attr == "shift":
            shift = node.args[0] if node.args else keywords.get("periods")
            if _negative(shift):
                report(node, "Negative shift is not allowed")
        if isinstance(keywords.get("center"), ast.Constant) and keywords["center"].value is True:
            report(node, "center=True is not allowed")
        method = keywords.get("method")
        if attr == "fillna" and isinstance(method, ast.Constant) and method.value in {"bfill", "backfill"}:
            report(node, "Future fillna method is not allowed")
        numpy_roll = (attr == "roll" and isinstance(node.func.value, ast.Name)
                      and node.func.value.id in numpy_names) or name in roll_names
        if numpy_roll:
            shift = node.args[1] if len(node.args) >= 2 else keywords.get("shift")
            if _negative(shift):
                report(node, "Negative numpy.roll shift is not allowed")

    assignments = {}
    functions = []
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    assignments[target.id] = (node, node.value)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "target_weights":
            functions.append(node)
    for name in ("TIMEFRAME", "DATASETS", "SYMBOLS"):
        if name not in assignments:
            if name == "TIMEFRAME":
                errors.append("line 1: Missing TIMEFRAME definition")
            continue
        node, expr = assignments[name]
        try:
            value = ast.literal_eval(expr)
        except (ValueError, TypeError):
            report(node, f"{name} must be a literal")
            continue
        if name == "TIMEFRAME":
            valid = isinstance(value, str) and value in timeframes
        elif name == "DATASETS":
            try:
                valid = isinstance(value, list) and all(
                    isinstance(v, str) and (split_dataset(v)[0] in {"funding", "metrics_5m", *HYBLOCK_DATASETS}
                    or root is not None and is_external(root, split_dataset(v)[0]))
                    for v in value
                )
            except ValueError:
                valid = False
        else:
            valid = value is None or (isinstance(value, list) and all(isinstance(v, str) for v in value))
        if not valid:
            report(node, f"Invalid {name} definition")
    if len(functions) != 1:
        errors.append("line 1: Define exactly one target_weights function with two parameters")
    else:
        node = functions[0]
        args = node.args
        if (isinstance(node, ast.AsyncFunctionDef) or len(args.posonlyargs + args.args) != 2
                or args.kwonlyargs or args.vararg or args.kwarg or "target_weights" in assignments):
            report(node, "target_weights must be a function with two parameters")
    return errors


def truncation_check(
    strategy: ModuleType, ctx: StrategyContext, params: dict, cut_fractions,
) -> list[str]:
    try:
        full, _ = align_weights(strategy.target_weights(ctx.copy(), deepcopy(params)), ctx.index, ctx.symbols)
    except InvalidWeights:
        # Invalid output is recorded as an invalid variant by the simulator.
        return []
    except Exception:
        # A failure on the full context is a runtime crash, not prefix leakage.
        return []
    errors = []
    for q in cut_fractions:
        c = min(int(q * len(ctx.index)), len(ctx.index) - 1)
        cut_ctx = ctx.copy(c + 1)
        try:
            cut, _ = align_weights(strategy.target_weights(cut_ctx, deepcopy(params)),
                                   cut_ctx.index, cut_ctx.symbols)
        except Exception as error:
            errors.append(f"q={q}: truncated context raised {type(error).__name__}: {error}")
            continue
        expected = full.iloc[:c + 1].to_numpy()
        actual = cut.to_numpy()
        if np.allclose(expected, actual, rtol=0, atol=1e-9, equal_nan=True):
            continue
        row, col = np.argwhere(~np.isclose(expected, actual, rtol=0, atol=1e-9, equal_nan=True))[0]
        ts = pd.Timestamp(ctx.index[row], unit="ms", tz="UTC").isoformat()
        errors.append(f"q={q}: weights differ at {ts}, symbol={ctx.symbols[col]}")
    return errors
