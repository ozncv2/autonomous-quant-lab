import hashlib
import json
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


LaneName = Literal[
    "analysis-carbon", "analysis-neon", "developer-neon",
    "audit-carbon", "audit-neon", "data-neon",
]
LANES = (
    "analysis-carbon", "analysis-neon", "developer-neon",
    "audit-carbon", "audit-neon", "data-neon",
)
TaskState = Literal[
    "READY", "DISPATCHED", "RUNNING", "RESULT_READY", "APPLYING", "DONE",
    "WAITING_QUOTA", "WAITING_NATIVE_TERMINATION", "FAILED",
]
STATES = (
    "READY", "DISPATCHED", "RUNNING", "RESULT_READY", "APPLYING", "DONE",
    "WAITING_QUOTA", "WAITING_NATIVE_TERMINATION", "FAILED",
)
SafeId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Nonempty = Annotated[str, Field(min_length=1)]


def canonical_json(value: Any) -> str:
    def check(item: Any) -> None:
        if isinstance(item, dict):
            if any(not isinstance(key, str) for key in item):
                raise ValueError("JSON object keys must be strings")
            for child in item.values():
                check(child)
        elif isinstance(item, list):
            for child in item:
                check(child)
        elif item is not None and type(item) not in (str, int, float, bool):
            raise ValueError("Only JSON values are accepted")

    check(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def json_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


class NativeContract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class TaskPayload(BaseModel):
    model_config = ConfigDict(extra="allow", strict=True, frozen=True)
    prompt: Nonempty
    output_schema: dict[str, Any]
    role: Nonempty
    hashes: dict[str, str]


class LaneReceipt(NativeContract):
    conversation_id: Nonempty
    expected_model: Nonempty
    expected_effort: Nonempty
    observed_model: Nonempty
    observed_effort: Nonempty
    custom_agent: Literal[False]
    source: Literal["native_metadata", "operator_verified", "self_reported", "workflow_return"]
    identity_policy: Literal["exact", "controller_inherit"] = "exact"
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def matching_identity(self) -> Self:
        if self.identity_policy == "controller_inherit":
            if self.source != "workflow_return" or (self.expected_model, self.expected_effort) != ("inherit", "inherit"):
                raise ValueError("Controller inheritance requires a real native workflow return")
            if self.metadata.get("execution_mode") != "controller" or not self.metadata.get("acceptance_sha256"):
                raise ValueError("Controller inheritance requires its acceptance identity")
            canonical_json(self.metadata)
            return self
        if self.source == "workflow_return":
            raise ValueError("A workflow return cannot verify an exact model or effort")
        if self.expected_model.strip().casefold() != self.observed_model.strip().casefold():
            raise ValueError("Observed model does not match the registered expectation")
        if self.expected_effort.strip().casefold() != self.observed_effort.strip().casefold():
            raise ValueError("Observed effort does not match the registered expectation")
        canonical_json(self.metadata)
        return self


class TerminalEvidence(NativeContract):
    source: Literal["workflow_return", "native_metadata", "operator_verified", "agy_cli"]
    task_id: SafeId
    attempt_id: SafeId
    payload_hash: Digest
    terminal_state: Literal["completed", "failed", "cancelled", "not_started"]
    workflow_sha256: Digest | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def workflow_identity(self) -> Self:
        if self.source == "workflow_return" and self.workflow_sha256 is None:
            raise ValueError("Workflow return evidence requires workflow_sha256")
        if self.source == "agy_cli":
            if self.workflow_sha256 is not None:
                raise ValueError("CLI evidence must not claim a native workflow_sha256")
            if self.metadata.get("backend") != "agy_cli":
                raise ValueError("CLI terminal evidence requires metadata.backend=agy_cli")
            for key in ("cli_profile", "cli_profile_sha256", "cli_runner_sha256"):
                value = self.metadata.get(key)
                if not isinstance(value, str) or not value:
                    raise ValueError(f"CLI terminal evidence requires metadata.{key}")
            if self.terminal_state == "completed":
                for key in ("conversation_id", "observed_model", "result_sha256"):
                    value = self.metadata.get(key)
                    if not isinstance(value, str) or not value:
                        raise ValueError(f"Completed CLI terminal evidence requires metadata.{key}")
        canonical_json(self.metadata)
        return self


class ResultEnvelope(NativeContract):
    task_id: SafeId
    attempt_id: SafeId
    payload_hash: Digest
    hashes: dict[str, str]
    output: dict[str, Any]


class Job(NativeContract):
    task_id: SafeId
    kind: Nonempty
    lane: LaneName
    dedupe_key: Nonempty
    payload: dict[str, Any]
    payload_hash: Digest
    state: TaskState
    created_at: float
    updated_at: float
    retry_after: float | None = None
    reason: str | None = None
    attempt_id: SafeId | None = None


class Attempt(NativeContract):
    attempt_id: SafeId
    task_id: SafeId
    lane: LaneName
    number: int
    lease_token: Nonempty
    lease_until: float
    payload_hash: Digest
    lane_receipt: LaneReceipt
    state: str
    active: bool
    invalidated: bool
    result_hash: Digest | None = None
    terminal_evidence: TerminalEvidence | None = None
    backend: Literal["native", "agy_cli"] = "native"
    attempt_metadata: dict[str, Any] = Field(default_factory=dict)


class ApplyReceipt(NativeContract):
    task_id: SafeId
    result_hash: Digest
    state: Literal["APPLYING", "DONE"]
    started_at: float
    updated_at: float
    steps: dict[str, Any] = Field(default_factory=dict)
    receipt: dict[str, Any] | None = None


BatchState = Literal[
    "RESERVED", "SEND_INTENT", "INFLIGHT", "RECONCILING", "CLOSED", "ABORTED_UNSENT",
]
BATCH_STATES = (
    "RESERVED", "SEND_INTENT", "INFLIGHT", "RECONCILING", "CLOSED", "ABORTED_UNSENT",
)


class BatchMemberContract(NativeContract):
    ordinal: int = Field(ge=0)
    task_id: SafeId
    attempt_id: SafeId
    lane: LaneName
    task_file: Nonempty
    payload_hash: Digest
    workflow_sha256: Digest
    worker_profile_sha256: Digest


class BatchManifest(NativeContract):
    version: Literal[1] = 1
    batch_id: SafeId
    controller_id: Nonempty
    acceptance_sha256: Digest
    source_hash: Digest
    workflow_sha256: Digest
    invocation_nonce: Nonempty
    pair_kind: Literal["idea", "critique", "audit"]
    group_key: Nonempty
    members: list[BatchMemberContract]

    @model_validator(mode="after")
    def valid_members(self) -> Self:
        if not 1 <= len(self.members) <= 2:
            raise ValueError("Batch manifest requires one or two members")
        if [item.ordinal for item in self.members] != list(range(len(self.members))):
            raise ValueError("Batch member ordinals must be sequential from zero")
        if len({item.task_id for item in self.members}) != len(self.members):
            raise ValueError("Batch member task IDs must be unique")
        if len({item.attempt_id for item in self.members}) != len(self.members):
            raise ValueError("Batch member attempt IDs must be unique")
        if len({item.lane for item in self.members}) != len(self.members):
            raise ValueError("Batch members must occupy distinct lanes")
        if any(item.workflow_sha256 != self.workflow_sha256 for item in self.members):
            raise ValueError("Batch member workflow hash mismatch")
        return self


class BatchMemberReceipt(NativeContract):
    ordinal: int = Field(ge=0)
    task_id: SafeId
    attempt_id: SafeId
    lane: LaneName
    payload_hash: Digest
    terminal_state: Literal["completed", "failed", "cancelled", "not_started"]
    receipt_sha256: Digest
    result_sha256: Digest | None = None

    @model_validator(mode="after")
    def completed_has_result(self) -> Self:
        if self.terminal_state == "completed" and self.result_sha256 is None:
            raise ValueError("Completed batch member receipt requires result_sha256")
        return self


class BatchReceipt(NativeContract):
    version: Literal[1] = 1
    source: Literal["workflow_return", "native_metadata", "operator_verified"]
    batch_id: SafeId
    manifest_hash: Digest
    controller_id: Nonempty
    source_hash: Digest
    workflow_sha256: Digest
    invocation_nonce: Nonempty
    members: list[BatchMemberReceipt]
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def valid_receipt(self) -> Self:
        if not 1 <= len(self.members) <= 2:
            raise ValueError("Batch receipt requires one or two members")
        if [item.ordinal for item in self.members] != list(range(len(self.members))):
            raise ValueError("Batch receipt member ordinals must be sequential from zero")
        if len({item.task_id for item in self.members}) != len(self.members):
            raise ValueError("Batch receipt task IDs must be unique")
        if len({item.attempt_id for item in self.members}) != len(self.members):
            raise ValueError("Batch receipt attempt IDs must be unique")
        if len({item.lane for item in self.members}) != len(self.members):
            raise ValueError("Batch receipt lanes must be unique")
        canonical_json(self.metadata)
        return self


class DispatchBatch(NativeContract):
    batch_id: SafeId
    controller_id: Nonempty
    state: BatchState
    active: bool
    manifest_hash: Digest
    invocation_nonce: Nonempty
    pair_kind: Nonempty
    group_key: Nonempty
    manifest: dict[str, Any]
    created_at: float
    updated_at: float
    close_evidence: dict[str, Any] | None = None
    reason: str | None = None
