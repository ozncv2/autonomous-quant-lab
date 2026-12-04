from dataclasses import replace
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pandas as pd
import pytest

from lab.harness.api import on_bars
from lab.harness.leak import static_check
from lab.native.worker import check_hyblock_dependency, hyblock_requirements
from lab.schemas import EvidenceProtocol
from lab.store import FileLock, read_json
from test_harness_runner import implemented, ZERO


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("root,output", [
    ("G:/private", "H:/native/result.json"),
    ("H:/native", "G:/private/result.json"),
    ("H:/native", "\\\\?\\G:\\private\\result.json"),
    ("H:/native", "file:///G:/private/result.json"),
])
def test_worker_rejects_forbidden_arguments_before_filesystem_access(root, output, monkeypatch, capsys):
    from lab.native import worker

    def forbidden(*args, **kwargs):
        raise AssertionError("Worker touched the filesystem before validating its paths")

    for name in ("resolve", "exists", "stat", "lstat", "open"):
        monkeypatch.setattr(Path, name, forbidden)
    monkeypatch.setattr(worker, "FileLock", forbidden)
    result = worker.main(["--root", root, "--output", output, "--action", "leakcheck", "--hid", "H-0001"])
    assert result == 4
    assert "G:" in capsys.readouterr().err


def test_worker_rejects_indirect_output_before_creating_lock(tmp_path, monkeypatch, capsys):
    from lab.native import worker

    link = tmp_path / "operation"
    link.symlink_to("G:/private", target_is_directory=True)
    def forbidden(*args, **kwargs):
        raise AssertionError("Worker created a lock before checking the output path")

    monkeypatch.setattr(worker, "FileLock", forbidden)
    result = worker.main(["--root", str(tmp_path), "--output", str(link / "result.json"),
                          "--action", "leakcheck", "--hid", "H-0001"])
    assert result == 4
    assert "symlinks or junctions" in capsys.readouterr().err


def test_worker_output_cannot_escape_b_checkout(tmp_path, monkeypatch, capsys):
    from lab.native import worker

    output = tmp_path.parent / "other-system/result.json"
    def forbidden(*args, **kwargs):
        raise AssertionError("Worker attempted to lock another system's output")

    monkeypatch.setattr(worker, "FileLock", forbidden)
    result = worker.main(["--root", str(tmp_path), "--output", str(output),
                          "--action", "leakcheck", "--hid", "H-0001"])
    assert result == 4
    assert "inside the B checkout" in capsys.readouterr().err


def invoke(root, hid, output, action="leakcheck"):
    return subprocess.run([sys.executable, "-m", "lab.native.worker", "--root", str(root),
                           "--action", action, "--hid", hid, "--output", str(output)],
                          cwd=ROOT, capture_output=True, text=True, timeout=90)


def test_real_worker_leakcheck_publishes_receipt_and_cached_result(harness_root, draft, spec):
    hid = implemented(harness_root, draft, spec, ZERO)
    output = harness_root / "operation" / "result.json"
    result = invoke(harness_root, hid, output)
    assert result.returncode == 0, result.stderr
    saved = read_json(output)
    assert saved["ok"] and saved["action"] == "leakcheck"
    assert saved["violations"] == {"static": [], "runtime": [], "truncation": []}
    receipt = read_json(output.with_name("worker_started.json"))
    assert receipt["pid"] > 0 and receipt["started"] is not None
    phase = read_json(output.with_name("worker_phase.json"))
    assert phase["phase"] == "harness" and phase["action"] == "leakcheck" and phase["hid"] == hid
    assert phase["call_count"] >= 2
    before, started = output.read_bytes(), output.with_name("worker_started.json").read_bytes()
    assert invoke(harness_root, hid, output).returncode == 0
    assert output.read_bytes() == before and output.with_name("worker_started.json").read_bytes() == started


def test_duplicate_worker_does_not_overwrite_live_operation(harness_root, draft, spec):
    hid = implemented(harness_root, draft, spec, ZERO)
    output = harness_root / "operation" / "result.json"
    with FileLock(output.parent / "worker.lock", stale_seconds=315360000, timeout=0):
        assert invoke(harness_root, hid, output).returncode == 3
        assert not output.exists() and not output.with_name("worker_started.json").exists()


@pytest.mark.parametrize("phase", ["import", "weights"])
def test_guard_blocks_indirect_file_io_during_strategy_execution(harness_root, draft, spec, phase):
    target = harness_root / "should-not-exist.txt"
    operation = f'pd.io.common.get_handle({str(target)!r}, "w")'
    prefix = 'import pandas as pd\nTIMEFRAME="1h"\n'
    source = (prefix + operation + '\ndef target_weights(ctx, params):\n    return ctx.close * 0\n'
              if phase == "import" else prefix + 'def target_weights(ctx, params):\n    '
              + operation + '\n    return ctx.close * 0\n')
    assert not static_check(source)
    hid = implemented(harness_root, draft, spec, source)
    output = harness_root / "operation" / "result.json"
    result = invoke(harness_root, hid, output)
    assert result.returncode != 0 and not target.exists()
    saved = read_json(output)
    assert not saved["ok"]
    assert "blocked" in str(saved)


def test_strategy_prints_do_not_enter_worker_log(harness_root, draft, spec):
    source = ('print("PRIVATE_STRATEGY_MARKER")\nTIMEFRAME="1h"\n'
              'def target_weights(ctx, params):\n    print("PRIVATE_STRATEGY_MARKER")\n    return ctx.close * 0\n')
    hid = implemented(harness_root, draft, spec, source)
    output = harness_root / "operation" / "result.json"
    result = invoke(harness_root, hid, output)
    assert result.returncode == 0
    assert "PRIVATE_STRATEGY_MARKER" not in output.read_text()


