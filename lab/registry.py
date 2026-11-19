"""Register hypotheses, immutable specs, and lifecycle updates under one lock."""

from pathlib import Path

from lab.config import load_gate_profile, load_system_config
from lab.fingerprint import find_similar, fingerprint, similarity_tokens
from lab.ids import next_hypothesis_id
from lab.paths import paths_for
from lab.schemas import Actor, Event, GraveyardEntry, HypothesisCard, HypothesisStatus, Spec
from lab.state import assert_transition
from lab.store import FileLock, append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow


class RegistrationRejected(ValueError):
    pass


class SpecRejected(ValueError):
    pass


def load_cards(root: Path) -> list[HypothesisCard]:
    return [
        HypothesisCard.model_validate(read_json(path))
        for path in sorted(paths_for(root).research.glob("H-*/card.json"))
    ]


def load_card(root: Path, hid: str) -> HypothesisCard:
    return HypothesisCard.model_validate(read_json(paths_for(root).card_path(hid)))


def load_graveyard(root: Path) -> list[GraveyardEntry]:
    return [GraveyardEntry.model_validate(row) for row in read_jsonl(paths_for(root).graveyard)]


def register_hypothesis(root: Path, draft: HypothesisCard) -> HypothesisCard:
    config = load_system_config(root)
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        now = utcnow()
        card = draft.model_copy(update={
            "id": next_hypothesis_id(root), "status": "draft", "revision_count": 0,
            "current_spec_version": None, "created": now, "updated": now,
        })
        card.fingerprint = fingerprint(card)
        card.similar_to = find_similar(
            card, load_cards(root), load_graveyard(root), config.loop.similarity_threshold,
        )
        if card.similar_to and len((card.novelty_note or "").strip()) < 40:
            similar = ", ".join(f"{ref.id} ({ref.similarity:.3f})" for ref in card.similar_to)
            raise RegistrationRejected(
                f"Similar hypotheses: {similar}; a novelty_note of at least 40 characters "
                "explaining the difference is required"
            )
        event = Event(
            ts=now, type="registered", actor="cli", hypothesis_id=card.id,
            message=f"Registered hypothesis: {card.title}",
        )
        atomic_write_json(paths.card_path(card.id), card)
        append_jsonl(paths.events, event)
        return card


def add_spec(root: Path, spec: Spec) -> HypothesisCard:
    config = load_system_config(root)
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        try:
            card = load_card(root, spec.hypothesis_id)
        except FileNotFoundError as error:
            raise SpecRejected(f"Hypothesis does not exist: {spec.hypothesis_id}") from error
        if card.status not in {"draft", "needs_clarification", "gate_failed", "audit_failed"}:
            raise SpecRejected(f"Cannot add a spec in status {card.status}")
        expected = (card.current_spec_version or 0) + 1
        if spec.version != expected:
            raise SpecRejected(f"Expected spec version {expected}, got {spec.version}")
        if spec.version - 1 > config.loop.max_revisions_per_hypothesis:
            raise SpecRejected(f"revision limit reached for {spec.hypothesis_id}")
        if spec.leverage > config.trading.max_leverage:
            raise SpecRejected(f"Leverage exceeds limit {config.trading.max_leverage}")
        if spec.param_combinations() > config.loop.max_param_combos_per_spec:
            raise SpecRejected(f"Parameter combinations exceed limit {config.loop.max_param_combos_per_spec}")
        try:
            load_gate_profile(root, spec.gate_profile)
        except KeyError as error:
            raise SpecRejected(str(error)) from error
        target = paths.spec_path(spec.hypothesis_id, spec.version)
        if target.exists():
            raise SpecRejected(f"Spec is immutable and already exists: {target.name}")
        now = utcnow()
        # The registry, not the author, stamps the time: an agent's clock guess is not a record.
        spec = spec.model_copy(update={"created": now})
        card = card.model_copy(update={
            "current_spec_version": spec.version, "revision_count": spec.version - 1,
            "status": "spec_ready", "updated": now,
        })
        event = Event(
            ts=now, type="spec_added", actor="cli", hypothesis_id=card.id,
            ref=spec.spec_id, message=f"Added spec: {spec.spec_id}",
        )
        atomic_write_json(target, spec)
        atomic_write_json(paths.card_path(spec.hypothesis_id), card)
        append_jsonl(paths.events, event)
        return card


def transition(
    root: Path, hid: str, new_status: HypothesisStatus, reason: str, actor: Actor,
) -> HypothesisCard:
    config = load_system_config(root)
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        return _transition_locked(root, hid, new_status, reason, actor)


def _transition_locked(
    root: Path, hid: str, new_status: HypothesisStatus, reason: str, actor: Actor,
) -> HypothesisCard:
    """Apply a transition while the caller holds the shared state lock."""
    paths = paths_for(root)
    card = load_card(root, hid)
    old_status = card.status
    assert_transition(old_status, new_status)
    now = utcnow()
    card = card.model_copy(update={"status": new_status, "updated": now})
    event = Event(
        ts=now, type="status_change", actor=actor, hypothesis_id=hid,
        message=f"{old_status} -> {new_status}: {reason}",
    )
    grave = None
    if new_status == "killed":
        grave = GraveyardEntry(
            hypothesis_id=hid, ts=now, fingerprint=card.fingerprint or fingerprint(card),
            tokens=similarity_tokens(card), title=card.title, cause_of_death=reason,
        )
    atomic_write_json(paths.card_path(hid), card)
    append_jsonl(paths.events, event)
    if grave is not None:
        append_jsonl(paths.graveyard, grave)
    return card
