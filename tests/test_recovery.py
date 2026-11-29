import json

import pytest

from lab import registry
from lab.orchestrator import run_cycle
from lab.paths import paths_for
from lab.registry import add_spec, load_card, register_hypothesis, transition
from lab.store import append_jsonl, atomic_write_json, read_json, read_jsonl
from test_orchestrator import agent_result, prompts


@pytest.mark.parametrize("tail", [b'{"message":', b'{"message":"\xc4', b'{"message":\n'])
def test_append_quarantines_an_interrupted_utf8_or_json_tail(tmp_path, tail):
    path = tmp_path / "events.jsonl"
    prefix = b'{"message":"first"}\n'
    path.write_bytes(prefix + tail)
    append_jsonl(path, {"message": "second"})
    assert read_jsonl(path) == [{"message": "first"}, {"message": "second"}]
    assert path.read_bytes().startswith(prefix)
    saved, = path.parent.glob("events.jsonl.interrupted-*.tail")
    assert saved.read_bytes() == tail


def test_append_retains_a_complete_record_without_the_final_newline(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_bytes(b'{"message":"first"}')
    append_jsonl(path, {"message": "second"})
    assert read_jsonl(path) == [{"message": "first"}, {"message": "second"}]
    assert not list(path.parent.glob("events.jsonl.interrupted-*.tail"))


def test_restart_repairs_the_journal_and_runs_the_next_agent(tmp_root, draft):
    prompts(tmp_root)
    paths = paths_for(tmp_root)
    started = {"ts": "2026-11-20T08:10:00Z", "type": "cycle_start", "actor": "orchestrator",
               "message": "analyst_new"}
    prefix = json.dumps(started).encode() + b"\n"
    tail = b'{"type":"agent_sta\xc4'
    paths.events.write_bytes(prefix + tail)
    calls = []

    def analyst(call):
        calls.append(call.agent)
        register_hypothesis(tmp_root, draft)
        return agent_result(tmp_root)

    result = run_cycle(tmp_root, runner=analyst, git=lambda *_: None, drafter=lambda _: None)
    assert result.ok and calls == ["analyst"]
    assert paths.events.read_bytes().startswith(prefix)
    saved, = paths.state.glob("events.jsonl.interrupted-*.tail")
    assert saved.read_bytes() == tail
    events = read_jsonl(paths.events)
    assert sum(e["type"] == "cycle_end" and "interrupted" in e["message"] for e in events) == 1
    assert sum(e["type"] == "registered" for e in events) == 1


@pytest.mark.parametrize("after", ["intent", "spec", "card", "event"])
def test_restart_finishes_interrupted_spec_with_one_event(tmp_root, spec, draft, monkeypatch, after):
    prompts(tmp_root)
    hid = register_hypothesis(tmp_root, draft).id
    paths = paths_for(tmp_root)
    filenames = {"intent": ".spec-pending.json", "spec": "spec_v1.json", "card": "card.json"}

    def write(path, value):
        atomic_write_json(path, value)
        if path.name == filenames.get(after):
            raise OSError(f"Interrupted after {after}")

    def append(path, value):
        append_jsonl(path, value)
        if after == "event" and value.type == "spec_added":
            raise OSError("Interrupted after event")

    with monkeypatch.context() as fault:
        fault.setattr(registry, "atomic_write_json", write)
        fault.setattr(registry, "append_jsonl", append)
        with pytest.raises(OSError, match=f"Interrupted after {after}"):
            add_spec(tmp_root, spec)

    def developer(call):
        assert call.agent == "developer"
        stored = read_json(paths.spec_path(hid, 1))
        card = load_card(tmp_root, hid)
        assert card.status == "spec_ready" and card.current_spec_version == 1
        assert add_spec(tmp_root, spec) == card
        assert read_json(paths.spec_path(hid, 1)) == stored
        transition(tmp_root, hid, "implemented", "Recovery reached the developer.", "developer")
        return agent_result(tmp_root)

    result = run_cycle(tmp_root, runner=developer, git=lambda *_: None, drafter=lambda _: None)
    assert result.ok and result.action == "developer_implement"
    matches = [e for e in read_jsonl(paths.events) if e["type"] == "spec_added"]
    assert [e["ref"] for e in matches] == [f"{hid}-v1"]
    assert not (paths.hypothesis_dir(hid) / ".spec-pending.json").exists()


def test_restart_adopts_the_immutable_spec_left_by_an_old_version(tmp_root, spec, draft):
    prompts(tmp_root)
    hid = register_hypothesis(tmp_root, draft).id
    paths = paths_for(tmp_root)
    target = paths.spec_path(hid, 1)
    atomic_write_json(target, spec)
    before = target.read_bytes()

    def developer(call):
        assert call.agent == "developer"
        assert load_card(tmp_root, hid).current_spec_version == 1
        transition(tmp_root, hid, "implemented", "Recovered the existing document.", "developer")
        return agent_result(tmp_root)

    assert run_cycle(tmp_root, runner=developer, git=lambda *_: None, drafter=lambda _: None).ok
    assert target.read_bytes() == before
    assert [e["ref"] for e in read_jsonl(paths.events) if e["type"] == "spec_added"] == [f"{hid}-v1"]
