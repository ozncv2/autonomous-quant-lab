from datetime import UTC, datetime, timedelta
from pathlib import Path
from shutil import copytree
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from lab.config import load_data_config, load_system_config
from lab.context import build_context
from lab.data.convert import SCHEMAS, midnight_ms, month_starts, write_parquet
from lab.data.load import zone_range
from lab.data.manifest import ManifestEntry, append_entry, read_latest
from lab.harness import runner
from lab.harness.holdout import run_holdout
from lab.orchestrator import run_cycle
from lab.paths import paths_for
from lab.records import audit, decide
from lab.registry import add_spec, load_card, load_graveyard, register_hypothesis, transition
from lab.schemas import EvidenceProtocol, ImplementationNote, Parameter
from lab.store import atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow
from test_orchestrator import agent_result


ROOT = Path(__file__).resolve().parents[1]
HID = "H-0001"
SYMBOL = "BTCUSDT"
STRATEGY = '''import pandas as pd

TIMEFRAME = "1h"

def target_weights(ctx, params):
    active = pd.Series(ctx.index // ctx.period_ms % 6 < 3, index=ctx.index)
    return (ctx.close * 0 + params["weight"]).mul(active, axis=0)
'''


def market(root, brackets, direction):
    config_path = root / "config" / "data.toml"
    text = config_path.read_text(encoding="utf-8")
    for old, new in (
        ("2026-05-30", "2026-05-01"), ("2026-07-02", "2026-09-03"),
        ("2026-06-30", "2026-07-31"), ("2026-07-01", "2026-08-01"),
    ):
        text = text.replace(old, new)
    config_path.write_text(text, encoding="utf-8")
    config = load_data_config(root)
    end = midnight_ms(config.window_end + timedelta(days=1))
    times = np.arange(midnight_ms(config.window_start), end, 3_600_000)
    dates = pd.to_datetime(times, unit="ms", utc=True)
    locked = times >= midnight_ms(config.holdout_start)
    change = 0.004 + 0.0006 * (dates.day.to_numpy() % 5)
    change[locked] = direction * (0.0072 + 0.00037 * (dates.day.to_numpy()[locked] % 5))
    change[locked & (dates.day % 3 == 0) & (dates.hour < 3)] = -0.00103 * direction
    prices = 100 * np.exp(np.r_[0, np.cumsum(change)])
    ohlc = pd.DataFrame({
        "ts": times, "open": prices[:-1], "close": prices[1:],
        "low": np.minimum(prices[:-1], prices[1:]), "high": np.maximum(prices[:-1], prices[1:]),
    })
    datasets = {
        "klines_1m": ohlc.assign(volume=10.0, quote_volume=1000.0, trades=10,
                                taker_buy_volume=5.0, taker_buy_quote_volume=500.0),
        "mark_1m": ohlc,
        "funding": pd.DataFrame({"ts": times[::8], "funding_rate": 0.0001,
                                 "funding_interval_hours": 8, "source": "synthetic"}),
    }
    paths = paths_for(root)
    for dataset, frame in datasets.items():
        frame = frame.astype(SCHEMAS[dataset])
        labels = pd.to_datetime(frame.ts, unit="ms", utc=True).dt.strftime("%Y-%m")
        for month in month_starts(config.window_start, config.window_end):
            name = month.strftime("%Y-%m")
            selected = frame.loc[labels == name]
            is_locked = month >= config.holdout_start
            base = paths.locked_dir if is_locked else paths.data_dir
            target = base / "parquet" / dataset / SYMBOL / f"{name}.parquet"
            write_parquet(selected, target)
            append_entry(paths.data_dir / "manifest.jsonl", ManifestEntry(
                dataset=dataset, symbol=SYMBOL, month=name, zone_dir="locked" if is_locked else "data",
                path=str(target), rows=len(selected), first_ts=int(selected.ts.min()),
                last_ts=int(selected.ts.max()), sources=["synthetic"], missing_days=[],
                checksum_ok=True, written_at=utcnow(),
            ))
    trading = load_system_config(root).trading
    atomic_write_json(paths.data_dir / trading.brackets_file, {
        "symbols": [{"symbol": SYMBOL, "riskBrackets": brackets[SYMBOL]}],
    })


