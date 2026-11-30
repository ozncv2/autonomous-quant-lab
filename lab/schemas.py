"""Version-zero data contracts shared by all future research actors."""

from datetime import datetime
from math import isfinite, prod
import re
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from lab.timeutil import as_utc


Family = Literal[
    "trend", "mean_reversion", "breakout", "carry_funding", "basis", "liquidation",
    "open_interest", "positioning", "order_flow", "volatility", "cross_sectional",
    "seasonality", "pairs", "event", "other",
]
HypothesisStatus = Literal[
    "draft", "spec_ready", "needs_clarification", "implemented", "gate_failed",
    "gate_passed", "audit_passed", "audit_failed", "holdout_test", "accepted",
    "rejected", "killed", "parked", "qualified_historical",
]
Zone = Literal["research", "validation", "holdout", "forward"]
Mode = Literal["explore", "exploit"]
Direction = Literal["long", "short", "both"]
Actor = Literal["orchestrator", "analyst", "developer", "auditor", "harness", "gate", "human", "cli"]
Timeframe = Annotated[str, Field(pattern=r"^\d+(m|h|d)$")]
HypothesisId = Annotated[str, Field(pattern=r"^H-\d{4,}$")]
LessonId = Annotated[str, Field(pattern=r"^L-\d{4,}$")]
ParameterValue = float | int | str | bool


def normalize_tokens(values: list[str]) -> list[str]:
    if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
        raise ValueError("Tokens must be a list of strings")
    return sorted({
        normalized
        for value in values
        if (normalized := re.sub(r"[\s-]+", "_", value.strip().lower()))
    })


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("*")
    @classmethod
    def aware_timestamps(cls, value: Any) -> Any:
        return as_utc(value) if isinstance(value, datetime) else value


class Prediction(Contract):
    metric: str
    low: float
    high: float
    note: str = ""

    @model_validator(mode="after")
    def ordered_bounds(self) -> Self:
        if self.low > self.high:
            raise ValueError("Prediction.low must be <= high")
        return self


class SimilarRef(Contract):
    id: str
    similarity: float = Field(ge=0, le=1)
    source: Literal["registry", "graveyard"]


class HypothesisCard(Contract):
    id: HypothesisId | None = None
    title: str = Field(min_length=1, max_length=120)
    created: datetime
    updated: datetime
    status: HypothesisStatus = "draft"
    family: Family
    mechanism: str = Field(min_length=40)
    data_inputs: list[str] = Field(min_length=1)
    timeframes: list[Timeframe] = Field(min_length=1)
    universe: str = Field(min_length=5)
    direction: Direction
    signal_components: list[str] = Field(min_length=1)
    entry_logic: list[str] = Field(min_length=1)
    exit_logic: list[str] = Field(min_length=1)
    mode: Mode
    parent_id: str | None = None
    fingerprint: str | None = None
    similar_to: list[SimilarRef] = Field(default_factory=list)
    novelty_note: str | None = None
    revision_count: int = Field(default=0, ge=0)
    current_spec_version: int | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("status", mode="before")
    @classmethod
    def legacy_status(cls, value: Any) -> Any:
        return "holdout_test" if value == "forward_test" else value

    @field_validator(
        "data_inputs", "timeframes", "signal_components", "entry_logic", "exit_logic", "tags",
        mode="before",
    )
    @classmethod
    def tokens(cls, values: list[str]) -> list[str]:
        return normalize_tokens(values)


class Parameter(Contract):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    values: list[ParameterValue] = Field(min_length=1)

    @field_validator("values")
    @classmethod
    def unique_values(cls, values: list[ParameterValue]) -> list[ParameterValue]:
        if len(set(values)) != len(values):
            raise ValueError("Parameter values must be unique")
        return values


class EvidenceProtocol(Contract):
    eligible_variants: list[Annotated[str, Field(pattern=r"^p[0-9]{2,}$")]] = Field(min_length=1)
    observation: Literal["episode", "entry_block", "exposure_block"]
    block_days: int = Field(ge=1)
    research_min: int = Field(ge=1)
    validation_min: int = Field(ge=1)
    holdout_min: int = Field(ge=1)
    family_alpha: float = Field(gt=0, lt=0.5)
    rationale: str = Field(min_length=20)


