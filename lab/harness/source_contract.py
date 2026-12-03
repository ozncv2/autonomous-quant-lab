import ast
from pathlib import Path

from lab.config import load_system_config
from lab.data.catalog import HYBLOCK_DATASETS, split_dataset
from lab.harness.leak import static_check
from lab.policy import load_evaluation_policy
from lab.schemas import Spec


SAFE_IMPORTS = frozenset({
    "numpy", "numpy.linalg", "numpy.fft", "numpy.random", "numpy.typing",
    "pandas", "pandas.api.types", "math", "statistics", "typing", "dataclasses",
    "functools", "itertools", "collections", "collections.abc", "lab.harness.api",
})

P4A_CONTRACT_VERSION = "p4a_det_v1"
P4A_SAFE_IMPORTS = SAFE_IMPORTS - {"numpy.random"}

P4A_FORBIDDEN_ATTRS = frozenset({
    "random", "default_rng", "RandomState", "Generator", "BitGenerator",
    "MT19937", "PCG64", "PCG64DXSM", "Philox", "SFC64", "SeedSequence",
    "sample", "shuffle", "permutation", "permuted", "choice", "uniform",
    "normal", "standard_normal", "randn", "rand", "randint", "integers",
    "binomial", "poisson", "exponential", "gamma", "beta", "chisquare",
    "dirichlet", "multinomial", "multivariate_normal", "seed",
    "get_state", "set_state", "now", "today", "utcnow", "monotonic",
    "perf_counter", "process_time", "urandom", "uuid1", "uuid4",
    "environ", "getpid", "getppid",
})

P4A_FORBIDDEN_CALL_NAMES = frozenset({
    "id", "hash", "random", "default_rng", "RandomState", "Generator",
    "BitGenerator", "sample", "shuffle", "permutation", "choice",
    "uniform", "normal", "randn", "rand", "randint", "seed", "urandom",
})

P4A_FORBIDDEN_BARE_NAMES = frozenset({
    "random", "default_rng", "RandomState", "Generator", "BitGenerator",
})

P4A_PURE_TOP_CALLS = frozenset({
    "int", "float", "str", "bool", "tuple", "list", "dict",
    "frozenset", "range", "len", "min", "max", "abs", "round", "sum",
})

P4A_PURE_MATH_FUNCS = frozenset({
    "sqrt", "log", "log1p", "log2", "log10", "exp", "expm1",
    "fabs", "floor", "ceil", "sin", "cos", "tan", "atan", "pow",
})

P4A_PURE_MATH_CONSTS = frozenset({"pi", "e", "tau", "inf", "nan"})

P4A_MUTATING_METHODS = frozenset({
    "append", "extend", "insert", "pop", "clear", "update",
    "setdefault", "sort", "reverse", "remove", "add", "discard",
})


def static_import_check(source: str, *, allowed=None) -> list[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    permitted = SAFE_IMPORTS if allowed is None else frozenset(allowed)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if getattr(node, "level", 0):
                imports.add("." * node.level + (node.module or ""))
            else:
                imports.add(node.module or "")
    disallowed = sorted(imports - permitted)
    if disallowed:
        return ["Unsupported numerical import: " + ", ".join(disallowed)]
    return []


def hyblock_requirements(spec: Spec, source: str) -> list[str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    declared = None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "DATASETS" for target in node.targets):
            try:
                declared = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                declared = None
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "DATASETS":
            try:
                declared = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                declared = None
    if not isinstance(declared, list) or not all(isinstance(item, str) for item in declared):
        declared = []
    named = set()
    for item in declared:
        try:
            named.add(split_dataset(item)[0])
        except ValueError:
            continue
    named &= HYBLOCK_DATASETS
    required = set()
    for item in spec.data_inputs:
        try:
            required.add(split_dataset(item)[0])
        except ValueError:
            continue
    required &= HYBLOCK_DATASETS
    called = any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                 and node.func.attr == "hyblock" for node in ast.walk(tree))
    if not named or not named & required or not called:
        return ["Native strategy must declare and actually use a specified Hyblock dataset through ctx.hyblock()."]
    return []