@pytest.fixture
def promoted(data_root, draft, spec, brackets):
    def prepare(direction=1):
        root = data_root
        paths = paths_for(root)
        market(root, brackets, direction)
        copytree(ROOT / "prompts", root / "prompts")
        (root / "config" / "universe.toml").write_text(
            'selected_on = "2026-04-01"\nsymbols = ["BTCUSDT"]\n',
        )
        frozen_at = datetime(2026, 7, 31, 20, tzinfo=UTC)
        synthetic_spec = spec.model_copy(update={
            "symbols": [SYMBOL], "data_inputs": ["klines_1m"], "leverage": 1.0,
            "entry_rules": ["Her altı saatin başında üç bar boyunca hedef ağırlığı uygula."],
            "exit_rules": ["Üç bar tamamlanınca ağırlığı sıfırla."],
            "parameters": [Parameter(name="weight", values=[0.27, -0.27])],
            "evidence_protocol": EvidenceProtocol(
                eligible_variants=["p01"], observation="episode", block_days=2, research_min=8,
                validation_min=8, holdout_min=8, family_alpha=0.05,
                rationale="Independent two-day blocks for the synthetic market fixture.",
            ),
        })

        def propose():
            assert register_hypothesis(root, draft).id == HID
            add_spec(root, synthetic_spec)

        def develop():
            strategy = paths.hypothesis_dir(HID) / "strategy_v1.py"
            strategy.write_text(STRATEGY, encoding="utf-8")
            atomic_write_json(paths.impl_note_path(HID, 1), ImplementationNote(
                hypothesis_id=HID, spec_version=1, created=utcnow(), files=[str(strategy.relative_to(root))],
                deviations=[], assumptions=[], data_anomalies=[], tests=["Sentetik strateji hazır."],
            ))
            transition(root, HID, "implemented", "Sentetik strateji uygulandı.", "developer")

        def review_code():
            with patch("lab.records.utcnow", return_value=frozen_at):
                audit(root, HID, "pass", {"summary": "Strateji yalnızca kapanan barları kullanıyor.", "findings": []})

        def promote():
            with patch("lab.registry.utcnow", return_value=frozen_at):
                transition(root, HID, "holdout_test", "Kapı ve denetim tamamlandı.", "analyst")
            decide(root, {
                "hypothesis_id": HID, "kind": "promote_forward", "summary": "İkinci sınava gönder.",
                "rationale": "İlk sınav ve denetim adımları başarıyla tamamlandı.",
                "model": "fixture", "prompt_version": "fixture",
            })

        agent_steps = iter([
            ("analyst", propose), ("developer", develop), ("auditor", review_code), ("analyst", promote),
        ])

        def fake_agent(call):
            actor, action = next(agent_steps)
            assert call.agent == actor
            if action is promote:
                assert "holdout_test" in call.prompt
            action()
            return agent_result(root)

        for action, status in [
            ("analyst_new", "spec_ready"), ("developer_implement", "implemented"),
            ("harness", "gate_passed"), ("auditor_review", "audit_passed"),
            ("analyst_promote", "holdout_test"),
        ]:
            result = run_cycle(root, runner=fake_agent, git=lambda *_: None, drafter=lambda _: None)
            assert result.ok and result.action == action, result.message
            assert load_card(root, HID).status == status
        assert [row["kind"] for row in read_jsonl(paths.decisions)] == ["promote_forward"]
        assert not holdout_rows(root)
        return root

    return prepare


def holdout_rows(root):
    return [row for row in read_jsonl(paths_for(root).ledger) if row["zone"] == "holdout"]


def second_exam(root):
    def no_agent(call):
        pytest.fail(f"Second exam requested an agent: {call.agent}")

    result = run_cycle(root, runner=no_agent, git=lambda *_: None)
    assert result.action == "holdout"
    return result


