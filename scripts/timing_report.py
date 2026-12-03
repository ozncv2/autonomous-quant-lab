import argparse
from datetime import UTC, datetime
import json
import math
import os
from pathlib import Path
import sqlite3
from typing import Any


def _iso(ts: float | None) -> str | None:
    if ts is None or not math.isfinite(ts):
        return None
    return datetime.fromtimestamp(ts, UTC).isoformat()


def _parse_iso(value: str | None) -> float | None:
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _clip_interval(start: float, end: float, win_start: float | None, win_end: float | None) -> tuple[float, float] | None:
    s = start if win_start is None else max(start, win_start)
    e = end if win_end is None else min(end, win_end)
    if e <= s:
        return None
    return (s, e)


def _merge_union_seconds(intervals: list[tuple[float, float]]) -> float:
    valid = sorted((s, e) for s, e in intervals if math.isfinite(s) and math.isfinite(e) and e > s)
    if not valid:
        return 0.0
    total = 0.0
    cur_s, cur_e = valid[0]
    for nxt_s, nxt_e in valid[1:]:
        if nxt_s <= cur_e:
            if nxt_e > cur_e:
                cur_e = nxt_e
        else:
            total += cur_e - cur_s
            cur_s, cur_e = nxt_s, nxt_e
    total += cur_e - cur_s
    return total


