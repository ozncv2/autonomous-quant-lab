from collections.abc import Callable, Iterator
from contextlib import contextmanager
import hashlib
import hmac
import json
import math
from pathlib import Path
import sqlite3
import time
from typing import Any
from uuid import uuid4

from pydantic import TypeAdapter

from lab.native.contracts import (
    ApplyReceipt, Attempt, BatchManifest, BatchMemberContract, BatchReceipt, DispatchBatch,
    Job, LaneName, LaneReceipt, ResultEnvelope, SafeId,
    STATES, TaskPayload, TaskState, TerminalEvidence, canonical_json, json_hash,
)


class QueueError(RuntimeError):
    pass


class ConflictError(QueueError):
    pass


class NotReadyError(QueueError):
    pass


class StaleAttemptError(QueueError):
    pass


class UnverifiedLaneError(QueueError):
    pass


class NativeQueue:
    def __init__(self, path: Path, *, max_active: int = 2, clock: Callable[[], float] = time.time):
        if max_active < 1:
            raise ValueError("max_active must be positive")
        self.path = Path(path)
        self.max_active = max_active
        self.clock = clock
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS lanes (
                    name TEXT PRIMARY KEY, conversation_id TEXT NOT NULL UNIQUE,
                    receipt TEXT NOT NULL, verified INTEGER NOT NULL, updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS controller (
                    singleton INTEGER PRIMARY KEY CHECK(singleton = 1),
                    receipt TEXT NOT NULL, updated_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS jobs (
                    task_id TEXT PRIMARY KEY, kind TEXT NOT NULL, lane TEXT NOT NULL,
                    dedupe_key TEXT NOT NULL UNIQUE, payload TEXT NOT NULL,
                    payload_hash TEXT NOT NULL, state TEXT NOT NULL, created_at REAL NOT NULL,
                    updated_at REAL NOT NULL, retry_after REAL, reason TEXT, attempt_id TEXT,
                    resume_state TEXT, fallback_count INTEGER NOT NULL DEFAULT 0,
                    preferred_backend TEXT, last_fallback_attempt_id TEXT
                );
                CREATE TABLE IF NOT EXISTS attempts (
                    attempt_id TEXT PRIMARY KEY, task_id TEXT NOT NULL REFERENCES jobs(task_id),
                    lane TEXT NOT NULL, number INTEGER NOT NULL, lease_token TEXT NOT NULL,
                    lease_until REAL NOT NULL, payload_hash TEXT NOT NULL, lane_receipt TEXT NOT NULL,
                    state TEXT NOT NULL, active INTEGER NOT NULL, invalidated INTEGER NOT NULL DEFAULT 0,
                    result TEXT, result_hash TEXT, terminal_evidence TEXT, terminal_state TEXT,
                    created_at REAL NOT NULL, updated_at REAL NOT NULL,
                    backend TEXT NOT NULL DEFAULT 'native',
                    attempt_metadata TEXT NOT NULL DEFAULT '{}',
                    UNIQUE(task_id, number)
                );
                CREATE UNIQUE INDEX IF NOT EXISTS active_lane ON attempts(lane) WHERE active = 1;
                CREATE UNIQUE INDEX IF NOT EXISTS active_task ON attempts(task_id) WHERE active = 1;
                CREATE TABLE IF NOT EXISTS apply_journal (
                    task_id TEXT PRIMARY KEY REFERENCES jobs(task_id), result_hash TEXT NOT NULL,
                    state TEXT NOT NULL, started_at REAL NOT NULL, updated_at REAL NOT NULL,
                    steps TEXT NOT NULL DEFAULT '{}', receipt TEXT
                );
                CREATE TABLE IF NOT EXISTS dispatch_batches (
                    batch_id TEXT PRIMARY KEY,
                    controller_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    active INTEGER NOT NULL,
                    manifest_hash TEXT NOT NULL,
                    invocation_nonce TEXT NOT NULL,
                    pair_kind TEXT NOT NULL,
                    group_key TEXT NOT NULL,
                    manifest TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    close_evidence TEXT,
                    reason TEXT
                );
                CREATE UNIQUE INDEX IF NOT EXISTS active_batch ON dispatch_batches(controller_id) WHERE active = 1;
                CREATE TABLE IF NOT EXISTS batch_members (
                    batch_id TEXT NOT NULL REFERENCES dispatch_batches(batch_id),
                    ordinal INTEGER NOT NULL,
                    task_id TEXT NOT NULL REFERENCES jobs(task_id),
                    attempt_id TEXT NOT NULL REFERENCES attempts(attempt_id),
                    lane TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    PRIMARY KEY(batch_id, ordinal),
                    UNIQUE(batch_id, task_id),
                    UNIQUE(attempt_id)
                );
            """)
            job_cols = {row["name"] for row in db.execute("PRAGMA table_info(jobs)").fetchall()}
            if "fallback_count" not in job_cols:
                db.execute("ALTER TABLE jobs ADD COLUMN fallback_count INTEGER NOT NULL DEFAULT 0")
            if "preferred_backend" not in job_cols:
                db.execute("ALTER TABLE jobs ADD COLUMN preferred_backend TEXT")
            if "last_fallback_attempt_id" not in job_cols:
                db.execute("ALTER TABLE jobs ADD COLUMN last_fallback_attempt_id TEXT")
            attempt_cols = {row["name"] for row in db.execute("PRAGMA table_info(attempts)").fetchall()}
            if "backend" not in attempt_cols:
                db.execute("ALTER TABLE attempts ADD COLUMN backend TEXT NOT NULL DEFAULT 'native'")
            if "attempt_metadata" not in attempt_cols:
                db.execute("ALTER TABLE attempts ADD COLUMN attempt_metadata TEXT NOT NULL DEFAULT '{}'")

    @contextmanager
    def _connection(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            if write:
                db.commit()
        except BaseException:
            if write:
                db.rollback()
            raise
        finally:
            db.close()

    def _now(self) -> float:
        value = float(self.clock())
        if not math.isfinite(value):
            raise ValueError("Clock must return a finite Unix timestamp")
        return value

    @staticmethod
    def _job(row: sqlite3.Row) -> Job:
        return Job(**{**{key: row[key] for key in Job.model_fields if key != "payload"},
                      "payload": json.loads(row["payload"])})

    @staticmethod
    def _attempt(row: sqlite3.Row) -> Attempt:
        keys = set(row.keys())
        data = {key: row[key] for key in Attempt.model_fields if key in keys}
        data.update(
            active=bool(row["active"]),
            invalidated=bool(row["invalidated"]),
            lane_receipt=json.loads(row["lane_receipt"]),
            terminal_evidence=json.loads(row["terminal_evidence"]) if row["terminal_evidence"] else None,
            backend=row["backend"] if "backend" in keys and row["backend"] else "native",
            attempt_metadata=json.loads(row["attempt_metadata"]) if "attempt_metadata" in keys and row["attempt_metadata"] else {},
        )
        return Attempt.model_validate(data)

    @staticmethod
    def _apply(row: sqlite3.Row) -> ApplyReceipt:
        return ApplyReceipt(**{**dict(row), "steps": json.loads(row["steps"]),
                               "receipt": json.loads(row["receipt"]) if row["receipt"] else None})

    @staticmethod
    def _batch(row: sqlite3.Row) -> DispatchBatch:
        return DispatchBatch(
            batch_id=row["batch_id"],
            controller_id=row["controller_id"],
            state=row["state"],
            active=bool(row["active"]),
            manifest_hash=row["manifest_hash"],
            invocation_nonce=row["invocation_nonce"],
            pair_kind=row["pair_kind"],
            group_key=row["group_key"],
            manifest=json.loads(row["manifest"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            close_evidence=json.loads(row["close_evidence"]) if row["close_evidence"] else None,
            reason=row["reason"],
        )

    @staticmethod
    def _batch_summary(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return {
            "batch_id": row["batch_id"],
            "controller_id": row["controller_id"],
            "state": row["state"],
            "pair_kind": row["pair_kind"],
            "group_key": row["group_key"],
            "manifest_hash": row["manifest_hash"],
        }

    @staticmethod
    def _has_active_batch(db: sqlite3.Connection) -> bool:
        return db.execute("SELECT 1 FROM dispatch_batches WHERE active = 1 LIMIT 1").fetchone() is not None

    @staticmethod
    def _row(db: sqlite3.Connection, task_id: str) -> sqlite3.Row:
        TypeAdapter(SafeId).validate_python(task_id)
        row = db.execute("SELECT * FROM jobs WHERE task_id = ?", (task_id,)).fetchone()
        if row is None:
            raise QueueError(f"Unknown task: {task_id}")
        return row

    def register_lane(self, lane: str, receipt: LaneReceipt | dict[str, Any]) -> LaneReceipt:
        TypeAdapter(LaneName).validate_python(lane)
        receipt = LaneReceipt.model_validate(receipt)
        if receipt.identity_policy != "exact":
            raise ValueError("Use the controller registration for inherited native execution")
        encoded = canonical_json(receipt.model_dump())
        with self._connection(write=True) as db:
            old = db.execute("SELECT receipt FROM lanes WHERE name = ?", (lane,)).fetchone()
            if old and old["receipt"] == encoded:
                return receipt
            if db.execute("SELECT 1 FROM attempts WHERE lane = ? AND active = 1", (lane,)).fetchone():
                raise ConflictError("Cannot replace an active lane registration")
            if db.execute(
                "SELECT 1 FROM batch_members bm JOIN dispatch_batches b ON bm.batch_id=b.batch_id "
                "WHERE bm.lane = ? AND b.active = 1 LIMIT 1", (lane,)
            ).fetchone():
                raise ConflictError("Cannot replace a lane with an open native batch")
            occupied = db.execute("SELECT name FROM lanes WHERE conversation_id = ? AND name != ?",
                                  (receipt.conversation_id, lane)).fetchone()
            if occupied:
                raise ConflictError("A native conversation can belong to only one lane")
            db.execute("""INSERT INTO lanes VALUES (?, ?, ?, ?, ?)
                          ON CONFLICT(name) DO UPDATE SET conversation_id=excluded.conversation_id,
                          receipt=excluded.receipt, verified=excluded.verified, updated_at=excluded.updated_at""",
                       (lane, receipt.conversation_id, encoded, int(receipt.source != "self_reported"), self._now()))
        return receipt

    def register_controller(self, receipt: LaneReceipt | dict[str, Any]) -> LaneReceipt:
        receipt = LaneReceipt.model_validate(receipt)
        if receipt.identity_policy != "controller_inherit" or self.max_active != 1:
            raise ValueError("A shared native controller requires inherited execution and max_active=1")
        encoded = canonical_json(receipt.model_dump())
        with self._connection(write=True) as db:
            old = db.execute("SELECT receipt FROM controller WHERE singleton=1").fetchone()
            if old and old["receipt"] == encoded:
                return receipt
            if db.execute("SELECT 1 FROM attempts WHERE active=1").fetchone() or self._has_active_batch(db):
                raise ConflictError("Cannot replace the controller while a native attempt or batch is unresolved")
            db.execute("INSERT INTO controller VALUES (1, ?, ?) ON CONFLICT(singleton) DO UPDATE SET "
                       "receipt=excluded.receipt, updated_at=excluded.updated_at", (encoded, self._now()))
        return receipt

    def read_controller(self) -> LaneReceipt | None:
        with self._connection() as db:
            row = db.execute("SELECT receipt FROM controller WHERE singleton=1").fetchone()
        return LaneReceipt.model_validate_json(row["receipt"]) if row else None

    def read_lane(self, lane: str) -> LaneReceipt | None:
        TypeAdapter(LaneName).validate_python(lane)
        with self._connection() as db:
            row = db.execute("SELECT receipt FROM controller WHERE singleton=1").fetchone()
            if row is None:
                row = db.execute("SELECT receipt FROM lanes WHERE name = ?", (lane,)).fetchone()
        return LaneReceipt.model_validate_json(row["receipt"]) if row else None

    def list_lanes(self) -> dict[str, LaneReceipt]:
        controller = self.read_controller()
        if controller:
            from lab.native.contracts import LANES
            return {lane: controller for lane in LANES}
        with self._connection() as db:
            return {row["name"]: LaneReceipt.model_validate_json(row["receipt"])
                    for row in db.execute("SELECT name, receipt FROM lanes ORDER BY name")}

    def enqueue(self, kind: str, payload: dict[str, Any], lane: str, dedupe_key: str,
                *, task_id: str | None = None) -> Job:
        if not kind or not dedupe_key:
            raise ValueError("kind and dedupe_key are required")
        TypeAdapter(LaneName).validate_python(lane)
        payload = TaskPayload.model_validate(payload).model_dump()
        encoded = canonical_json(payload)
        digest = json_hash(payload)
        requested_id = task_id
        task_id = task_id if task_id is not None else f"task-{hashlib.sha256(dedupe_key.encode()).hexdigest()[:32]}"
        TypeAdapter(SafeId).validate_python(task_id)
        now = self._now()
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM jobs WHERE dedupe_key = ?", (dedupe_key,)).fetchone()
            if row:
                if ((row["kind"], row["lane"], row["payload_hash"]) != (kind, lane, digest)
                        or requested_id is not None and row["task_id"] != requested_id):
                    raise ConflictError("Dedupe key already identifies a different immutable task")
                return self._job(row)
            if db.execute("SELECT 1 FROM jobs WHERE task_id = ?", (task_id,)).fetchone():
                raise ConflictError("Task identity already exists")
            db.execute("""INSERT INTO jobs (task_id, kind, lane, dedupe_key, payload, payload_hash,
                          state, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, 'READY', ?, ?)""",
                       (task_id, kind, lane, dedupe_key, encoded, digest, now, now))
            return self._job(self._row(db, task_id))

    def get(self, task_id: str) -> Job:
        with self._connection() as db:
            return self._job(self._row(db, task_id))

    def list_jobs(self, *, states: list[str] | None = None, limit: int = 100) -> list[Job]:
        states = states or list(STATES)
        for state in states:
            TypeAdapter(TaskState).validate_python(state)
        with self._connection() as db:
            rows = db.execute(f"SELECT * FROM jobs WHERE state IN ({','.join('?' for _ in states)}) "
                              "ORDER BY created_at, rowid LIMIT ?", (*states, limit)).fetchall()
        return [self._job(row) for row in rows]

    def ready(self, limit: int = 100) -> list[Job]:
        self.reap_expired()
        with self._connection() as db:
            if (db.execute("SELECT count(*) FROM attempts WHERE active = 1").fetchone()[0] >= self.max_active
                    or self._has_active_batch(db)):
                return []
            shared = db.execute("SELECT 1 FROM controller WHERE singleton=1").fetchone()
            if shared and self.max_active != 1:
                raise ConflictError("A shared native controller cannot run concurrent dispatches")
            rows = db.execute("""SELECT j.* FROM jobs j LEFT JOIN lanes l ON j.lane = l.name
                WHERE j.state IN ('READY', 'WAITING_QUOTA')
                AND (l.verified = 1 OR EXISTS(SELECT 1 FROM controller WHERE singleton=1))
                AND (j.retry_after IS NULL OR j.retry_after <= ?)
                AND NOT EXISTS (SELECT 1 FROM attempts a WHERE a.lane = j.lane AND a.active = 1)
                ORDER BY j.created_at, j.rowid LIMIT ?""", (self._now(), limit)).fetchall()
        return [self._job(row) for row in rows]

    def get_job_routing(self, task_id: str) -> dict[str, Any]:
        with self._connection() as db:
            row = self._row(db, task_id)
            return {
                "fallback_count": int(row["fallback_count"] or 0),
                "preferred_backend": row["preferred_backend"],
                "last_fallback_attempt_id": row["last_fallback_attempt_id"],
            }

    def non_quota_attempt_count(self, task_id: str) -> int:
        with self._connection() as db:
            self._row(db, task_id)
            rows = db.execute(
                "SELECT terminal_evidence FROM attempts WHERE task_id = ?",
                (task_id,),
            ).fetchall()
        count = 0
        for row in rows:
            raw = row["terminal_evidence"]
            if raw:
                ev = json.loads(raw)
                meta = ev.get("metadata") or {}
                if ev.get("source") == "agy_cli" and meta.get("fallback_exempt") is True:
                    continue
            count += 1
        return count

    def claim(
        self,
        task_id: str,
        *,
        lease_seconds: float = 300,
        backend: str = "native",
        attempt_metadata: dict[str, Any] | None = None,
    ) -> Attempt:
        if not math.isfinite(lease_seconds) or lease_seconds <= 0:
            raise ValueError("Lease duration must be positive and finite")
        if backend not in ("native", "agy_cli"):
            raise ValueError("Unsupported attempt backend")
        encoded_meta = canonical_json(attempt_metadata or {})
        self.reap_expired()
        now = self._now()
        with self._connection(write=True) as db:
            row = self._row(db, task_id)
            if row["state"] not in ("READY", "WAITING_QUOTA") or (row["retry_after"] is not None and row["retry_after"] > now):
                raise NotReadyError("Task is not ready")
            shared = db.execute("SELECT receipt, 1 AS verified FROM controller WHERE singleton=1").fetchone()
            if shared and self.max_active != 1:
                raise ConflictError("A shared native controller cannot run concurrent dispatches")
            lane = shared or db.execute("SELECT * FROM lanes WHERE name = ?", (row["lane"],)).fetchone()
            if not lane or not lane["verified"]:
                raise UnverifiedLaneError("Native registration requires operator or native metadata verification")
            if self._has_active_batch(db):
                raise NotReadyError("Native controller has an open batch")
            if db.execute("SELECT 1 FROM attempts WHERE lane = ? AND active = 1", (row["lane"],)).fetchone():
                raise NotReadyError("Native lane is still occupied")
            if db.execute("SELECT count(*) FROM attempts WHERE active = 1").fetchone()[0] >= self.max_active:
                raise NotReadyError("Native concurrency limit reached")
            number = db.execute("SELECT count(*) FROM attempts WHERE task_id = ?", (task_id,)).fetchone()[0] + 1
            attempt_id, token = f"attempt-{uuid4().hex}", uuid4().hex
            db.execute("""INSERT INTO attempts (attempt_id, task_id, lane, number, lease_token,
                          lease_until, payload_hash, lane_receipt, state, active, created_at, updated_at,
                          backend, attempt_metadata)
                          VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'DISPATCHED', 1, ?, ?, ?, ?)""",
                       (attempt_id, task_id, row["lane"], number, token, now + lease_seconds,
                        row["payload_hash"], lane["receipt"], now, now, backend, encoded_meta))
            db.execute("""UPDATE jobs SET state='DISPATCHED', attempt_id=?, updated_at=?,
                          retry_after=NULL, resume_state=NULL, reason=NULL WHERE task_id=?""", (attempt_id, now, task_id))
            return self._attempt(db.execute("SELECT * FROM attempts WHERE attempt_id=?", (attempt_id,)).fetchone())

    def active_batch(self) -> DispatchBatch | None:
        with self._connection() as db:
            row = db.execute("SELECT * FROM dispatch_batches WHERE active = 1 LIMIT 1").fetchone()
            return self._batch(row) if row else None

    def get_batch(self, batch_id: str) -> DispatchBatch:
        TypeAdapter(SafeId).validate_python(batch_id)
        with self._connection() as db:
            row = db.execute("SELECT * FROM dispatch_batches WHERE batch_id = ?", (batch_id,)).fetchone()
            if row is None:
                raise QueueError(f"Unknown batch: {batch_id}")
            return self._batch(row)

    def batch_members(self, batch_id: str) -> list[dict[str, Any]]:
        TypeAdapter(SafeId).validate_python(batch_id)
        with self._connection() as db:
            rows = db.execute(
                "SELECT batch_id, ordinal, task_id, attempt_id, lane, payload_hash "
                "FROM batch_members WHERE batch_id = ? ORDER BY ordinal",
                (batch_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def batch_for_attempt(self, attempt_id: str) -> DispatchBatch | None:
        TypeAdapter(SafeId).validate_python(attempt_id)
        with self._connection() as db:
            row = db.execute(
                "SELECT b.* FROM dispatch_batches b JOIN batch_members bm ON b.batch_id = bm.batch_id "
                "WHERE bm.attempt_id = ?",
                (attempt_id,),
            ).fetchone()
            return self._batch(row) if row else None

    def claim_batch(
        self,
        task_ids: list[str],
        *,
        pair_kind: str,
        group_key: str,
        source_hash: str,
        workflow_sha256: str,
        acceptance_sha256: str,
        lease_seconds: float = 300,
        max_batch: int = 2,
    ) -> tuple[DispatchBatch, list[Attempt]]:
        if not math.isfinite(lease_seconds) or lease_seconds <= 0:
            raise ValueError("Lease duration must be positive and finite")
        if max_batch < 1 or max_batch > 2 or not (1 <= len(task_ids) <= max_batch):
            raise ValueError("Batch width out of supported range")
        if len(set(task_ids)) != len(task_ids):
            raise ValueError("Batch task IDs must be unique")
        if pair_kind not in {"idea", "critique", "audit"}:
            raise ValueError("Unsupported batch pair kind")
        self.reap_expired()
        now = self._now()
        with self._connection(write=True) as db:
            shared = db.execute("SELECT receipt FROM controller WHERE singleton=1").fetchone()
            if shared is None or self.max_active != 1:
                raise ConflictError("Batch dispatch requires a registered shared controller with max_active=1")
            controller_receipt = LaneReceipt.model_validate_json(shared["receipt"])
            if db.execute("SELECT 1 FROM attempts WHERE active = 1 LIMIT 1").fetchone():
                raise NotReadyError("Native controller has an active attempt")
            if self._has_active_batch(db):
                raise NotReadyError("Native controller already has an open batch")
            rows = [self._row(db, task_id) for task_id in task_ids]
            lanes = set()
            member_specs = []
            for ordinal, row in enumerate(rows):
                if row["state"] not in ("READY", "WAITING_QUOTA") or (
                    row["retry_after"] is not None and row["retry_after"] > now
                ):
                    raise NotReadyError("Batch member task is not ready")
                if row["lane"] in lanes:
                    raise ConflictError("Batch members must occupy distinct lanes")
                lanes.add(row["lane"])
                payload = json.loads(row["payload"])
                hashes = payload.get("hashes", {})
                if row["kind"] != pair_kind:
                    raise ConflictError("Batch member kind mismatch")
                if pair_kind in {"idea", "critique"}:
                    if payload.get("round_id") != group_key:
                        raise ConflictError("Batch members must belong to the same research round")
                elif f"{payload.get('hid')}:{hashes.get('candidate_id')}" != group_key:
                    raise ConflictError("Batch audit members must bind the same candidate")
                if hashes.get("workflow_sha256") != workflow_sha256:
                    raise ConflictError("Batch member workflow hash mismatch")
                profile_sha = hashes.get("worker_profile_sha256")
                if not profile_sha:
                    raise ConflictError("Batch member lacks worker_profile_sha256")
                number = db.execute("SELECT count(*) FROM attempts WHERE task_id = ?", (row["task_id"],)).fetchone()[0] + 1
                attempt_id, token = f"attempt-{uuid4().hex}", uuid4().hex
                member_specs.append((ordinal, row, number, attempt_id, token, profile_sha))
            batch_id = f"batch-{uuid4().hex}"
            nonce = uuid4().hex
            manifest = BatchManifest(
                batch_id=batch_id,
                controller_id=controller_receipt.conversation_id,
                acceptance_sha256=acceptance_sha256,
                source_hash=source_hash,
                workflow_sha256=workflow_sha256,
                invocation_nonce=nonce,
                pair_kind=pair_kind,
                group_key=group_key,
                members=[
                    BatchMemberContract(
                        ordinal=ordinal,
                        task_id=row["task_id"],
                        attempt_id=attempt_id,
                        lane=row["lane"],
                        task_file=f"inbox/{row['task_id']}/{attempt_id}/task.json",
                        payload_hash=row["payload_hash"],
                        workflow_sha256=workflow_sha256,
                        worker_profile_sha256=profile_sha,
                    )
                    for ordinal, row, _, attempt_id, _, profile_sha in member_specs
                ],
            )
            manifest_dump = manifest.model_dump()
            manifest_encoded = canonical_json(manifest_dump)
            manifest_hash = json_hash(manifest_dump)
            db.execute(
                """INSERT INTO dispatch_batches (
                       batch_id, controller_id, state, active, manifest_hash, invocation_nonce,
                       pair_kind, group_key, manifest, created_at, updated_at
                   ) VALUES (?, ?, 'RESERVED', 1, ?, ?, ?, ?, ?, ?, ?)""",
                (batch_id, controller_receipt.conversation_id, manifest_hash, nonce,
                 pair_kind, group_key, manifest_encoded, now, now),
            )
            attempts = []
            for ordinal, row, number, attempt_id, token, _ in member_specs:
                db.execute(
                    """INSERT INTO attempts (attempt_id, task_id, lane, number, lease_token,
                       lease_until, payload_hash, lane_receipt, state, active, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'DISPATCHED', 1, ?, ?)""",
                    (attempt_id, row["task_id"], row["lane"], number, token, now + lease_seconds,
                     row["payload_hash"], shared["receipt"], now, now),
                )
                db.execute(
                    """UPDATE jobs SET state='DISPATCHED', attempt_id=?, updated_at=?,
                       retry_after=NULL, resume_state=NULL, reason=NULL WHERE task_id=?""",
                    (attempt_id, now, row["task_id"]),
                )
                db.execute(
                    """INSERT INTO batch_members (batch_id, ordinal, task_id, attempt_id, lane, payload_hash)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (batch_id, ordinal, row["task_id"], attempt_id, row["lane"], row["payload_hash"]),
                )
                attempts.append(self._attempt(db.execute("SELECT * FROM attempts WHERE attempt_id=?", (attempt_id,)).fetchone()))
            batch = self._batch(db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone())
            return batch, attempts

    def mark_batch_send_intent(self, batch_id: str) -> DispatchBatch:
        TypeAdapter(SafeId).validate_python(batch_id)
        now = self._now()
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone()
            if row is None:
                raise QueueError(f"Unknown batch: {batch_id}")
            if row["state"] == "SEND_INTENT" and row["active"]:
                return self._batch(row)
            if not row["active"] or row["state"] != "RESERVED":
                raise ConflictError("Batch send intent requires an active RESERVED batch")
            db.execute("UPDATE dispatch_batches SET state='SEND_INTENT', updated_at=? WHERE batch_id=?", (now, batch_id))
            return self._batch(db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone())

    def mark_batch_inflight(self, batch_id: str) -> DispatchBatch:
        TypeAdapter(SafeId).validate_python(batch_id)
        now = self._now()
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone()
            if row is None:
                raise QueueError(f"Unknown batch: {batch_id}")
            if row["state"] == "INFLIGHT" and row["active"]:
                return self._batch(row)
            if not row["active"] or row["state"] != "SEND_INTENT":
                raise ConflictError("Batch inflight transition requires an active SEND_INTENT batch")
            db.execute("UPDATE dispatch_batches SET state='INFLIGHT', updated_at=? WHERE batch_id=?", (now, batch_id))
            members = db.execute("SELECT task_id, attempt_id FROM batch_members WHERE batch_id=?", (batch_id,)).fetchall()
            for member in members:
                attempt = db.execute("SELECT state, active, invalidated, result_hash FROM attempts WHERE attempt_id=?",
                                     (member["attempt_id"],)).fetchone()
                if attempt and attempt["active"] and not attempt["invalidated"] and not attempt["result_hash"] and attempt["state"] == "DISPATCHED":
                    db.execute("UPDATE attempts SET state='RUNNING', updated_at=? WHERE attempt_id=?",
                               (now, member["attempt_id"]))
                    db.execute("UPDATE jobs SET state='RUNNING', updated_at=? WHERE task_id=? AND state='DISPATCHED'",
                               (now, member["task_id"]))
            return self._batch(db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone())

    def mark_batch_reconciling(self, batch_id: str, reason: str) -> DispatchBatch:
        TypeAdapter(SafeId).validate_python(batch_id)
        now = self._now()
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone()
            if row is None:
                raise QueueError(f"Unknown batch: {batch_id}")
            if not row["active"] or row["state"] not in ("SEND_INTENT", "INFLIGHT", "RECONCILING"):
                raise ConflictError("Only active post-intent batches can enter reconciliation")
            db.execute("UPDATE dispatch_batches SET state='RECONCILING', reason=?, updated_at=? WHERE batch_id=?",
                       (reason, now, batch_id))
            return self._batch(db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone())

    def abort_batch_unsent(self, batch_id: str, reason: str) -> DispatchBatch:
        TypeAdapter(SafeId).validate_python(batch_id)
        now = self._now()
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone()
            if row is None:
                raise QueueError(f"Unknown batch: {batch_id}")
            if row["state"] == "ABORTED_UNSENT" and not row["active"]:
                return self._batch(row)
            if not row["active"] or row["state"] != "RESERVED":
                raise ConflictError("Cannot abort a batch as unsent after send intent")
            members = db.execute("SELECT task_id, attempt_id FROM batch_members WHERE batch_id=?", (batch_id,)).fetchall()
            for member in members:
                db.execute(
                    "UPDATE attempts SET active=0, invalidated=1, state='ABORTED_UNSENT', updated_at=? WHERE attempt_id=?",
                    (now, member["attempt_id"]),
                )
                db.execute(
                    "UPDATE jobs SET state='READY', attempt_id=NULL, reason=?, updated_at=? WHERE task_id=? AND attempt_id=?",
                    (reason, now, member["task_id"], member["attempt_id"]),
                )
            db.execute(
                "UPDATE dispatch_batches SET state='ABORTED_UNSENT', active=0, reason=?, updated_at=? WHERE batch_id=?",
                (reason, now, batch_id),
            )
            return self._batch(db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone())

    def close_batch(self, batch_id: str, receipt: BatchReceipt | dict[str, Any]) -> DispatchBatch:
        TypeAdapter(SafeId).validate_python(batch_id)
        evidence = BatchReceipt.model_validate(receipt)
        encoded = canonical_json(evidence.model_dump())
        now = self._now()
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone()
            if row is None:
                raise QueueError(f"Unknown batch: {batch_id}")
            if row["state"] == "CLOSED" and not row["active"]:
                if row["close_evidence"] != encoded:
                    raise ConflictError("Conflicting batch close evidence")
                return self._batch(row)
            if not row["active"] or row["state"] not in ("SEND_INTENT", "INFLIGHT", "RECONCILING"):
                raise ConflictError("Batch is not open for closing")
            manifest = json.loads(row["manifest"])
            if (evidence.batch_id != batch_id
                    or evidence.manifest_hash != row["manifest_hash"]
                    or evidence.controller_id != row["controller_id"]
                    or evidence.invocation_nonce != row["invocation_nonce"]
                    or evidence.source_hash != manifest["source_hash"]
                    or evidence.workflow_sha256 != manifest["workflow_sha256"]):
                raise ConflictError("Batch receipt identity mismatch")
            members = db.execute(
                "SELECT ordinal, task_id, attempt_id, lane, payload_hash FROM batch_members WHERE batch_id=? ORDER BY ordinal",
                (batch_id,),
            ).fetchall()
            if len(evidence.members) != len(members):
                raise ConflictError("Batch receipt member count mismatch")
            for db_member, rec_member in zip(members, evidence.members, strict=True):
                if (rec_member.ordinal != db_member["ordinal"]
                        or rec_member.task_id != db_member["task_id"]
                        or rec_member.attempt_id != db_member["attempt_id"]
                        or rec_member.lane != db_member["lane"]
                        or rec_member.payload_hash != db_member["payload_hash"]):
                    raise ConflictError("Batch receipt member identity mismatch")
                attempt = db.execute(
                    "SELECT active, invalidated, terminal_state, result_hash FROM attempts WHERE attempt_id=?",
                    (db_member["attempt_id"],),
                ).fetchone()
                if attempt is None or attempt["active"] or attempt["terminal_state"] != rec_member.terminal_state:
                    raise ConflictError("All batch members must have confirmed matching terminal states before closing")
                if rec_member.terminal_state == "completed" and not attempt["invalidated"] and not attempt["result_hash"]:
                    raise ConflictError("Completed batch member lacks a durable result in queue")
            db.execute(
                "UPDATE dispatch_batches SET state='CLOSED', active=0, close_evidence=?, updated_at=? WHERE batch_id=?",
                (encoded, now, batch_id),
            )
            return self._batch(db.execute("SELECT * FROM dispatch_batches WHERE batch_id=?", (batch_id,)).fetchone())

    def get_attempt(self, attempt_id: str) -> Attempt:
        TypeAdapter(SafeId).validate_python(attempt_id)
        with self._connection() as db:
            row = db.execute("SELECT * FROM attempts WHERE attempt_id=?", (attempt_id,)).fetchone()
            if row is None:
                raise QueueError("Unknown attempt")
            return self._attempt(row)

    def _authenticated(self, db: sqlite3.Connection, task_id: str, attempt_id: str,
                       lease_token: str) -> tuple[sqlite3.Row, sqlite3.Row]:
        job = self._row(db, task_id)
        attempt = db.execute("SELECT * FROM attempts WHERE attempt_id=? AND task_id=?", (attempt_id, task_id)).fetchone()
        if (attempt is None or job["attempt_id"] != attempt_id or attempt["invalidated"]
                or not hmac.compare_digest(attempt["lease_token"], lease_token)):
            raise StaleAttemptError("Unknown, superseded, cancelled or unauthenticated attempt")
        return job, attempt

    def heartbeat(self, task_id: str, attempt_id: str, lease_token: str,
                  *, lease_seconds: float = 300) -> Attempt:
        if not math.isfinite(lease_seconds) or lease_seconds <= 0:
            raise ValueError("Lease duration must be positive and finite")
        self.reap_expired()
        now = self._now()
        with self._connection(write=True) as db:
            job, attempt = self._authenticated(db, task_id, attempt_id, lease_token)
            if not attempt["active"] or attempt["lease_until"] <= now or attempt["result_hash"]:
                raise StaleAttemptError("Attempt is no longer executing within its lease")
            db.execute("UPDATE attempts SET lease_until=?, updated_at=? WHERE attempt_id=?",
                       (now + lease_seconds, now, attempt_id))
            return self._attempt(db.execute("SELECT * FROM attempts WHERE attempt_id=?", (attempt_id,)).fetchone())

    def mark_running(self, task_id: str, attempt_id: str, lease_token: str) -> Job:
        self.reap_expired()
        with self._connection(write=True) as db:
            job, attempt = self._authenticated(db, task_id, attempt_id, lease_token)
            if not attempt["active"] or attempt["lease_until"] <= self._now() or attempt["result_hash"]:
                raise StaleAttemptError("Attempt cannot start running")
            db.execute("UPDATE attempts SET state='RUNNING', updated_at=? WHERE attempt_id=?", (self._now(), attempt_id))
            db.execute("UPDATE jobs SET state='RUNNING', updated_at=? WHERE task_id=?", (self._now(), task_id))
            return self._job(self._row(db, task_id))

    def submit_result(self, task_id: str, attempt_id: str, lease_token: str,
                      result: ResultEnvelope | dict[str, Any]) -> Job:
        result = ResultEnvelope.model_validate(result)
        encoded = canonical_json(result.model_dump())
        digest = json_hash(result.model_dump())
        self.reap_expired()
        with self._connection(write=True) as db:
            job, attempt = self._authenticated(db, task_id, attempt_id, lease_token)
            if (result.task_id != task_id or result.attempt_id != attempt_id
                    or result.payload_hash != job["payload_hash"]
                    or result.hashes != json.loads(job["payload"])["hashes"]):
                raise ConflictError("Result does not match the immutable task envelope")
            if attempt["result_hash"]:
                if attempt["result_hash"] != digest:
                    raise ConflictError("Attempt already delivered a different result")
                return self._job(job)
            completed = attempt["terminal_state"] == "completed"
            if not completed and (not attempt["active"] or attempt["lease_until"] <= self._now()):
                raise StaleAttemptError("Late attempt result")
            db.execute("UPDATE attempts SET result=?, result_hash=?, state='RESULT_READY', updated_at=? WHERE attempt_id=?",
                       (encoded, digest, self._now(), attempt_id))
            db.execute("UPDATE jobs SET state='RESULT_READY', updated_at=? WHERE task_id=?", (self._now(), task_id))
            return self._job(self._row(db, task_id))

    def confirm_terminal(self, task_id: str, attempt_id: str,
                         evidence: TerminalEvidence | dict[str, Any]) -> Job:
        evidence = TerminalEvidence.model_validate(evidence)
        encoded = canonical_json(evidence.model_dump())
        self.reap_expired()
        with self._connection(write=True) as db:
            job = self._row(db, task_id)
            attempt = db.execute("SELECT * FROM attempts WHERE attempt_id=? AND task_id=?", (attempt_id, task_id)).fetchone()
            if (attempt is None or evidence.task_id != task_id or evidence.attempt_id != attempt_id
                    or evidence.payload_hash != attempt["payload_hash"]):
                raise ConflictError("Terminal evidence does not identify this attempt")
            expected_workflow = json.loads(job["payload"])["hashes"].get("workflow_sha256")
            if evidence.source == "agy_cli":
                if attempt["backend"] != "agy_cli":
                    raise ConflictError("CLI terminal evidence requires an agy_cli attempt")
                attempt_meta = json.loads(attempt["attempt_metadata"] or "{}")
                if attempt_meta.get("profile_sha256") and evidence.metadata.get("cli_profile_sha256") != attempt_meta["profile_sha256"]:
                    raise ConflictError("CLI terminal evidence profile hash mismatch")
                if attempt_meta.get("runner_sha256") and evidence.metadata.get("cli_runner_sha256") != attempt_meta["runner_sha256"]:
                    raise ConflictError("CLI terminal evidence runner hash mismatch")
            elif expected_workflow and evidence.workflow_sha256 != expected_workflow:
                raise ConflictError("Terminal evidence has a different workflow identity")
            if attempt["terminal_evidence"]:
                if attempt["terminal_evidence"] != encoded:
                    raise ConflictError("Conflicting terminal evidence")
                return self._job(job)
            if job["attempt_id"] != attempt_id:
                raise StaleAttemptError("Terminal evidence is for a superseded attempt")
            invalidated = bool(attempt["invalidated"]) or evidence.terminal_state != "completed"
            db.execute("""UPDATE attempts SET active=0, invalidated=?, terminal_evidence=?,
                          terminal_state=?, state='TERMINATED', updated_at=? WHERE attempt_id=?""",
                       (int(invalidated), encoded, evidence.terminal_state, self._now(), attempt_id))
            if invalidated:
                target = job["resume_state"] or "READY"
                db.execute("UPDATE jobs SET state=?, resume_state=NULL, updated_at=? WHERE task_id=?",
                           (target, self._now(), task_id))
            return self._job(self._row(db, task_id))

    def record_backend_fallback(
        self,
        task_id: str,
        attempt_id: str,
        evidence: TerminalEvidence | dict[str, Any],
        reason: str,
    ) -> Job:
        raw = evidence.model_dump() if isinstance(evidence, TerminalEvidence) else dict(evidence)
        meta = dict(raw.get("metadata") or {})
        meta["fallback_exempt"] = True
        raw["metadata"] = meta
        validated = TerminalEvidence.model_validate(raw)
        if validated.source != "agy_cli" or validated.terminal_state == "completed":
            raise ConflictError("Backend fallback requires failed agy_cli terminal evidence")
        encoded = canonical_json(validated.model_dump())
        self.reap_expired()
        now = self._now()
        with self._connection(write=True) as db:
            job = self._row(db, task_id)
            attempt = db.execute("SELECT * FROM attempts WHERE attempt_id=? AND task_id=?", (attempt_id, task_id)).fetchone()
            if (attempt is None or validated.task_id != task_id or validated.attempt_id != attempt_id
                    or validated.payload_hash != attempt["payload_hash"] or attempt["backend"] != "agy_cli"):
                raise ConflictError("Fallback terminal evidence does not identify this agy_cli attempt")
            attempt_meta = json.loads(attempt["attempt_metadata"] or "{}")
            if attempt_meta.get("profile_sha256") and validated.metadata.get("cli_profile_sha256") != attempt_meta["profile_sha256"]:
                raise ConflictError("CLI terminal evidence profile hash mismatch")
            if attempt_meta.get("runner_sha256") and validated.metadata.get("cli_runner_sha256") != attempt_meta["runner_sha256"]:
                raise ConflictError("CLI terminal evidence runner hash mismatch")
            if job["attempt_id"] != attempt_id:
                raise StaleAttemptError("Fallback terminal evidence is for a superseded attempt")
            if attempt["terminal_evidence"] and attempt["terminal_evidence"] != encoded:
                raise ConflictError("Conflicting terminal evidence")
            db.execute("""UPDATE attempts SET active=0, invalidated=1, terminal_evidence=?,
                          terminal_state=?, state='TERMINATED', updated_at=? WHERE attempt_id=?""",
                       (encoded, validated.terminal_state, now, attempt_id))
            if job["last_fallback_attempt_id"] == attempt_id:
                db.execute("""UPDATE jobs SET state='READY', retry_after=NULL, resume_state=NULL,
                              preferred_backend='native', reason=?, updated_at=? WHERE task_id=?""",
                           (reason, now, task_id))
            else:
                db.execute("""UPDATE jobs SET state='READY', retry_after=NULL, resume_state=NULL,
                              preferred_backend='native', fallback_count=fallback_count + 1,
                              last_fallback_attempt_id=?, reason=?, updated_at=? WHERE task_id=?""",
                           (attempt_id, reason, now, task_id))
            return self._job(self._row(db, task_id))

    def reap_expired(self) -> list[Job]:
        now = self._now()
        with self._connection(write=True) as db:
            rows = db.execute("""SELECT a.*, j.state AS job_state FROM attempts a JOIN jobs j ON a.task_id=j.task_id
                WHERE a.active=1 AND a.lease_until<=? AND a.state!='WAITING_NATIVE_TERMINATION'""", (now,)).fetchall()
            for row in rows:
                db.execute("""UPDATE attempts SET state='WAITING_NATIVE_TERMINATION',
                              invalidated=?, updated_at=? WHERE attempt_id=?""",
                           (int(row["invalidated"] or not row["result_hash"]), now, row["attempt_id"]))
                if not row["result_hash"] or row["invalidated"]:
                    db.execute("""UPDATE jobs SET state='WAITING_NATIVE_TERMINATION', updated_at=?,
                                  resume_state=coalesce(resume_state, 'READY'),
                                  reason='Native lease expired; explicit terminal evidence required' WHERE task_id=?""",
                               (now, row["task_id"]))
            return [self._job(self._row(db, row["task_id"])) for row in rows]

    def defer(self, task_id: str, state: str, reason: str,
              retry_after: float | None = None) -> Job:
        if state not in ("READY", "WAITING_QUOTA", "WAITING_NATIVE_TERMINATION", "FAILED"):
            raise ValueError("Unsupported deferred state")
        if retry_after is not None and not math.isfinite(retry_after):
            raise ValueError("retry_after must be a finite Unix timestamp")
        with self._connection(write=True) as db:
            job = self._row(db, task_id)
            if job["state"] in ("APPLYING", "DONE") or job["state"] == "RESULT_READY" and state != "FAILED":
                raise ConflictError("A durable result must be applied or explicitly rejected before application")
            attempt = db.execute("SELECT * FROM attempts WHERE attempt_id=?", (job["attempt_id"],)).fetchone()
            active = attempt is not None and bool(attempt["active"])
            if state == "WAITING_NATIVE_TERMINATION" and not active:
                raise NotReadyError("No live attempt requires native termination")
            if attempt:
                db.execute("UPDATE attempts SET invalidated=1, updated_at=? WHERE attempt_id=?", (self._now(), attempt["attempt_id"]))
            target = "WAITING_NATIVE_TERMINATION" if active else state
            resume = ("READY" if state == "WAITING_NATIVE_TERMINATION" else state) if active else None
            db.execute("UPDATE jobs SET state=?, reason=?, retry_after=?, resume_state=?, updated_at=? WHERE task_id=?",
                       (target, reason, retry_after, resume, self._now(), task_id))
            return self._job(self._row(db, task_id))

    def cancel(self, task_id: str, reason: str = "Cancelled") -> Job:
        return self.defer(task_id, "FAILED", reason)

    def reject_result(self, task_id: str, reason: str) -> Job:
        return self.defer(task_id, "FAILED", reason)

    def get_result(self, task_id: str) -> dict[str, Any]:
        with self._connection() as db:
            job = self._row(db, task_id)
            row = db.execute("SELECT result, invalidated FROM attempts WHERE attempt_id=?", (job["attempt_id"],)).fetchone()
            if row is None or row["result"] is None or row["invalidated"]:
                raise NotReadyError("Task has no valid submitted result")
            return json.loads(row["result"])

    def next_result(self) -> Job | None:
        with self._connection() as db:
            rows = db.execute("""SELECT j.* FROM jobs j JOIN attempts a ON j.attempt_id=a.attempt_id
                WHERE j.state IN ('RESULT_READY', 'APPLYING') AND a.invalidated=0
                AND a.terminal_state='completed' AND a.result IS NOT NULL
                ORDER BY j.created_at, j.rowid""").fetchall()
            for row in rows:
                member = db.execute(
                    "SELECT batch_id, ordinal FROM batch_members WHERE attempt_id=?",
                    (row["attempt_id"],),
                ).fetchone()
                if member is not None and member["ordinal"] > 0:
                    earlier = db.execute(
                        """SELECT j.state AS job_state, a.active, a.invalidated, a.terminal_state
                           FROM batch_members bm
                           JOIN jobs j ON bm.task_id = j.task_id
                           JOIN attempts a ON bm.attempt_id = a.attempt_id
                           WHERE bm.batch_id = ? AND bm.ordinal < ?
                           ORDER BY bm.ordinal""",
                        (member["batch_id"], member["ordinal"]),
                    ).fetchall()
                    blocked = False
                    for prev in earlier:
                        if prev["job_state"] in ("DONE", "FAILED"):
                            continue
                        if not prev["active"] and prev["invalidated"] and prev["terminal_state"] is not None:
                            continue
                        blocked = True
                        break
                    if blocked:
                        continue
                return self._job(row)
            return None

    def get_apply(self, task_id: str) -> ApplyReceipt | None:
        with self._connection() as db:
            row = db.execute("SELECT * FROM apply_journal WHERE task_id=?", (task_id,)).fetchone()
            return self._apply(row) if row else None

    def begin_apply(self, task_id: str) -> ApplyReceipt:
        with self._connection(write=True) as db:
            job = self._row(db, task_id)
            attempt = db.execute("SELECT * FROM attempts WHERE attempt_id=?", (job["attempt_id"],)).fetchone()
            if (job["state"] not in ("RESULT_READY", "APPLYING", "DONE") or attempt is None
                    or not attempt["result_hash"] or attempt["invalidated"] or attempt["terminal_state"] != "completed"):
                raise NotReadyError("A valid result and confirmed native completion are required")
            row = db.execute("SELECT * FROM apply_journal WHERE task_id=?", (task_id,)).fetchone()
            if row:
                if row["result_hash"] != attempt["result_hash"]:
                    raise ConflictError("Apply journal belongs to a different result")
                return self._apply(row)
            now = self._now()
            db.execute("""INSERT INTO apply_journal (task_id, result_hash, state, started_at, updated_at)
                          VALUES (?, ?, 'APPLYING', ?, ?)""", (task_id, attempt["result_hash"], now, now))
            db.execute("UPDATE jobs SET state='APPLYING', updated_at=? WHERE task_id=?", (now, task_id))
            return self._apply(db.execute("SELECT * FROM apply_journal WHERE task_id=?", (task_id,)).fetchone())

    def record_apply_step(self, task_id: str, step: str, receipt: dict[str, Any]) -> ApplyReceipt:
        if not step:
            raise ValueError("Apply step requires a name")
        canonical_json(receipt)
        self.begin_apply(task_id)
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM apply_journal WHERE task_id=?", (task_id,)).fetchone()
            steps = json.loads(row["steps"])
            if step in steps:
                if canonical_json(steps[step]) != canonical_json(receipt):
                    raise ConflictError("Apply step already has a different receipt")
                return self._apply(row)
            if row["state"] == "DONE":
                raise ConflictError("Cannot add steps to a completed apply journal")
            steps[step] = receipt
            db.execute("UPDATE apply_journal SET steps=?, updated_at=? WHERE task_id=?", (canonical_json(steps), self._now(), task_id))
            return self._apply(db.execute("SELECT * FROM apply_journal WHERE task_id=?", (task_id,)).fetchone())

    def mark_applied(self, task_id: str, receipt: dict[str, Any]) -> Job:
        encoded = canonical_json(receipt)
        self.begin_apply(task_id)
        with self._connection(write=True) as db:
            row = db.execute("SELECT * FROM apply_journal WHERE task_id=?", (task_id,)).fetchone()
            if row["state"] == "DONE":
                if row["receipt"] != encoded:
                    raise ConflictError("Task already has a different application receipt")
                return self._job(self._row(db, task_id))
            now = self._now()
            db.execute("UPDATE apply_journal SET state='DONE', receipt=?, updated_at=? WHERE task_id=?", (encoded, now, task_id))
            db.execute("UPDATE jobs SET state='DONE', updated_at=? WHERE task_id=?", (now, task_id))
            return self._job(self._row(db, task_id))

    def status(self) -> dict[str, Any]:
        with self._connection() as db:
            counts = dict.fromkeys(STATES, 0)
            counts.update({row["state"]: row["n"] for row in db.execute("SELECT state, count(*) AS n FROM jobs GROUP BY state")})
            active = {row["lane"]: row["attempt_id"] for row in db.execute("SELECT lane, attempt_id FROM attempts WHERE active=1")}
            batch_row = db.execute("SELECT * FROM dispatch_batches WHERE active=1 LIMIT 1").fetchone()
            active_batch = self._batch_summary(batch_row)
            return {
                "counts": counts,
                "active_lanes": active,
                "active_batch": active_batch,
                "controller_busy": bool(active or active_batch is not None),
                "max_active": self.max_active,
                "total": sum(counts.values()),
            }
