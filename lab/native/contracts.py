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
    source: Literal["workflow_return", "native_metadata", "operator_verified"]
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


class ApplyReceipt(NativeContract):
    task_id: SafeId
    result_hash: Digest
    state: Literal["APPLYING", "DONE"]
    started_at: float
    updated_at: float
    steps: dict[str, Any] = Field(default_factory=dict)
    receipt: dict[str, Any] | None = None
