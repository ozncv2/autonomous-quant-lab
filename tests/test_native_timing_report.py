import json
import os
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import timing_report


def _seed_queue(db_path: Path, jobs: list[tuple], attempts: list[tuple]) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript(
        """
        CREATE TABLE jobs (
            task_id TEXT PRIMARY KEY, kind TEXT NOT NULL, lane TEXT NOT NULL,
            dedupe_key TEXT NOT NULL UNIQUE, payload TEXT NOT NULL,
            payload_hash TEXT NOT NULL, state TEXT NOT NULL, created_at REAL NOT NULL,
            updated_at REAL NOT NULL, retry_after REAL, reason TEXT, attempt_id TEXT,
            resume_state TEXT
        );
        CREATE TABLE attempts (
            attempt_id TEXT PRIMARY KEY, task_id TEXT NOT NULL,
            lane TEXT NOT NULL, number INTEGER NOT NULL, lease_token TEXT NOT NULL,
            lease_until REAL NOT NULL, payload_hash TEXT NOT NULL, lane_receipt TEXT NOT NULL,
            state TEXT NOT NULL, active INTEGER NOT NULL, invalidated INTEGER NOT NULL DEFAULT 0,
            result TEXT, result_hash TEXT, terminal_evidence TEXT, terminal_state TEXT,
            created_at REAL NOT NULL, updated_at REAL NOT NULL
        );
        """
    )
    con.executemany(
        "INSERT INTO jobs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, NULL)",
        jobs,
    )
    con.executemany(
        "INSERT INTO attempts VALUES (?, ?, ?, ?, 'tok', 9999999999, 'h', '{}', ?, ?, 0, NULL, NULL, NULL, ?, ?, ?)",
        attempts,
    )
    con.commit()
    con.close()


def test_overlapping_parallel_intervals_use_union_not_sum(tmp_path):
    rt = tmp_path / ".native-runtime"
    _seed_queue(
        rt / "queue.sqlite3",
        jobs=[
            ("t1", "idea", "analysis-carbon", "k1", '{"round_id":"r1"}', "h1", "DONE", 1000.0, 1100.0, "a1"),
            ("t2", "idea", "analysis-neon", "k2", '{"round_id":"r1"}', "h2", "DONE", 1020.0, 1140.0, "a2"),
        ],
        attempts=[
            ("a1", "t1", "analysis-carbon", 1, "TERMINATED", 0, "completed", 1000.0, 1100.0),
            ("a2", "t2", "analysis-neon", 1, "TERMINATED", 0, "completed", 1020.0, 1140.0),
        ],
    )
    op_dir = rt / "operations" / "op1"
    op_dir.mkdir(parents=True)
    (op_dir / "operation.json").write_text(json.dumps({
        "operation_id": "op1", "action": "leakcheck", "hid": "H-0001", "state": "handled",
        "attempts": 1, "launched_at": 1050.0, "cgroup_unit": "u1.scope", "memory_max_bytes": 12 * 1024**3,
    }))
    (op_dir / "worker_started.json").write_text(json.dumps({"ts": "1970-01-01T00:17:30+00:00"}))
    res = op_dir / "result.json"
    res.write_text(json.dumps({"ok": True}))
    os.utime(res, (1180.0, 1180.0))

    rep = timing_report.generate_report(tmp_path, now_ts=1200.0)
    occ = rep["occupancy_union"]
    assert occ["llm_active_seconds"] == 140.0
    assert occ["worker_active_seconds"] == 130.0
    assert occ["overlap_seconds"] == 90.0
    assert occ["llm_only_seconds"] == 50.0
    assert occ["worker_only_seconds"] == 40.0
    assert rep["workers"]["cgroup_present"] == 1
    assert rep["queue"]["by_kind"]["idea"]["count"] == 2
    assert rep["queue"]["by_kind"]["idea"]["total_s"] == 220.0


def test_overwritten_retry_and_oom_and_clock_error_are_explicitly_reported(tmp_path):
    rt = tmp_path / ".native-runtime"
    _seed_queue(
        rt / "queue.sqlite3",
        jobs=[
            ("t1", "idea", "analysis-carbon", "k1", "{}", "h1", "RUNNING", 2000.0, 2000.0, "a1"),
            ("t2", "review", "analysis-carbon", "k2", "{}", "h2", "DONE", 2100.0, 2050.0, "a2"),
        ],
        attempts=[
            ("a1", "t1", "analysis-carbon", 1, "RUNNING", 1, None, 2000.0, 2000.0),
            ("a2", "t2", "analysis-carbon", 1, "TERMINATED", 0, "completed", 2100.0, 2050.0),
        ],
    )
    op_dir = rt / "operations" / "op_oom"
    op_dir.mkdir(parents=True)
    (op_dir / "operation.json").write_text(json.dumps({
        "operation_id": "op_oom", "action": "leakcheck", "hid": "H-0037", "state": "oom_resolved",
        "attempts": 2, "launched_at": 2010.0, "oom_at": 2060.0, "cgroup_unit": "u2.scope",
        "memory_max_bytes": 12884901888, "oom": {"oom_killed": True, "memory_peak_bytes": 12884901888},
    }))

    rep = timing_report.generate_report(tmp_path, now_ts=2200.0)
    assert rep["occupancy_union"]["has_unknown_or_overwritten_intervals"] is True
    assert rep["queue"]["right_censored"] == 1
    assert len(rep["queue"]["clock_errors"]) == 1
    assert rep["workers"]["overwritten_attempts_unknown"] == 1
    assert rep["workers"]["oom_count"] == 1
    assert rep["workers"]["max_memory_peak_bytes"] == 12884901888
    assert not (tmp_path / "state").exists()