def _summary_stats(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0, "total_s": 0.0, "avg_s": 0.0, "p50_s": 0.0, "p95_s": 0.0, "min_s": 0.0, "max_s": 0.0}
    ordered = sorted(values)
    n = len(ordered)
    p50 = ordered[n // 2] if n % 2 == 1 else (ordered[n // 2 - 1] + ordered[n // 2]) / 2.0
    p95_idx = min(n - 1, max(0, int(math.ceil(0.95 * n)) - 1))
    return {
        "count": n,
        "total_s": round(sum(ordered), 3),
        "avg_s": round(sum(ordered) / n, 3),
        "p50_s": round(p50, 3),
        "p95_s": round(ordered[p95_idx], 3),
        "min_s": round(ordered[0], 3),
        "max_s": round(ordered[-1], 3),
    }


def _read_json_safe(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _collect_queue_records(
    runtime_dir: Path,
    now_ts: float,
    win_start: float | None,
    win_end: float | None,
) -> dict[str, Any]:
    db_path = runtime_dir / "queue.sqlite3"
    result: dict[str, Any] = {
        "db_exists": db_path.is_file(),
        "db_size_bytes": db_path.stat().st_size if db_path.is_file() else 0,
        "job_counts": {},
        "total_jobs": 0,
        "total_attempts": 0,
        "completed_attempts": 0,
        "intervals": [],
        "by_kind": {},
        "clock_errors": [],
        "unknown_intervals": 0,
        "right_censored": 0,
        "batch_counts": {},
    }
    if not db_path.is_file():
        return result
    con = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True, timeout=5.0)
    con.row_factory = sqlite3.Row
    try:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "jobs" in tables:
            counts = dict(con.execute("SELECT state, count(*) FROM jobs GROUP BY state").fetchall())
            result["job_counts"] = counts
            result["total_jobs"] = sum(counts.values())
        if "dispatch_batches" in tables:
            bcounts = dict(con.execute("SELECT state, count(*) FROM dispatch_batches GROUP BY state").fetchall())
            result["batch_counts"] = bcounts
        if "attempts" not in tables or "jobs" not in tables:
            return result
        rows = con.execute(
            """
            SELECT a.attempt_id, a.task_id, a.lane, a.number, a.state, a.active,
                   a.terminal_state, a.created_at, a.updated_at, j.kind, j.payload
            FROM attempts a
            JOIN jobs j ON a.task_id = j.task_id
            ORDER BY a.created_at
            """
        ).fetchall()
        result["total_attempts"] = len(rows)
        by_kind: dict[str, list[float]] = {}
        for row in rows:
            created = row["created_at"]
            updated = row["updated_at"]
            is_active = bool(row["active"])
            terminal = row["terminal_state"]
            if terminal == "completed":
                result["completed_attempts"] += 1
            if created is None or not math.isfinite(created):
                result["unknown_intervals"] += 1
                continue
            if is_active:
                end = now_ts
                source = "dispatch_to_now_right_censored"
                censored = True
                result["right_censored"] += 1
            elif updated is None or not math.isfinite(updated):
                result["unknown_intervals"] += 1
                continue
            else:
                end = updated
                source = "dispatch_to_terminal_occupancy"
                censored = False
            if end < created:
                result["clock_errors"].append({
                    "kind": "attempt",
                    "attempt_id": row["attempt_id"],
                    "start": created,
                    "end": end,
                })
                result["unknown_intervals"] += 1
                continue
            clipped = _clip_interval(created, end, win_start, win_end)
            if clipped is None:
                continue
            hid = None
            try:
                payload = json.loads(row["payload"]) if row["payload"] else {}
                hid = payload.get("hid") or payload.get("round_id")
            except ValueError:
                pass
            dur = clipped[1] - clipped[0]
            result["intervals"].append({
                "id": row["attempt_id"],
                "task_id": row["task_id"],
                "kind": row["kind"],
                "lane": row["lane"],
                "attempt_number": row["number"],
                "ref": hid,
                "start": clipped[0],
                "end": clipped[1],
                "duration_s": round(dur, 3),
                "source": source,
                "right_censored": censored,
                "terminal_state": terminal,
            })
            if terminal == "completed" and not censored:
                by_kind.setdefault(row["kind"], []).append(dur)
        result["by_kind"] = {k: _summary_stats(v) for k, v in sorted(by_kind.items())}
    finally:
        con.close()
    return result


def _collect_worker_records(
    runtime_dir: Path,
    now_ts: float,
    win_start: float | None,
    win_end: float | None,
) -> dict[str, Any]:
    ops_dir = runtime_dir / "operations"
    result: dict[str, Any] = {
        "operations_total": 0,
        "process_launches_sum": 0,
        "overwritten_attempts_unknown": 0,
        "completed_with_result": 0,
        "cgroup_present": 0,
        "cgroup_absent": 0,
        "oom_count": 0,
        "max_memory_limit_bytes": None,
        "max_memory_peak_bytes": None,
        "intervals": [],
        "by_action": {},
        "clock_errors": [],
        "unknown_intervals": 0,
        "right_censored": 0,
    }
    if not ops_dir.is_dir():
        return result
    by_action: dict[str, list[float]] = {}
    for op_path in sorted(ops_dir.glob("*/operation.json")):
        op = _read_json_safe(op_path)
        if op is None:
            result["unknown_intervals"] += 1
            continue
        result["operations_total"] += 1
        attempts = int(op.get("attempts") or 0)
        result["process_launches_sum"] += attempts
        if attempts > 1:
            result["overwritten_attempts_unknown"] += attempts - 1
        if op.get("cgroup_unit"):
            result["cgroup_present"] += 1
        else:
            result["cgroup_absent"] += 1
        limit_b = op.get("memory_max_bytes")
        if isinstance(limit_b, int) and limit_b > 0:
            cur = result["max_memory_limit_bytes"]
            result["max_memory_limit_bytes"] = limit_b if cur is None else max(cur, limit_b)
        oom = op.get("oom")
        if op.get("state") in {"oom_killed", "oom_resolved"} or isinstance(oom, dict):
            result["oom_count"] += 1
            if isinstance(oom, dict) and isinstance(oom.get("memory_peak_bytes"), int):
                cur_p = result["max_memory_peak_bytes"]
                peak_b = oom["memory_peak_bytes"]
                result["max_memory_peak_bytes"] = peak_b if cur_p is None else max(cur_p, peak_b)

        op_dir = op_path.parent
        started_rec = _read_json_safe(op_dir / "worker_started.json")
        res_path = op_dir / "result.json"
        res_rec = _read_json_safe(res_path) if res_path.is_file() else None

        start_ts = _parse_iso(started_rec.get("ts")) if started_rec else None
        start_src = "worker_started_ts"
        if start_ts is None:
            launched = op.get("launched_at")
            if isinstance(launched, (int, float)) and math.isfinite(launched):
                start_ts = float(launched)
                start_src = "operation_launched_at"

        if start_ts is None:
            result["unknown_intervals"] += 1
            continue

        state = op.get("state")
        censored = False
        if state in {"launching", "running", "terminating"}:
            end_ts = now_ts
            end_src = "now_right_censored"
            censored = True
            result["right_censored"] += 1
        elif res_path.is_file():
            result["completed_with_result"] += 1
            end_ts = res_path.stat().st_mtime
            end_src = "result_mtime_estimate"
        elif isinstance(op.get("oom_at"), (int, float)) and math.isfinite(op["oom_at"]):
            end_ts = float(op["oom_at"])
            end_src = "operation_oom_at"
        else:
            result["unknown_intervals"] += 1
            continue

        if end_ts < start_ts:
            result["clock_errors"].append({
                "kind": "worker",
                "operation_id": op.get("operation_id") or op_dir.name,
                "start": start_ts,
                "end": end_ts,
            })
            result["unknown_intervals"] += 1
            continue

        clipped = _clip_interval(start_ts, end_ts, win_start, win_end)
        if clipped is None:
            continue
        dur = clipped[1] - clipped[0]
        action = str(op.get("action") or "unknown")
        result["intervals"].append({
            "operation_id": op.get("operation_id") or op_dir.name,
            "action": action,
            "hid": op.get("hid"),
            "attempts": attempts,
            "state": state,
            "ok": res_rec.get("ok") if isinstance(res_rec, dict) else None,
            "start": clipped[0],
            "end": clipped[1],
            "duration_s": round(dur, 3),
            "start_source": start_src,
            "end_source": end_src,
            "right_censored": censored,
        })
        if not censored and res_rec is not None:
            by_action.setdefault(action, []).append(dur)

    result["by_action"] = {k: _summary_stats(v) for k, v in sorted(by_action.items())}
    return result


def _collect_research_summary(root: Path) -> dict[str, Any]:
    state_dir = root / "state"
    own = _read_json_safe(state_dir / "native_ownership.json") or {}
    owned = own.get("hypotheses", []) if isinstance(own.get("hypotheses"), list) else []
    status_counts: dict[str, int] = {}
    for hid in owned:
        card = _read_json_safe(root / "research" / hid / "card.json")
        if card:
            st = str(card.get("status") or "unknown")
            status_counts[st] = status_counts.get(st, 0) + 1
    rounds_path = state_dir / "native_rounds.jsonl"
    rounds_count = 0
    if rounds_path.is_file():
        rounds_count = sum(1 for line in rounds_path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip())
    dec_path = state_dir / "native_decisions.jsonl"
    decision_actions: dict[str, int] = {}
    if dec_path.is_file():
        for line in dec_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                act = str(rec.get("action") or "unknown")
                decision_actions[act] = decision_actions.get(act, 0) + 1
            except ValueError:
                continue
    return {
        "owned_hypotheses": len(owned),
        "status_counts": status_counts,
        "completed_rounds": rounds_count,
        "decision_actions": decision_actions,
    }


def generate_report(
    root: Path,
    *,
    window_start: float | None = None,
    window_end: float | None = None,
    now_ts: float | None = None,
) -> dict[str, Any]:
    resolved = root.resolve()
    now_val = datetime.now(UTC).timestamp() if now_ts is None else float(now_ts)
    runtime_dir = resolved / ".native-runtime"

    queue_data = _collect_queue_records(runtime_dir, now_val, window_start, window_end)
    worker_data = _collect_worker_records(runtime_dir, now_val, window_start, window_end)
    research = _collect_research_summary(resolved)

    llm_pairs = [(item["start"], item["end"]) for item in queue_data["intervals"]]
    worker_pairs = [(item["start"], item["end"]) for item in worker_data["intervals"]]
    all_pairs = llm_pairs + worker_pairs

    if window_start is not None and window_end is not None:
        eff_start, eff_end = window_start, window_end
    elif all_pairs:
        eff_start = window_start if window_start is not None else min(p[0] for p in all_pairs)
        eff_end = window_end if window_end is not None else max(p[1] for p in all_pairs)
    else:
        eff_start, eff_end = now_val, now_val

    span_s = max(0.0, eff_end - eff_start)
    u_llm = _merge_union_seconds(llm_pairs)
    u_work = _merge_union_seconds(worker_pairs)
    u_both = _merge_union_seconds(all_pairs)
    overlap = max(0.0, u_llm + u_work - u_both)
    llm_only = max(0.0, u_both - u_work)
    work_only = max(0.0, u_both - u_llm)
    both_idle = max(0.0, span_s - u_both)

    has_unknown = bool(
        queue_data["unknown_intervals"]
        or worker_data["unknown_intervals"]
        or worker_data["overwritten_attempts_unknown"]
        or queue_data["clock_errors"]
        or worker_data["clock_errors"]
    )

    def pct(val: float) -> float | None:
        return round(100.0 * val / span_s, 2) if span_s > 0 else None

    return {
        "schema_version": 1,
        "read_only": True,
        "generated_at_utc": _iso(now_val),
        "root": str(resolved),
        "window": {
            "start_utc": _iso(eff_start),
            "end_utc": _iso(eff_end),
            "span_seconds": round(span_s, 3),
            "span_hours": round(span_s / 3600.0, 3),
        },
        "occupancy_union": {
            "note": "Interval union based on dispatch-to-terminal occupancy and worker mtime estimates; wall time is not CPU time.",
            "has_unknown_or_overwritten_intervals": has_unknown,
            "llm_active_seconds": round(u_llm, 3),
            "llm_active_pct": pct(u_llm),
            "worker_active_seconds": round(u_work, 3),
            "worker_active_pct": pct(u_work),
            "overlap_seconds": round(overlap, 3),
            "overlap_pct": pct(overlap),
            "llm_only_seconds": round(llm_only, 3),
            "llm_only_pct": pct(llm_only),
            "worker_only_seconds": round(work_only, 3),
            "worker_only_pct": pct(work_only),
            "observed_both_idle_seconds": round(both_idle, 3),
            "observed_both_idle_pct": pct(both_idle),
        },
        "queue": {k: v for k, v in queue_data.items() if k != "intervals"},
        "workers": {k: v for k, v in worker_data.items() if k != "intervals"},
        "research": research,
    }


def render_markdown(report: dict[str, Any]) -> str:
    win = report["window"]
    occ = report["occupancy_union"]
    q = report["queue"]
    w = report["workers"]
    r = report["research"]
    lines = [
        "# Native Baz Olcum Raporu (P0A)",
        "",
        f"- Kok: `{report['root']}`",
        f"- Pencere: `{win['start_utc']}` .. `{win['end_utc']}` (`{win['span_hours']}` saat)",
        f"- Bilinmeyen/uzerine yazilmis aralik var mi: `{occ['has_unknown_or_overwritten_intervals']}`",
        "",
        "## Zaman Birlesimi (Occupancy)",
        "",
        "| Dilim | Saat | Oran |",
        "|---|---:|---:|",
        f"| LLM aktif birlesimi | {occ['llm_active_seconds'] / 3600:.2f} | %{occ['llm_active_pct']} |",
        f"| Worker aktif birlesimi | {occ['worker_active_seconds'] / 3600:.2f} | %{occ['worker_active_pct']} |",
        f"| Paralel ortusme (LLM+Worker) | {occ['overlap_seconds'] / 3600:.2f} | %{occ['overlap_pct']} |",
        f"| Yalniz LLM | {occ['llm_only_seconds'] / 3600:.2f} | %{occ['llm_only_pct']} |",
        f"| Yalniz Worker | {occ['worker_only_seconds'] / 3600:.2f} | %{occ['worker_only_pct']} |",
        f"| Gozlenen bosluk | {occ['observed_both_idle_seconds'] / 3600:.2f} | %{occ['observed_both_idle_pct']} |",
        "",
        "## LLM Gorev Turu Dagilimi",
        "",
        "| Tur | Adet | Toplam (dk) | Ort (dk) | P50 (dk) | P95 (dk) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for kind, st in q["by_kind"].items():
        lines.append(
            f"| `{kind}` | {st['count']} | {st['total_s']/60:.1f} | {st['avg_s']/60:.2f} | {st['p50_s']/60:.2f} | {st['p95_s']/60:.2f} |"
        )
    lines.extend([
        "",
        "## Worker Eylem Dagilimi",
        "",
        f"- Toplam logical operation: `{w['operations_total']}` | Toplam process launch: `{w['process_launches_sum']}` | Uzerine yazilmis unknown deneme: `{w['overwritten_attempts_unknown']}` | Cgroup var/yok: `{w['cgroup_present']}/{w['cgroup_absent']}` | OOM: `{w['oom_count']}`",
        "",
        "| Eylem | Adet | Toplam (dk) | Ort (dk) | P50 (dk) | P95 (dk) |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for act, st in w["by_action"].items():
        lines.append(
            f"| `{act}` | {st['count']} | {st['total_s']/60:.1f} | {st['avg_s']/60:.2f} | {st['p50_s']/60:.2f} | {st['p95_s']/60:.2f} |"
        )
    lines.extend([
        "",
        "## Arastirma Verimi",
        "",
        f"- B hipotezi: `{r['owned_hypotheses']}` | Tamamlanan tur: `{r['completed_rounds']}` | Durumlar: `{json.dumps(r['status_counts'], ensure_ascii=False)}`",
        f"- Karar aksiyonlari: `{json.dumps(r['decision_actions'], ensure_ascii=False)}`",
        "",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only P0A baseline timing and capacity report.")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--start-utc", type=str, default=None)
    parser.add_argument("--end-utc", type=str, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--md-out", type=Path, default=None)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args(argv)
    start_ts = _parse_iso(args.start_utc) if args.start_utc else None
    end_ts = _parse_iso(args.end_utc) if args.end_utc else None
    report = generate_report(args.root, window_start=start_ts, window_end=end_ts)
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(render_markdown(report), encoding="utf-8")
    if args.format == "markdown":
        print(render_markdown(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
