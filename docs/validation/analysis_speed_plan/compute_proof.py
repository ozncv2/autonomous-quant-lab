#!/usr/bin/env python3
"""Synthetic evidence for the speed plan; never executes a market backtest.

Run with a complete checkout and its dependencies:
  python compute_proof.py --repo /path/to/checkout --output result.json

The probe imports the repository's actual validators without replacing them.
It runs each controlled RNG state in a fresh process. The fixed seeds belong to
the test harness, not to the generated strategy contract. No ledger, candidate,
holdout or research file is written. A passing probe is a counterexample to a
universal determinism claim, not an approval of a proposed optimization.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import sys


CASES = {
    "deterministic_causal": ("", "    return out\n"),
    "random_constant_at_import": (
        "SIGN = float(np.random.choice([-1.0, 1.0]))\n",
        "    return out * SIGN\n",
    ),
    "random_branch_at_import": (
        "USE_FUTURE = bool(np.random.randint(0, 2))\n",
        "    if USE_FUTURE:\n        return out * ctx.close / ctx.close.to_numpy().max()\n    return out\n",
    ),
    "random_each_call": (
        "",
        "    return out * np.random.uniform(0.5, 1.0, size=out.shape)\n",
    ),
}


def source_for(case: str) -> str:
    top, tail = CASES[case]
    return (
        "import numpy as np\n"
        "from lab.harness.api import on_bars\n"
        "TIMEFRAME = '1h'\n"
        "DATASETS = ['hb_liquidation']\n"
        "SYMBOLS = ['BTCUSDT']\n"
        + top
        + "def target_weights(ctx, params):\n"
        "    rows = ctx.hyblock('hb_liquidation')\n"
        "    values = on_bars(ctx, rows, 'long_liquidation', how='sum')\n"
        "    out = np.tanh(values) * params['scale']\n"
        + tail
    )


def versions() -> dict:
    values = {
        "python": platform.python_version(), "platform": platform.platform(),
        "no_site": bool(sys.flags.no_site),
    }
    for name in ("numpy", "pandas", "pydantic", "pyarrow", "pytest"):
        try:
            values[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            values[name] = None
    return values


def child(repo: Path, case: str, seed: int) -> dict:
    sys.path.insert(0, str(repo))
    import numpy as np
    import pandas as pd
    from lab.config import load_system_config
    from lab.data.hyblock_schema import HYBLOCK_ENDPOINTS
    from lab.harness import runner
    from lab.harness.api import StrategyContext
    from lab.harness.leak import static_check, truncation_check
    from lab.native.worker import (
        StrategyGuard, check_hyblock_dependency, hyblock_requirements, preload,
    )
    from lab.schemas import Spec

    # All data are synthetic and entirely inside the existing open research zone.
    count, period_ms = 100, 3_600_000
    start = int(pd.Timestamp("2024-01-01", tz="UTC").timestamp() * 1000)
    index = pd.Index(start + np.arange(count, dtype="int64") * period_ms)
    closes = pd.Series(index.to_numpy() + period_ms - 1, index=index)
    prices = pd.DataFrame(
        np.linspace(100.0, 200.0, count), index=index, columns=["BTCUSDT"],
    )
    frame_fields = (
        "open", "high", "low", "close", "volume", "quote_volume",
        "taker_buy_volume", "taker_buy_quote_volume", "trades", "mark_close",
    )
    hb_spec = HYBLOCK_ENDPOINTS["liquidation"]
    hyblock = pd.DataFrame({
        "ts": index.to_numpy(),
        "available_ts": index.to_numpy() + hb_spec.availability_ms,
        "symbol": ["BTCUSDT"] * count,
        "exchange": ["binance_perp_stable"] * count, "variant": ["1"] * count,
        "long_liquidation": np.linspace(0.2, 1.2, count),
        "short_liquidation": np.zeros(count),
        "long_count": np.ones(count), "short_count": np.zeros(count),
    }).astype({**hb_spec.schema, "symbol": "string"})
    assert all(str(hyblock[name].dtype) == dtype for name, dtype in hb_spec.schema.items())
    assert (hyblock["available_ts"] == hyblock["ts"] + hb_spec.availability_ms).all()
    ctx = StrategyContext(
        symbols=("BTCUSDT",), timeframe="1h", period_ms=period_ms,
        index=index, bar_close_ts=closes,
        **{name: prices.copy() for name in frame_fields},
        _hyblock={"hb_liquidation": hyblock},
    )
    spec = Spec.model_validate({
        "hypothesis_id": "H-9999", "version": 1,
        "created": "2024-01-01T00:00:00Z", "author_model": "synthetic_probe",
        "summary": "Synthetic causal-signal determinism counterexample.",
        "universe": "One synthetic symbol", "symbols": ["BTCUSDT"],
        "timeframe": "1h", "data_inputs": ["hb_liquidation"],
        "signal": "Synthetic available liquidation observations determine causal bounded exposure.",
        "pseudocode": "Aggregate synthetic available observations and scale bounded exposure.",
        "entry_rules": ["Use the synthetic signal"],
        "exit_rules": ["Follow the next synthetic signal"],
        "position_sizing": "Bounded synthetic signal with scale at most 0.1", "leverage": 1.0,
        "parameters": [{"name": "scale", "values": [0.05, 0.1]}],
        "prediction": [{"metric": "unused", "low": 0.0, "high": 1.0}],
        "evidence_protocol": {
            "eligible_variants": ["p01", "p02"], "observation": "exposure_block",
            "block_days": 1, "research_min": 1, "validation_min": 1,
            "holdout_min": 1, "family_alpha": 0.05,
            "rationale": "Synthetic unit-level evidence; no scientific candidate is registered.",
        },
    })
    config = load_system_config(repo)
    cuts = config.harness.leak_cut_fractions
    assert cuts == [0.2, 0.35, 0.5, 0.65, 0.8], cuts
    source = source_for(case)
    static = static_check(source, config.harness.timeframes, root=repo)
    requirements = hyblock_requirements(spec, source)
    preload(source)
    guard = StrategyGuard()
    previous = runner.strategy_scope
    runner.strategy_scope = guard.scope
    np.random.seed(seed)
    strategy = None
    try:
        # _import_strategy compiles the supplied snapshot; this virtual path is
        # not read or written. Every child has fresh Python and module state.
        strategy = runner._import_strategy(repo / "synthetic_speed_plan_probe.py", source)
        variants = runner._variants(spec)
        runtime = {
            name: runner._runtime_check(strategy, ctx, params, spec.leverage)
            for name, params in variants
        }
        dependency = check_hyblock_dependency(repo, spec, strategy, ctx, variants)
        prefixes = {
            name: truncation_check(strategy, ctx, params, cuts)
            for name, params in variants
        }
        weights = strategy.target_weights(ctx.copy(), {"scale": 0.1}).to_numpy()
        return {
            "case": case, "seed": seed,
            "hyblock_fixture_schema": hb_spec.schema,
            "hyblock_fixture_schema_validated": True,
            "environment": versions(),
            "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
            "static_errors": static, "hyblock_requirement_errors": requirements,
            "preload_passed": True, "guarded_import_and_calls_passed": True,
            "runtime_errors": runtime, "hyblock_dependency_errors": dependency,
            "cut_fractions": cuts, "truncation_errors": prefixes,
            "weights_sha256": hashlib.sha256(weights.tobytes()).hexdigest(),
            "first_weight": float(weights[0, 0]),
            "all_tested_checks_pass": not (
                static or requirements or dependency
                or any(runtime.values()) or any(prefixes.values())
            ),
        }
    finally:
        runner.strategy_scope = previous
        if strategy is not None:
            sys.modules.pop(strategy.__name__, None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--reviewed-sha", default="unspecified")
    parser.add_argument("--child", choices=CASES)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.child:
        print(json.dumps(child(repo, args.child, args.seed), sort_keys=True))
        return
    probes = []
    for case in CASES:
        for seed in (0, 1):
            run = subprocess.run(
                [sys.executable, *(["-S"] if sys.flags.no_site else []),
                 str(Path(__file__).resolve()), "--repo", str(repo),
                 "--child", case, "--seed", str(seed)],
                text=True, capture_output=True, timeout=60,
            )
            if run.returncode:
                raise RuntimeError(f"Probe {case}, seed {seed} failed: {run.stderr}")
            probes.append(json.loads(run.stdout))
    by_case = {case: [p for p in probes if p["case"] == case] for case in CASES}
    causal = by_case["deterministic_causal"]
    constant = by_case["random_constant_at_import"]
    branch = by_case["random_branch_at_import"]
    each = by_case["random_each_call"]
    assert all(pair[0]["source_sha256"] == pair[1]["source_sha256"] for pair in by_case.values())
    assert all(p["hyblock_fixture_schema_validated"] for p in probes)

    def all_five_cuts_reject(probe: dict) -> bool:
        errors = probe["truncation_errors"]
        return set(errors) == {"p01", "p02"} and all(
            len(messages) == len(probe["cut_fractions"]) == 5
            and all("weights differ" in message for message in messages)
            for messages in errors.values()
        )

    assertions = {
        "deterministic_control_passes_and_matches": (
            all(p["all_tested_checks_pass"] for p in causal)
            and causal[0]["weights_sha256"] == causal[1]["weights_sha256"]
        ),
        "prefix_checks_do_not_prove_cross_process_determinism": (
            all(p["all_tested_checks_pass"] for p in constant)
            and constant[0]["weights_sha256"] != constant[1]["weights_sha256"]
        ),
        "same_source_can_pass_then_fail_independent_checks": (
            branch[0]["source_sha256"] == branch[1]["source_sha256"]
            and branch[0]["all_tested_checks_pass"]
            and not branch[1]["all_tested_checks_pass"]
            and all_five_cuts_reject(branch[1])
        ),
        "per_call_rng_positive_control_is_detected": all(
            not p["all_tested_checks_pass"] and all_five_cuts_reject(p) for p in each
        ),
    }
    source_files = (
        "lab/harness/leak.py", "lab/harness/api.py", "lab/harness/runner.py",
        "lab/native/worker.py", "lab/harness/simulate.py", "config/system.toml",
    )
    result = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "reviewed_git_sha": args.reviewed_sha,
        "environment": versions(),
        "source_sha256": {name: hashlib.sha256((repo / name).read_bytes()).hexdigest() for name in source_files},
        "scope": "Actual repository validators on synthetic contexts, in sequential fresh processes.",
        "limitations": [
            "Not a VM/native App acceptance test and not a speed benchmark.",
            "No full _checks data loader, candidate freeze, simulation, ledger or holdout run.",
            "This proves the listed counterexamples, not universal equivalence of any new implementation.",
        ],
        "assertions": assertions, "all_assertions_pass": all(assertions.values()),
        "probes": probes,
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_assertions_pass": result["all_assertions_pass"], "assertions": assertions}, indent=2))
    if not result["all_assertions_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