class Spec(Contract):
    hypothesis_id: HypothesisId
    version: int = Field(ge=1)
    created: datetime
    author_model: str
    summary: str = Field(min_length=20)
    universe: str = Field(min_length=5)
    symbols: list[str] | None = None
    timeframe: Timeframe
    extra_timeframes: list[Timeframe] = Field(default_factory=list)
    data_inputs: list[str] = Field(min_length=1)
    signal: str = Field(min_length=40)
    pseudocode: str = Field(min_length=20)
    entry_rules: list[str] = Field(min_length=1)
    exit_rules: list[str] = Field(min_length=1)
    position_sizing: str = Field(min_length=10)
    leverage: float = Field(gt=0)
    stop_loss: str | None = None
    take_profit: str | None = None
    parameters: list[Parameter] = Field(default_factory=list)
    prediction: list[Prediction] = Field(min_length=1)
    kill_criteria: list[str] = Field(default_factory=list)
    gate_profile: str = "default"
    evidence_protocol: EvidenceProtocol | None = None
    notes_for_developer: list[str] = Field(default_factory=list)

    @field_validator("data_inputs", mode="before")
    @classmethod
    def tokens(cls, values: list[str]) -> list[str]:
        return normalize_tokens(values)

    @field_validator("symbols")
    @classmethod
    def uppercase_symbols(cls, values: list[str] | None) -> list[str] | None:
        return [value.upper() for value in values] if values is not None else None

    @field_validator("parameters")
    @classmethod
    def unique_names(cls, values: list[Parameter]) -> list[Parameter]:
        if len({parameter.name for parameter in values}) != len(values):
            raise ValueError("Parameter names must be unique")
        return values

    @model_validator(mode="after")
    def registered_variants_exist(self) -> Self:
        if self.evidence_protocol is not None:
            variants = self.evidence_protocol.eligible_variants
            combinations = self.param_combinations()
            if len(set(variants)) != len(variants) or any(
                not 1 <= (number := int(variant[1:])) <= combinations or variant != f"p{number:02d}"
                for variant in variants
            ):
                raise ValueError("Terfi sırası benzersiz ve mevcut varyant kimliklerinden oluşmalı.")
        return self

    @property
    def spec_id(self) -> str:
        return f"{self.hypothesis_id}-v{self.version}"

    def param_combinations(self) -> int:
        return prod(len(parameter.values) for parameter in self.parameters)


class ImplementationNote(Contract):
    hypothesis_id: str
    spec_version: int
    created: datetime
    files: list[str] = Field(min_length=1)
    deviations: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    data_anomalies: list[str] = Field(default_factory=list)
    tests: list[str] = Field(default_factory=list)


class Question(Contract):
    type: Literal["question"] = "question"
    question_id: str = Field(pattern=r"^Q-\d{4,}$")
    ts: datetime
    hypothesis_id: str
    spec_version: int
    text: str = Field(min_length=10)
    options: list[str] = Field(default_factory=list)
    blocking: bool = True


class Answer(Contract):
    type: Literal["answer"] = "answer"
    question_id: str
    ts: datetime
    text: str = Field(min_length=1)
    new_spec_version: int | None = None


class SampleEvidence(Contract):
    observations: int = Field(ge=0)
    active_blocks: int = Field(ge=0)
    positive_blocks: int = Field(ge=0)
    p_value: float | None = Field(default=None, ge=0, le=1)
    selection_trials: int = Field(ge=1)


class Metrics(Contract):
    net_return: float
    cagr: float | None = None
    sharpe: float
    sortino: float | None = None
    max_drawdown: float = Field(ge=0, le=1)
    max_gross_exposure: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    trades: int = Field(ge=0)
    closed_trades: int | None = Field(default=None, ge=0)
    sample_evidence: SampleEvidence | None = None
    win_rate: float | None = None
    profit_factor: float | None = None
    exposure: float | None = Field(default=None, ge=0, le=1)
    turnover: float | None = None
    fees_paid: float = 0.0
    funding_paid: float = 0.0
    liquidations: int = 0
    ex_best_month_net_return: float | None = None
    price_pnl: float | None = None
    entry_bars: int | None = Field(default=None, ge=0)
    episodes: int | None = Field(default=None, ge=0)
    best_month_share: float | None = None
    best_symbol: str | None = None
    best_symbol_share: float | None = None


class StressMetrics(Contract):
    cost_stress_net_return: float
    delay_net_return: float


