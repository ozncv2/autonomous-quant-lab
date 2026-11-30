"""The deterministic hypothesis lifecycle and next-work selector."""

from lab.schemas import HypothesisCard, HypothesisStatus


class IllegalTransition(ValueError):
    pass


TRANSITIONS: dict[HypothesisStatus, tuple[HypothesisStatus, ...]] = {
    "draft": ("spec_ready", "killed", "parked"),
    "spec_ready": ("implemented", "needs_clarification", "killed", "parked"),
    "needs_clarification": ("spec_ready", "killed", "parked"),
    "implemented": ("gate_passed", "gate_failed", "spec_ready"),
    "gate_failed": ("spec_ready", "killed", "parked"),
    # "parked" is the orchestrator's way out when the audit itself keeps failing to run.
    "gate_passed": ("audit_passed", "audit_failed", "parked"),
    "audit_failed": ("spec_ready", "killed"),
    "audit_passed": ("holdout_test", "killed", "parked"),
    "holdout_test": ("accepted", "rejected", "qualified_historical"),
    "parked": ("spec_ready", "killed"),
    "accepted": (),
    "qualified_historical": (),
    "rejected": (),
    "killed": (),
}

NEXT_ACTOR: dict[HypothesisStatus, str | None] = {
    "draft": "analyst",
    "spec_ready": "developer",
    "needs_clarification": "analyst",
    "implemented": "harness",
    "gate_failed": "analyst",
    "gate_passed": "auditor",
    "audit_failed": "analyst",
    "audit_passed": "analyst",
    "holdout_test": "holdout",
    "parked": None,
    "accepted": None,
    "qualified_historical": None,
    "rejected": None,
    "killed": None,
}

PRIORITY: tuple[HypothesisStatus, ...] = (
    "holdout_test", "needs_clarification", "gate_passed", "implemented", "spec_ready",
    "audit_failed", "gate_failed", "audit_passed", "draft",
)


CYCLE_ACTORS = {"analyst", "developer", "auditor", "harness", "holdout"}


def is_resting(status: HypothesisStatus) -> bool:
    return NEXT_ACTOR[status] not in CYCLE_ACTORS


def resting_count(cards: list[HypothesisCard]) -> int:
    return sum(is_resting(card.status) for card in cards)


def assert_transition(old: HypothesisStatus, new: HypothesisStatus) -> None:
    if new not in TRANSITIONS.get(old, ()):
        raise IllegalTransition(f"Illegal transition: {old} -> {new}")


def pick_next(cards: list[HypothesisCard]) -> tuple[str, str | None]:
    for status in PRIORITY:
        matches = [card for card in cards if card.status == status]
        if matches:
            card = min(matches, key=lambda item: (item.updated, item.id or ""))
            return (NEXT_ACTOR[status] or "analyst", card.id)
    return ("analyst", None)
