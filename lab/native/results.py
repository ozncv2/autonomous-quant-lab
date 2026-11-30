from copy import deepcopy
from datetime import datetime
from typing import Any, Literal, Self

from pydantic import Field, model_validator

from lab.schemas import Contract, HypothesisCard, Spec
from lab.timeutil import utcnow


class CardDraft(HypothesisCard):
    created: datetime = Field(default_factory=utcnow)
    updated: datetime = Field(default_factory=utcnow)


class SpecDraft(Spec):
    hypothesis_id: str = "H-0000"
    version: int = 1
    created: datetime = Field(default_factory=utcnow)
    author_model: str = "native"


class EvidenceReference(Contract):
    claim: str
    kind: Literal["repository", "source", "inference", "assumption"]
    reference: str


class AnalysisResult(Contract):
    outcome: Literal["candidate", "no_candidate", "needs_data"]
    rationale: str = Field(min_length=20)
    card: CardDraft | None = None
    spec: SpecDraft | None = None
    evidence: list[EvidenceReference] = Field(default_factory=list)
    data_requests: list[str] = Field(default_factory=list)
    lessons: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def candidate_has_contract(self) -> Self:
        if self.outcome == "candidate" and (self.card is None or self.spec is None):
            raise ValueError("A candidate requires a card and an executable spec")
        if self.outcome == "needs_data" and not self.data_requests:
            raise ValueError("A data request must describe the missing free input")
        return self


class Concern(Contract):
    category: Literal["correctness", "data", "risk", "robustness", "theory"]
    issue: str
    evidence: str
    remedy: str


class CritiqueResult(Contract):
    summary: str = Field(min_length=20)
    concerns: list[Concern] = Field(default_factory=list)
    recommendation: Literal["ready", "revise", "no_candidate"]


class DeveloperResult(Contract):
    outcome: Literal["implemented", "clarification_required"]
    source: str = ""
    assumptions: list[str] = Field(default_factory=list)
    deviations: list[str] = Field(default_factory=list)
    data_anomalies: list[str] = Field(default_factory=list)
    question: str | None = None
    options: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def deliverable(self) -> Self:
        if self.outcome == "implemented" and len(self.source.strip()) < 40:
            raise ValueError("An implementation must contain strategy source")
        if self.outcome == "clarification_required" and not self.question:
            raise ValueError("Clarification requires a concrete question")
        return self


class AuditIssue(Contract):
    category: Literal["correctness", "leakage", "spec", "risk", "robustness", "theory"]
    severity: Literal["critical", "major", "minor"]
    line: int | None = Field(default=None, ge=1)
    quote: str = ""
    issue: str = Field(min_length=10)


class AuditResult(Contract):
    candidate_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    summary: str = Field(min_length=20)
    findings: list[AuditIssue] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ReviewResult(Contract):
    action: Literal["revise", "kill", "park", "promote", "clarify"]
    reason_category: Literal["profitability", "correctness", "risk", "data", "redundancy", "engineering", "robustness", "theory"]
    rationale: str = Field(min_length=20)
    spec: SpecDraft | None = None
    answer: str | None = None
    lessons: list[str] = Field(default_factory=list)
    data_requests: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def requirements(self) -> Self:
        if self.action == "revise" and self.spec is None:
            raise ValueError("A revision requires a complete next spec")
        if self.action == "clarify" and not self.answer:
            raise ValueError("A clarification must answer the developer question")
        if self.action in {"kill", "park"} and self.reason_category in {"robustness", "theory"}:
            raise ValueError("Statistical or theoretical uncertainty alone cannot veto a historical candidate")
        return self


RESULT_MODELS = {"idea": AnalysisResult, "synthesis": AnalysisResult,
                 "critique": CritiqueResult, "developer": DeveloperResult,
                 "audit": AuditResult, "review": ReviewResult}


def result_model(kind: str):
    if kind == "data":
        from lab.native.free_data import FreeSource

        class DataResult(Contract):
            outcome: Literal["source", "unavailable"]
            rationale: str = Field(min_length=20)
            source: FreeSource | None = None

            @model_validator(mode="after")
            def source_required(self) -> Self:
                if self.outcome == "source" and self.source is None:
                    raise ValueError("A source outcome requires a complete free source descriptor")
                return self

        return DataResult
    return RESULT_MODELS[kind]


def dereference_json_schema(schema: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(schema, dict):
        raise ValueError("JSON schema must be an object")

    def resolve_pointer(reference: str) -> Any:
        if not isinstance(reference, str) or not reference.startswith("#/"):
            raise ValueError("Only local JSON pointer $ref values are supported")
        target: Any = schema
        for part in reference[2:].split("/"):
            key = part.replace("~1", "/").replace("~0", "~")
            if isinstance(target, dict) and key in target:
                target = target[key]
            elif isinstance(target, list) and key.isdigit() and int(key) < len(target):
                target = target[int(key)]
            else:
                raise ValueError("Unresolvable JSON pointer: " + reference)
        return target

    def walk(node: Any, seen: frozenset[str]) -> Any:
        if isinstance(node, list):
            return [walk(item, seen) for item in node]
        if not isinstance(node, dict):
            return deepcopy(node)
        if "$ref" in node:
            reference = node["$ref"]
            if reference in seen:
                raise ValueError("Cyclic JSON pointer: " + str(reference))
            resolved = walk(resolve_pointer(reference), seen | {reference})
            extras = {key: walk(value, seen) for key, value in node.items() if key != "$ref"}
            if isinstance(resolved, dict) and extras:
                return {**resolved, **extras}
            return resolved
        return {key: walk(value, seen) for key, value in node.items() if key not in {"$defs", "definitions"}}

    result = walk(schema, frozenset())
    if not isinstance(result, dict):
        raise ValueError("Dereferenced JSON schema must be an object")
    return result


def result_schema(kind: str) -> dict[str, Any]:
    return dereference_json_schema(result_model(kind).model_json_schema())