class RunRecord(Contract):
    run_id: str = Field(pattern=r"^R-\d{6,}$")
    ts: datetime
    hypothesis_id: str
    spec_version: int
    variant_id: str
    params: dict[str, ParameterValue] = Field(default_factory=dict)
    zone: Zone
    symbols: list[str]
    timeframe: str
    period_start: datetime
    period_end: datetime
    code_commit: str | None = None
    candidate_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    locked_manifest_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    market_release_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    evaluation_mode: Literal["prospective", "retrospective_archive"] | None = None
    gate_policy: str | None = None
    policy_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    protocol_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    split_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    datasets: list[str] = Field(default_factory=list)
    harness_hash: str
    data_snapshot: str
    status: Literal["ok", "crash", "invalid"]
    error: str | None = None
    metrics: Metrics | None = None
    evaluation_metrics: dict[Literal["research", "validation", "combined"], Metrics] = Field(default_factory=dict)
    stress: StressMetrics | None = None
    returns_path: str | None = None
    trial_number: int = Field(ge=1)

    @model_validator(mode="after")
    def successful_run_has_metrics(self) -> Self:
        if self.status == "ok" and self.metrics is None:
            raise ValueError("metrics are required when status is ok")
        if self.evaluation_mode == "retrospective_archive" and self.status == "ok":
            parts = [self.metrics, *self.evaluation_metrics.values()]
            if any(part.max_gross_exposure is None or not all(isfinite(value) for value in (
                part.net_return, part.max_drawdown, part.max_gross_exposure,
            )) for part in parts):
                raise ValueError("Historical measurements require finite profit, drawdown and gross exposure")
        return self


class GateCheck(Contract):
    name: str
    value: float | None
    threshold: float
    op: Literal[">", ">=", "<="]
    passed: bool | None
    severity: Literal["required", "warning"] = "required"


class GateVerdict(Contract):
    profile: str
    passed: bool
    checks: list[GateCheck]
    failed: list[str]
    warnings: list[str] = Field(default_factory=list)


class ResultCard(Contract):
    result_id: str = Field(pattern=r"^RC-\d{4,}$")
    created: datetime
    hypothesis_id: str
    spec_version: int
    variant_id: str
    candidate_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    evaluation_mode: Literal["prospective", "retrospective_archive"] | None = None
    gate_policy: str | None = None
    policy_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    protocol_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    split_id: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    run_ids: list[str] = Field(min_length=1)
    research: Metrics
    validation: Metrics | None = None
    combined: Metrics | None = None
    stress: StressMetrics | None = None
    gate: GateVerdict
    deflated_sharpe: float | None = None
    trials_at_time: int = Field(ge=1)


class Alternative(Contract):
    option: str
    why_not: str


class Decision(Contract):
    decision_id: str = Field(pattern=r"^D-\d{6,}$")
    ts: datetime
    hypothesis_id: str | None = None
    kind: Literal[
        "new_hypothesis", "write_spec", "answer_question", "revise", "kill", "park",
        "promote_forward", "accept", "reject", "direction_change", "retrospective",
    ]
    summary: str = Field(min_length=1, max_length=200)
    rationale: str = Field(min_length=20)
    alternatives: list[Alternative] = Field(default_factory=list)
    prediction: list[Prediction] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)
    model: str
    prompt_version: str


class Outcome(Contract):
    decision_id: str
    ts: datetime
    result_id: str | None = None
    actual: dict[str, float] = Field(default_factory=dict)
    prediction_hit: bool | None = None
    note: str = ""


class Lesson(Contract):
    lesson_id: LessonId
    ts: datetime
    text: str = Field(min_length=1, max_length=300)
    scope: list[str] = Field(min_length=1)
    evidence_refs: list[str] = Field(min_length=1)
    evidence_strength: Literal["single_run", "multiple_runs", "forward"]
    status: Literal["active", "retired"] = "active"
    title: str | None = Field(default=None, min_length=3, max_length=90)
    supersedes: list[LessonId] = Field(default_factory=list)
    retired_by: LessonId | None = None

    @field_validator("scope", mode="before")
    @classmethod
    def tokens(cls, values: list[str]) -> list[str]:
        return normalize_tokens(values)


class GraveyardEntry(Contract):
    hypothesis_id: str
    ts: datetime
    fingerprint: str
    tokens: list[str]
    title: str
    cause_of_death: str = Field(min_length=10)
    failed_checks: list[str] = Field(default_factory=list)
    reopen_condition: str = ""
    decision_id: str | None = None


class Event(Contract):
    ts: datetime
    type: Literal[
        "cycle_start", "cycle_end", "agent_start", "agent_end", "harness_run", "gate_run",
        "status_change", "registered", "spec_added", "error", "brake", "commit", "info",
    ]
    actor: Actor
    hypothesis_id: str | None = None
    ref: str | None = None
    message: str
    cost_usd: float | None = None
    duration_s: float | None = None


MODEL_REGISTRY: dict[str, type[BaseModel]] = {
    "hypothesis_card": HypothesisCard,
    "spec": Spec,
    "implementation_note": ImplementationNote,
    "question": Question,
    "answer": Answer,
    "run_record": RunRecord,
    "result_card": ResultCard,
    "decision": Decision,
    "outcome": Outcome,
    "lesson": Lesson,
    "graveyard_entry": GraveyardEntry,
    "event": Event,
}