def test_profitable_in_all_zones_is_demo_ready_and_spends_one_look(promoted, monkeypatch):
    root = promoted()
    paths = paths_for(root)
    original_load = runner.load
    original_runtime_check = runner._runtime_check
    locked_loads = []
    checked = []

    def track_runtime(strategy, context, params, leverage):
        checked.append(params)
        return original_runtime_check(strategy, context, params, leverage)

    def track_load(root, dataset, symbols, start, end, *, allow_holdout=False):
        if allow_holdout:
            assert checked == [{"weight": 0.27}]
            locked_loads.append((dataset, start, end))
        return original_load(root, dataset, symbols, start, end, allow_holdout=allow_holdout)

    monkeypatch.setattr(runner, "_runtime_check", track_runtime)
    monkeypatch.setattr(runner, "load", track_load)
    waiting = paths.status.read_text(encoding="utf-8")
    assert "İkinci sınav → H-0001" in waiting and "holdout_test (ikinci sınav bekliyor)" in waiting
    planned = run_cycle(root, dry_run=True)
    assert planned.action == "holdout" and planned.hid == HID and not locked_loads

    assert second_exam(root).ok
    card = load_card(root, HID)
    assert card.status == "accepted"
    directory = paths.hypothesis_dir(HID)
    saved = read_json(directory / "holdout_v1.json")
    assert saved["verdict"] == "pass" and saved["variant_id"] == "p01" and saved["params"] == {"weight": 0.27}
    assert saved["metrics"]["net_return"] > 0
    assert saved["data_snapshot"] and saved["harness_hash"]
    assert saved["zone_days"] == {"research": 31, "validation": 61, "holdout": 34}
    row, = holdout_rows(root)
    assert row["metrics"] == saved["metrics"] and row["returns_path"] is None
    start, end = zone_range(root, "research")[0], zone_range(root, "holdout")[1]
    assert locked_loads == [(dataset, start, end) for dataset in ("klines_1m", "mark_1m", "funding")]
    demo = (directory / "demoya_hazir.md").read_text(encoding="utf-8")
    assert all(f"| {zone} |" in demo for zone in ("Araştırma", "Doğrulama", "Kilitli veri"))
    assert "2 sürümden 1 tanesi geçti." in demo and "İleri test yapılmadı." in demo
    assert card.mechanism in demo and "strategy_v1.py" in demo
    status = paths.status.read_text(encoding="utf-8")
    assert "## Demoya hazır adaylar" in status and "| Kilitli veri bakışı | 1 |" in status
    assert f"| {HID} | {saved['result_id']} |" in status
    assert f"[demoya_hazir.md](research/{HID}/demoya_hazir.md)" in status

    with pytest.raises(ValueError, match="ikinci sınava hazır değil"):
        run_holdout(root, HID)
    atomic_write_json(paths.card_path(HID), card.model_copy(update={"status": "holdout_test"}))
    assert second_exam(root).ok and load_card(root, HID).status == "accepted"
    assert holdout_rows(root) == [row] and len(locked_loads) == 3
    assert not read_jsonl(paths.lessons)


def test_losing_in_holdout_is_final_and_enters_graveyard(promoted):
    root = promoted(direction=-1)
    paths = paths_for(root)
    assert second_exam(root).ok
    assert load_card(root, HID).status == "rejected"
    row, = holdout_rows(root)
    assert row["metrics"]["net_return"] < 0
    grave, = load_graveyard(root)
    assert grave.hypothesis_id == HID and grave.reopen_condition == "never"
    assert grave.cause_of_death == "İkinci sınavı geçemedi." and grave.tokens
    assert not (paths.hypothesis_dir(HID) / "demoya_hazir.md").exists()
    assert "| İkinci sınavda elenen aday | 1 |" in paths.status.read_text(encoding="utf-8")
    briefing = build_context(root, "analyst")
    assert f"{HID} · rejected" in briefing and grave.cause_of_death not in briefing


def test_missing_locked_month_in_manifest_prevents_all_market_reads(promoted, monkeypatch):
    root = promoted()
    paths = paths_for(root)
    manifest = paths.data_dir / "manifest.jsonl"
    entries = read_latest(manifest)
    missing = ("funding", SYMBOL, "2026-09")
    del entries[missing]
    manifest.write_text("\n".join(entry.model_dump_json() for entry in entries.values()) + "\n", encoding="utf-8")

    def no_load(*args, **kwargs):
        pytest.fail("Coverage must be checked without reading any month files")

    monkeypatch.setattr(runner, "load", no_load)
    result = second_exam(root)
    assert not result.ok and load_card(root, HID).status == "holdout_test"
    assert not holdout_rows(root)
    errors = [event["message"] for event in read_jsonl(paths.events) if event["type"] == "error"]
    assert len(errors) == 1 and "/".join(missing) in errors[0]
    assert not (paths.hypothesis_dir(HID) / "holdout_v1.json").exists()


def test_briefings_after_acceptance_do_not_contain_holdout_numbers(promoted):
    root = promoted()
    assert second_exam(root).ok
    saved = read_json(paths_for(root).hypothesis_dir(HID) / "holdout_v1.json")
    metrics = saved["metrics"]
    for actor in ("analyst", "developer", "auditor"):
        briefing = build_context(root, actor, HID)
        for name in ("net_return", "sharpe", "max_drawdown"):
            assert str(metrics[name]) not in briefing
            assert f"{metrics[name]:.4g}" not in briefing
        assert saved["run_id"] not in briefing and "demoya_hazir.md" not in briefing
    assert f"{HID} · accepted" in build_context(root, "analyst")


def test_forward_exam_waits_until_the_last_utc_day_has_ended(promoted, monkeypatch):
    root = promoted()
    paths = paths_for(root)

    def no_market_load(*_args, **_kwargs):
        pytest.fail("Window still open")

    monkeypatch.setattr(runner, "load", no_market_load)
    result = run_cycle(root, now=lambda: datetime(2026, 9, 3, 12, tzinfo=UTC), git=lambda *_: None)
    assert result.action == "paused"
    assert read_json(paths.state / "pause.json")["until"] == "2026-09-04T00:00:00Z"
    assert load_card(root, HID).status == "holdout_test" and not holdout_rows(root)
