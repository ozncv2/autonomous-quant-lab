from dataclasses import replace
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import pytest

from lab.harness.leak import static_check, truncation_check
from lab.harness.runner import _import_strategy


TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "strategy.example.py"
CLEAN = 'import numpy as np\nimport pandas as pd\nTIMEFRAME = "1h"\ndef target_weights(ctx, params):\n    return ctx.close * 0\n'


@pytest.mark.parametrize("pattern", [
    "import os", "from pathlib import Path", "from lab.data.load import load", "from . import api",
    "open('x')", "exec('x')", "eval('x')", "compile('x', '', 'exec')", "__import__('os')",
    "globals()", "locals()", "input()", "breakpoint()",
    "x.shift(-1)", "x.shift(periods=-2)", "x.rolling(5, center=True)",
    "x.bfill()", "x.backfill", "x.fillna(method='bfill')", "x.fillna(method='backfill')",
    "x.iloc[-1]", "x.iat[-2]", "x.iloc[-1, 0]", "x.iloc[0, -1]",
    "np.roll(x, -1)", "numpy.roll(x, shift=-1)",
    "from numpy import roll as r\nr(x, -1)", "import numpy as n\nn.roll(x, -1)",
    "pd.read_parquet(x)", "pd.read_csv(x)", "np.load(x)", "np.loadtxt(x)", "np.genfromtxt(x)",
    "np.fromfile(x)", "np.memmap(x)", "np.save(x)", "np.savez(x)", "np.savetxt(x)",
    "x.to_csv(p)", "x.to_parquet(p)", "x.to_pickle(p)", "x.to_hdf(p)", "x.to_feather(p)",
    "x.to_excel(p)", "x.to_sql(p)", "x.to_json(p)",
    "from numpy import load as read_array", "reader = pd.read_csv",
])
def test_static_forbidden_patterns_have_line_numbers(pattern):
    errors = static_check(CLEAN + pattern + "\n")
    assert errors and all(message.startswith("line ") for message in errors)


@pytest.mark.parametrize("source", [
    "def target_weights(ctx, params): pass", 'TIMEFRAME = "3h"',
    CLEAN.replace('TIMEFRAME = "1h"', "TIMEFRAME = 1"),
    CLEAN.replace('TIMEFRAME = "1h"', 'TIMEFRAME = str("1h")'),
    CLEAN + 'DATASETS = ["klines_1m"]', CLEAN + 'DATASETS = "funding"',
    CLEAN + 'SYMBOLS = "BTCUSDT"', CLEAN + "SYMBOLS = [1]",
    CLEAN.replace("ctx, params", "ctx"), CLEAN.replace("ctx, params", "ctx, params, extra"),
    CLEAN.replace("ctx, params", "ctx, params, *args"),
    CLEAN.replace("def target_weights", "async def target_weights"), "def broken(",
])
def test_static_contract_definitions(source):
    assert static_check(source)


def test_template_and_past_only_operations_pass_static():
    assert static_check(TEMPLATE.read_text(encoding="utf-8")) == []
    assert static_check(CLEAN + "x.shift(1)\nx.iloc[:-1]\nx.fillna(0)\n") == []
    assert static_check(CLEAN, timeframes=["5m"])


def test_static_hyblock_dataset_names():
    assert static_check(CLEAN + 'DATASETS = ["hb_liquidation", "hb_liquidation@binance_perp_stable"]\n') == []
    for entry in ("foo", "foo@bybit", "hb_liquidation@", "metrics_5m@binance", "hb_liquidation@a@b"):
        assert any("Invalid DATASETS" in error for error in static_check(CLEAN + f'DATASETS = ["{entry}"]\n'))


def module(source):
    strategy = ModuleType("test_strategy")
    exec(source, strategy.__dict__)
    return strategy


@pytest.mark.parametrize("expression", [
    "pd.DataFrame(np.roll(ctx.close.to_numpy(), shift, axis=0), index=ctx.index, columns=ctx.symbols)",
    "ctx.close / ctx.close.max()", "ctx.close / ctx.close.mean()",
])
def test_truncation_detects_hidden_oracle_and_full_series_statistics(bars_factory, expression):
    ctx = bars_factory(np.arange(100, 200)).ctx
    source = ('import numpy as np\nimport pandas as pd\nTIMEFRAME="1h"\n'
              'def target_weights(ctx, params):\n    shift = -1\n    return ' + expression)
    assert static_check(source) == []
    errors = truncation_check(module(source), ctx, {}, [0.2, 0.5, 0.8])
    assert len(errors) == 3
    assert all("q=" in error and "symbol=BTCUSDT" in error and "+00:00" in error for error in errors)


def test_truncation_passes_moving_average_and_example(bars_factory):
    ctx = bars_factory(np.arange(100, 200)).ctx
    source = ('TIMEFRAME="1h"\ndef target_weights(ctx, params):\n'
              '    return (ctx.close > ctx.close.rolling(5).mean()).astype(float) * 0.1')
    assert truncation_check(module(source), ctx, {}, [0.2, 0.5, 0.8]) == []
    ctx = replace(ctx, _funding_rate=pd.DataFrame(0.001, index=ctx.index, columns=ctx.symbols))
    strategy = _import_strategy(TEMPLATE)
    try:
        assert truncation_check(strategy, ctx, {"threshold": 0.0001, "leverage_per_symbol": 0.1}, [0.2, 0.8]) == []
    finally:
        import sys

        sys.modules.pop(strategy.__name__, None)


def test_truncation_exceptions_are_violations_and_frames_are_isolated(bars_factory):
    ctx = bars_factory(np.arange(100, 200)).ctx
    source = ('TIMEFRAME="1h"\ndef target_weights(ctx, params):\n'
              '    if len(ctx.index) < 80: raise ValueError("too short")\n'
              '    ctx.close.iloc[0, 0] = -100\n    return ctx.close * 0')
    errors = truncation_check(module(source), ctx, {}, [0.2, 0.5])
    assert len(errors) == 2 and all("ValueError" in error for error in errors)
    assert ctx.close.iloc[0, 0] == 100


@pytest.mark.parametrize(("return_value", "leaks"), [
    ('on_bars(ctx, rows, "long_liquidation").fillna(0) / 1000', False),
    ("ctx.close * 0 + rows.available_ts.max() / 1_000_000_000", True),
    ("ctx.close * 0 + rows.iloc[len(rows) // 2].long_liquidation / 1000", True),
])
def test_hyblock_truncation_detects_future_rows_and_preserves_on_bars(bars_factory, return_value, leaks):
    ctx = bars_factory(np.arange(100)).ctx
    rows = pd.DataFrame({"symbol": "BTCUSDT", "available_ts": ctx.bar_close_ts.to_numpy(),
                         "long_liquidation": np.arange(100, dtype=float)})
    ctx = replace(ctx, _hyblock={"hb_liquidation": rows})
    source = ('from lab.harness.api import on_bars\nTIMEFRAME = "1h"\n'
              'DATASETS = ["hb_liquidation@binance_perp_stable"]\n'
              'def target_weights(ctx, params):\n    rows = ctx.hyblock("hb_liquidation")\n'
              f'    return {return_value}\n')
    assert static_check(source) == []
    findings = truncation_check(module(source), ctx, {}, [0.2, 0.5, 0.8])
    assert bool(findings) == leaks
    if leaks:
        assert len(findings) == 3 and all("weights differ" in finding for finding in findings)
