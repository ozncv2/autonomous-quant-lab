#!/usr/bin/env python3
"""Focused evidence for the proposed RNG ban, using actual repository validators.

This probe does not edit runtime sources. It removes ``numpy.random`` from the
in-memory SAFE_IMPORTS set to represent that one proposed policy change. A
separate AST screen rejects all direct random names/attributes/imports, rather
than claiming the current static_check already does so. Source generation is
extended; none of the repository validator functions is replaced.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

CASES = {
    "deterministic_control": ("", "    return out\n"),
    "numpy_random_via_root_import": (
        "SIGN = float(np.random.choice([-1.0, 1.0]))\n",
        "    return out * SIGN\n",
    ),
    "pandas_sample_constant": (
        "SIGN = float(pd.Series([-1.0, 1.0]).sample(n=1).iloc[0])\n",
        "    return out * SIGN\n",
    ),
    "pandas_sample_branch": (
        "USE_FUTURE = bool(pd.Series([0, 1]).sample(n=1).iloc[0])\n",
        "    if USE_FUTURE:\n        return out * ctx.close / ctx.close.to_numpy().max()\n    return out\n",
    ),
}


def direct_rng_screen(source):
    errors = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Attribute) and node.attr == "random":
            errors.append("explicit random attribute")
        if isinstance(node, ast.Name) and node.id == "random":
            errors.append("explicit random name")
        if isinstance(node, ast.Import):
            if any("random" in x.name.split(".") for x in node.names):
                errors.append("explicit random import")
        if isinstance(node, ast.ImportFrom):
            if "random" in (node.module or "").split(".") or any(x.name == "random" for x in node.names):
                errors.append("explicit random from-import")
    return errors


def child(repo, case, seed):
    sys.path.insert(0, str(repo))
    reference = repo / "docs/validation/analysis_speed_plan/compute_proof.py"
    spec = importlib.util.spec_from_file_location("reference_compute_proof", reference)
    proof = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(proof)
    proof.CASES = CASES
    original_source = proof.source_for
    proof.source_for = lambda name: "import pandas as pd\n" + original_source(name)
    from lab.native import worker
    worker.SAFE_IMPORTS = worker.SAFE_IMPORTS - {"numpy.random"}
    source = proof.source_for(case)
    result = proof.child(repo, case, seed)
    result.update({
        "numpy_random_removed_from_safe_imports": "numpy.random" not in worker.SAFE_IMPORTS,
        "additional_direct_rng_screen_errors": direct_rng_screen(source),
        "strategy_source": source,
        "reference_proof_sha256": hashlib.sha256(reference.read_bytes()).hexdigest(),
    })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--child", choices=CASES)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    if args.child:
        print(json.dumps(child(args.repo.resolve(), args.child, args.seed)))
        return
    probes = []
    for case in CASES:
        for seed in (0, 1):
            result = subprocess.run([
                sys.executable, str(Path(__file__).resolve()),
                "--repo", str(args.repo.resolve()), "--child", case, "--seed", str(seed),
            ], capture_output=True, text=True, timeout=60, check=True)
            probes.append(json.loads(result.stdout))
    grouped = {c: [p for p in probes if p["case"] == c] for c in CASES}
    roots = grouped["numpy_random_via_root_import"]
    samples = grouped["pandas_sample_constant"]
    branches = grouped["pandas_sample_branch"]
    assertions = {
        "deterministic_control_passes_and_matches": (
            all(p["all_tested_checks_pass"] for p in grouped["deterministic_control"])
            and len({p["weights_sha256"] for p in grouped["deterministic_control"]}) == 1
        ),
        "removing_safe_import_entry_does_not_block_np_random": (
            all(p["all_tested_checks_pass"] and p["additional_direct_rng_screen_errors"] for p in roots)
            and len({p["weights_sha256"] for p in roots}) == 2
        ),
        "explicit_rng_ban_misses_pandas_sample": (
            all(p["all_tested_checks_pass"] and not p["additional_direct_rng_screen_errors"] for p in samples)
            and len({p["weights_sha256"] for p in samples}) == 2
        ),
        "same_source_can_pass_then_fail_without_explicit_random_reference": (
            len({p["source_sha256"] for p in branches}) == 1
            and all(not p["additional_direct_rng_screen_errors"] for p in branches)
            and sum(p["all_tested_checks_pass"] for p in branches) == 1
            and any(all(len(v) == 5 and all("weights differ" in s for s in v)
                        for v in p["truncation_errors"].values()) for p in branches)
        ),
    }
    result = {
        "scope": "Synthetic contexts, real validators, two fresh processes per case; not a native/full-backtest acceptance test.",
        "policy_emulation": "Only the in-memory SAFE_IMPORTS set is narrowed. The additional explicit-RNG AST screen is reported separately. No validator is mocked.",
        "assertions": assertions, "all_assertions_pass": all(assertions.values()), "probes": probes,
    }
    if args.output:
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_assertions_pass": result["all_assertions_pass"], "assertions": assertions}, indent=2))
    if not result["all_assertions_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