def preflight_source(root: Path, spec: Spec, source: str, *, historical: bool | None = None,
                     require_hyblock: bool | None = None) -> list[str]:
    errors = static_check(source, load_system_config(root).harness.timeframes, root=root)
    try:
        ast.parse(source)
    except SyntaxError as error:
        syntax = f"line {error.lineno}: {error.msg}"
        if syntax not in errors:
            errors.append(syntax)
        return errors
    for item in static_import_check(source):
        if item not in errors:
            errors.append(item)
    if require_hyblock is None:
        check_hyblock = load_evaluation_policy(root).historical if historical is None else historical
    else:
        check_hyblock = require_hyblock
    if check_hyblock:
        for item in hyblock_requirements(spec, source):
            if item not in errors:
                errors.append(item)
    return errors


def _target_names(node) -> set[str]:
    names = set()
    if isinstance(node, ast.Name):
        names.add(node.id)
    elif isinstance(node, (ast.Tuple, ast.List)):
        for elt in node.elts:
            names.update(_target_names(elt))
    elif isinstance(node, ast.Starred):
        names.update(_target_names(node.value))
    return names


def _is_pure_const_expr(
    node,
    known_consts: set[str],
    pd_aliases: set[str],
    np_aliases: set[str],
    math_aliases: set[str],
    math_funcs: set[str],
) -> bool:
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, ast.Name):
        return node.id in known_consts
    if isinstance(node, ast.UnaryOp):
        return _is_pure_const_expr(node.operand, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
    if isinstance(node, ast.BinOp):
        return _is_pure_const_expr(node.left, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) and _is_pure_const_expr(node.right, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
    if isinstance(node, ast.BoolOp):
        return all(_is_pure_const_expr(v, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for v in node.values)
    if isinstance(node, ast.Compare):
        return _is_pure_const_expr(node.left, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) and all(
            _is_pure_const_expr(c, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for c in node.comparators
        )
    if isinstance(node, ast.IfExp):
        return (
            _is_pure_const_expr(node.test, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
            and _is_pure_const_expr(node.body, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
            and _is_pure_const_expr(node.orelse, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
        )
    if isinstance(node, (ast.Tuple, ast.List)):
        return all(_is_pure_const_expr(elt, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for elt in node.elts)
    if isinstance(node, ast.Dict):
        return all(
            (k is not None and _is_pure_const_expr(k, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs))
            and _is_pure_const_expr(v, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
            for k, v in zip(node.keys, node.values)
        )
    if isinstance(node, ast.Subscript):
        return _is_pure_const_expr(node.value, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) and _is_pure_const_expr(node.slice, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
    if isinstance(node, ast.Slice):
        return all(
            part is None or _is_pure_const_expr(part, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
            for part in (node.lower, node.upper, node.step)
        )
    if isinstance(node, (ast.ListComp, ast.GeneratorExp)):
        scope = set(known_consts)
        for gen in node.generators:
            if gen.is_async or not _is_pure_const_expr(gen.iter, scope, pd_aliases, np_aliases, math_aliases, math_funcs):
                return False
            scope.update(_target_names(gen.target))
            if any(not _is_pure_const_expr(cond, scope, pd_aliases, np_aliases, math_aliases, math_funcs) for cond in gen.ifs):
                return False
        return _is_pure_const_expr(node.elt, scope, pd_aliases, np_aliases, math_aliases, math_funcs)
    if isinstance(node, ast.DictComp):
        scope = set(known_consts)
        for gen in node.generators:
            if gen.is_async or not _is_pure_const_expr(gen.iter, scope, pd_aliases, np_aliases, math_aliases, math_funcs):
                return False
            scope.update(_target_names(gen.target))
            if any(not _is_pure_const_expr(cond, scope, pd_aliases, np_aliases, math_aliases, math_funcs) for cond in gen.ifs):
                return False
        return _is_pure_const_expr(node.key, scope, pd_aliases, np_aliases, math_aliases, math_funcs) and _is_pure_const_expr(node.value, scope, pd_aliases, np_aliases, math_aliases, math_funcs)
    if isinstance(node, ast.Attribute):
        if node.attr == "value" and isinstance(node.value, ast.Call):
            return _is_pure_const_expr(node.value, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
        if isinstance(node.value, ast.Name) and node.value.id in (np_aliases | math_aliases) and node.attr in P4A_PURE_MATH_CONSTS:
            return True
        return False
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "frozenset" and len(node.args) == 1 and not node.keywords:
            arg = node.args[0]
            if isinstance(arg, ast.Set):
                return all(_is_pure_const_expr(elt, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for elt in arg.elts)
            return _is_pure_const_expr(arg, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs)
        if isinstance(node.func, ast.Name) and node.func.id in (P4A_PURE_TOP_CALLS | math_funcs):
            return (
                all(_is_pure_const_expr(arg, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for arg in node.args)
                and all(_is_pure_const_expr(kw.value, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for kw in node.keywords)
            )
        if (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in (np_aliases | math_aliases)
            and node.func.attr in P4A_PURE_MATH_FUNCS
        ):
            return (
                all(_is_pure_const_expr(arg, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for arg in node.args)
                and all(_is_pure_const_expr(kw.value, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for kw in node.keywords)
            )
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "Timestamp"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in pd_aliases
            and (node.args or node.keywords)
        ):
            return (
                all(_is_pure_const_expr(arg, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for arg in node.args)
                and all(_is_pure_const_expr(kw.value, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs) for kw in node.keywords)
            )
    return False


def _root_name(node) -> str | None:
    while isinstance(node, (ast.Subscript, ast.Attribute)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _is_set_expr(node, set_vars: set[str]) -> bool:
    if isinstance(node, (ast.Set, ast.SetComp)):
        return True
    if isinstance(node, ast.Name) and node.id in set_vars:
        return True
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "set":
        return True
    return False


def _check_function_determinism(fn: ast.FunctionDef, top_level_vars: set[str], reasons: list[str]) -> None:
    defaults = [*fn.args.defaults, *(d for d in fn.args.kw_defaults if d is not None)]
    for default in defaults:
        if isinstance(default, (ast.List, ast.Dict, ast.Set, ast.Call)):
            reasons.append(f"line {fn.lineno}: Mutable default argument is not P4A-eligible")
    local_assigned = {
        *(arg.arg for arg in fn.args.posonlyargs),
        *(arg.arg for arg in fn.args.args),
        *(arg.arg for arg in fn.args.kwonlyargs),
    }
    if fn.args.vararg:
        local_assigned.add(fn.args.vararg.arg)
    if fn.args.kwarg:
        local_assigned.add(fn.args.kwarg.arg)
    set_vars = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    local_assigned.add(target.id)
                    if _is_set_expr(node.value, set_vars):
                        set_vars.add(target.id)
                else:
                    local_assigned.update(_target_names(target))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            local_assigned.add(node.target.id)
            if node.value is not None and _is_set_expr(node.value, set_vars):
                set_vars.add(node.target.id)
    unshadowed_globals = top_level_vars - local_assigned
    for node in ast.walk(fn):
        if isinstance(node, ast.Global):
            reasons.append(f"line {node.lineno}: Global statement is not P4A-eligible")
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, (ast.Subscript, ast.Attribute)):
                    root = _root_name(target)
                    if root in unshadowed_globals:
                        reasons.append(f"line {node.lineno}: Mutation of module global {root} is not P4A-eligible")
        elif isinstance(node, ast.AugAssign):
            root = _root_name(node.target)
            if root in unshadowed_globals:
                reasons.append(f"line {node.lineno}: Mutation of module global {root} is not P4A-eligible")
        elif isinstance(node, ast.Delete):
            for target in node.targets:
                root = _root_name(target)
                if root in unshadowed_globals:
                    reasons.append(f"line {node.lineno}: Deletion on module global {root} is not P4A-eligible")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and node.func.attr in P4A_MUTATING_METHODS:
                root = _root_name(node.func.value)
                if root in unshadowed_globals:
                    reasons.append(f"line {node.lineno}: Mutating method on module global {root} is not P4A-eligible")
                if node.func.attr == "pop" and _is_set_expr(node.func.value, set_vars):
                    reasons.append(f"line {node.lineno}: Order-dependent set.pop() is not P4A-eligible")
            if isinstance(node.func, ast.Name) and node.func.id in {"list", "tuple", "iter"}:
                if node.args and _is_set_expr(node.args[0], set_vars):
                    reasons.append(f"line {node.lineno}: Order-dependent set conversion is not P4A-eligible")
        elif isinstance(node, ast.For):
            if _is_set_expr(node.iter, set_vars):
                reasons.append(f"line {node.lineno}: Direct iteration over unordered set is not P4A-eligible")
        elif isinstance(node, (ast.ListComp, ast.DictComp, ast.GeneratorExp, ast.SetComp)):
            for gen in node.generators:
                if _is_set_expr(gen.iter, set_vars):
                    reasons.append(f"line {node.lineno}: Comprehension over unordered set is not P4A-eligible")


def p4a_eligibility(root: Path, spec: Spec, source: str, *, historical: bool | None = None) -> tuple[bool, list[str]]:
    preflight_errors = preflight_source(root, spec, source, historical=historical)
    if preflight_errors:
        return False, preflight_errors
    reasons = static_import_check(source, allowed=P4A_SAFE_IMPORTS)
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        return False, [f"line {error.lineno}: {error.msg}"]
    pd_aliases = {"pandas"}
    np_aliases = {"numpy"}
    math_aliases = {"math"}
    math_funcs = set()
    known_consts = set()
    top_level_vars = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name
                if alias.name == "pandas":
                    pd_aliases.add(bound)
                elif alias.name == "numpy":
                    np_aliases.add(bound)
                elif alias.name == "math":
                    math_aliases.add(bound)
                if "random" in alias.name.split("."):
                    reasons.append(f"line {node.lineno}: Random import is not P4A-eligible")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if "random" in module.split(".") or any(alias.name == "random" for alias in node.names):
                reasons.append(f"line {node.lineno}: Random import is not P4A-eligible")
            if module in {"math", "numpy"}:
                for alias in node.names:
                    bound = alias.asname or alias.name
                    if alias.name in P4A_PURE_MATH_FUNCS:
                        math_funcs.add(bound)
                    elif alias.name in P4A_PURE_MATH_CONSTS:
                        known_consts.add(bound)
        elif isinstance(node, ast.FunctionDef):
            continue
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            continue
        elif isinstance(node, ast.Assign):
            if not all(isinstance(target, ast.Name) for target in node.targets):
                reasons.append(f"line {node.lineno}: Complex module-level assignment is not P4A-eligible")
                continue
            if not _is_pure_const_expr(node.value, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs):
                reasons.append(f"line {node.lineno}: Non-constant module-level expression is not P4A-eligible")
                continue
            for target in node.targets:
                known_consts.add(target.id)
                top_level_vars.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.value is not None and not _is_pure_const_expr(node.value, known_consts, pd_aliases, np_aliases, math_aliases, math_funcs):
                reasons.append(f"line {node.lineno}: Non-constant module-level expression is not P4A-eligible")
                continue
            known_consts.add(node.target.id)
            top_level_vars.add(node.target.id)
        else:
            reasons.append(f"line {node.lineno}: Unsupported module-level statement for P4A: {type(node).__name__}")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in P4A_FORBIDDEN_ATTRS:
            reasons.append(f"line {node.lineno}: Non-deterministic attribute is not P4A-eligible: .{node.attr}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in P4A_FORBIDDEN_CALL_NAMES:
            reasons.append(f"line {node.lineno}: Non-deterministic call is not P4A-eligible: {node.func.id}")
        elif isinstance(node, ast.Name) and node.id in P4A_FORBIDDEN_BARE_NAMES:
            reasons.append(f"line {node.lineno}: Non-deterministic identifier is not P4A-eligible: {node.id}")
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            _check_function_determinism(node, top_level_vars, reasons)
    return len(reasons) == 0, reasons