def test_scope_guard_allows_trusted_io_and_denies_network_and_processes(tmp_path):
    source = '''import pathlib, socket, subprocess
from lab.native.worker import StrategyGuard
guard = StrategyGuard()
path = pathlib.Path(%r)
path.write_text("trusted")
blocked = 0
for action in (lambda: path.read_text(), lambda: socket.socket(), lambda: subprocess.run(["true"])):
    try:
        with guard.scope():
            action()
    except PermissionError:
        blocked += 1
assert blocked == 3 and path.read_text() == "trusted"
''' % str(tmp_path / "trusted.txt")
    result = subprocess.run([sys.executable, "-c", source], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_scope_guard_records_strategy_execution_phase_and_baseline_rss(tmp_path):
    phase_file = tmp_path / "worker_phase.json"
    source = '''import json, pathlib, sys
from lab.native.worker import StrategyGuard
phase_path = pathlib.Path(%r)
guard = StrategyGuard(phase_path=phase_path, action="leakcheck", hid="H-0053")
seen_inside = None
with guard.scope():
    # Inside scope, strategy cannot open files, so verify audit hook still blocks open().
    try:
        phase_path.read_text()
    except PermissionError:
        seen_inside = "blocked"
assert seen_inside == "blocked"
after = json.loads(phase_path.read_text())
assert after["phase"] == "harness" and after["call_count"] == 1
''' % str(phase_file)
    result = subprocess.run([sys.executable, "-c", source], cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    # Also verify directly outside the audit hook that _rss_memory_bytes returns non-negative bytes on Linux.
    from lab.native.worker import _rss_memory_bytes
    mem = _rss_memory_bytes()
    if sys.platform == "linux":
        assert isinstance(mem["rss_anon_bytes"], int) and mem["rss_anon_bytes"] > 0
        assert isinstance(mem["rss_bytes"], int) and mem["rss_bytes"] > 0


def test_static_checker_rejects_dunder_and_reflective_escape():
    for expression in ('ctx.__class__', 'getattr(ctx, "__class__")', 'pd.io.common.os'):
        source = f'import pandas as pd\nTIMEFRAME="1h"\ndef target_weights(ctx, params):\n    value={expression}\n    return ctx.close * 0\n'
        assert static_check(source)


def test_hyblock_dummy_read_fails_but_signal_dependency_passes(data_root, spec, bars_factory):
    from lab.data.load import zone_range

    start = zone_range(data_root, "research")[0]
    bars = bars_factory([100, 101, 102, 103], start=start)
    raw = pd.DataFrame({"ts": bars.ctx.index, "available_ts": bars.ctx.bar_close_ts,
                        "symbol": "BTCUSDT", "amount": [1.0, 3.0, 2.0, 4.0]})
    ctx = replace(bars.ctx, _hyblock={"hb_liquidation": raw})
    evidence = EvidenceProtocol(eligible_variants=["p01"], observation="episode", block_days=1,
                                research_min=1, validation_min=1, holdout_min=1, family_alpha=0.05,
                                rationale="Synthetic causal dependence verification.")
    spec = spec.model_copy(update={"data_inputs": ["hb_liquidation"], "evidence_protocol": evidence})

    def dummy(context, params):
        context.hyblock("hb_liquidation")
        return context.close * 0.0 + 0.1

    def dependent(context, params):
        values = on_bars(context, context.hyblock("hb_liquidation"), "amount")
        return (values > 2).astype(float) * 0.1

    assert check_hyblock_dependency(data_root, spec, SimpleNamespace(target_weights=dummy), ctx, [("p01", {})])
    assert not check_hyblock_dependency(data_root, spec, SimpleNamespace(target_weights=dependent), ctx, [("p01", {})])
    assert hyblock_requirements(spec, ZERO)


def test_native_worker_accepts_real_hyblock_numerical_flow(harness_root, native_root, write_month, draft, spec):
    from lab.data.convert import SCHEMAS
    from lab.data.load import zone_range

    root = harness_root
    config = root / "config" / "data.toml"
    config.write_text(config.read_text() + '\n[hyblock]\ncoins = { BTC = "BTCUSDT", ETH = "ETHUSDT" }\n')
    start = zone_range(root, "research")[0]
    times = [start + index * 3600000 for index in range(8)]
    frame = pd.DataFrame({
        "ts": times, "available_ts": [value + 60000 for value in times],
        "exchange": "fixture", "variant": "all", "long_liquidation": [1, 3, 2, 4, 1, 3, 2, 4],
        "short_liquidation": 0.0, "long_count": 1.0, "short_count": 0.0,
    }).astype(SCHEMAS["hb_liquidation"])
    write_month("hb_liquidation", "BTCUSDT", "2026-04", frame)
    evidence = EvidenceProtocol(eligible_variants=["p01"], observation="episode", block_days=1,
                                research_min=1, validation_min=1, holdout_min=1, family_alpha=0.05,
                                rationale="Synthetic archived Hyblock dependency.")
    spec = spec.model_copy(update={"data_inputs": ["hb_liquidation"], "evidence_protocol": evidence, "leverage": 1.0})
    source = ('from lab.harness.api import on_bars\nTIMEFRAME="1h"\nDATASETS=["hb_liquidation"]\n'
              'def target_weights(ctx, params):\n'
              '    values=on_bars(ctx,ctx.hyblock("hb_liquidation"),"long_liquidation")\n'
              '    return (values.fillna(0)>2).astype(float)*0.1\n')
    hid = implemented(root, draft, spec, source)
    output = root / "operation" / "result.json"
    completed = invoke(root, hid, output)
    assert completed.returncode == 0, read_json(output)
    assert read_json(output)["ok"]
