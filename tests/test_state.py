from datetime import timedelta

import pytest

from lab.schemas import HypothesisCard, HypothesisStatus
from lab.state import IllegalTransition, assert_transition, pick_next
from lab.timeutil import utcnow


ALLOWED: dict[HypothesisStatus, list[HypothesisStatus]] = {
    "draft": ["spec_ready", "killed", "parked"],
    "spec_ready": ["implemented", "needs_clarification", "killed", "parked"],
    "needs_clarification": ["spec_ready", "killed", "parked"],
    "implemented": ["gate_passed", "gate_failed", "spec_ready"],
    "gate_failed": ["spec_ready", "killed", "parked"],
    "gate_passed": ["audit_passed", "audit_failed"],
    "audit_failed": ["spec_ready", "killed"],
    "audit_passed": ["holdout_test", "killed", "parked"],
    "holdout_test": ["accepted", "rejected"],
    "parked": ["spec_ready", "killed"],
}


@pytest.mark.parametrize("old,new", [(old, new) for old, targets in ALLOWED.items() for new in targets])
def test_every_allowed_transition(old: HypothesisStatus, new: HypothesisStatus) -> None:
    assert_transition(old, new)


@pytest.mark.parametrize("old,new", [
    ("draft", "accepted"), ("killed", "spec_ready"), ("gate_passed", "holdout_test"),
    ("accepted", "accepted"), ("rejected", "draft"),
])
def test_illegal_transitions(old: HypothesisStatus, new: HypothesisStatus) -> None:
    with pytest.raises(IllegalTransition):
        assert_transition(old, new)


def test_pick_next_obeys_all_priorities(draft: HypothesisCard) -> None:
    ordered: list[tuple[HypothesisStatus, str]] = [
        ("holdout_test", "holdout"),
        ("needs_clarification", "analyst"), ("gate_passed", "auditor"),
        ("implemented", "harness"), ("spec_ready", "developer"),
        ("audit_failed", "analyst"), ("gate_failed", "analyst"),
        ("audit_passed", "analyst"), ("draft", "analyst"),
    ]
    now = utcnow()
    cards = [
        draft.model_copy(update={
            "id": f"H-{index:04d}", "status": status, "updated": now - timedelta(days=index),
        })
        for index, (status, _) in enumerate(ordered, start=1)
    ]
    for index, (_, actor) in enumerate(ordered):
        assert pick_next(list(reversed(cards[index:]))) == (actor, f"H-{index + 1:04d}")


def test_pick_next_uses_oldest_then_id(draft: HypothesisCard) -> None:
    now = utcnow()
    cards = [
        draft.model_copy(update={"id": "H-0001", "updated": now}),
        draft.model_copy(update={"id": "H-0003", "updated": now - timedelta(hours=1)}),
        draft.model_copy(update={"id": "H-0002", "updated": now - timedelta(hours=1)}),
    ]
    assert pick_next(cards) == ("analyst", "H-0002")


@pytest.mark.parametrize("status", ["parked", "accepted", "rejected", "killed"])
def test_pick_next_ignores_terminal_and_parked_cards(draft: HypothesisCard, status: HypothesisStatus) -> None:
    assert pick_next([draft.model_copy(update={"id": "H-0001", "status": status})]) == ("analyst", None)


def test_pick_next_empty() -> None:
    assert pick_next([]) == ("analyst", None)
