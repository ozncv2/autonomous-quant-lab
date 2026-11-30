"""Register hypotheses, immutable specs, and lifecycle updates under one lock."""

from pathlib import Path

from lab.config import load_gate_profile, load_system_config
from lab.fingerprint import find_similar, fingerprint, similarity_tokens
from lab.ids import next_hypothesis_id
from lab.paths import paths_for
from lab.policy import load_evaluation_policy
from lab.schemas import Actor, Contract, Event, GraveyardEntry, HypothesisCard, HypothesisStatus, Spec
from lab.state import assert_transition
from lab.store import FileLock, append_jsonl, atomic_write_json, read_json, read_jsonl, repair_jsonl_tail
from lab.timeutil import utcnow


class RegistrationRejected(ValueError):
    pass


class SpecRejected(ValueError):
    pass


def load_cards(root: Path) -> list[HypothesisCard]:
    cards = [
        HypothesisCard.model_validate(read_json(path))
        for path in paths_for(root).research.glob("H-*/card.json")
    ]
    return sorted(cards, key=lambda card: int(card.id[2:]) if card.id is not None else -1)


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


SPEC_EDIT_STATES = {"draft", "needs_clarification", "gate_failed", "audit_failed"}


class SpecWrite(Contract):
    spec: Spec
    prior_status: HypothesisStatus
    prior_version: int | None


def _pending_spec(paths, hid: str) -> Path:
    return paths.hypothesis_dir(hid) / ".spec-pending.json"


def _stored_spec(target: Path) -> Spec:
    try:
        return Spec.model_validate(read_json(target))
    except ValueError as error:
        raise SpecRejected(f"Spec is immutable and already exists: {target.name}") from error


def _same_spec(submitted: Spec, stored: Spec) -> bool:
    # The registry owns the timestamp, so a retry need not know what it was.
    return submitted.model_copy(update={"created": stored.created}) == stored


def _check_spec(root: Path, spec: Spec, card: HypothesisCard, config) -> None:
    if card.status not in SPEC_EDIT_STATES:
        raise SpecRejected(f"Cannot add a spec in status {card.status}")
    expected = (card.current_spec_version or 0) + 1
    if spec.version != expected:
        raise SpecRejected(f"Expected spec version {expected}, got {spec.version}")
    if spec.version - 1 > config.loop.max_revisions_per_hypothesis:
        raise SpecRejected(f"revision limit reached for {spec.hypothesis_id}")
    if spec.leverage > config.trading.max_leverage:
        raise SpecRejected("Leverage exceeds limit")
    policy = load_evaluation_policy(root)
    if policy.historical:
        if spec.evidence_protocol is None:
            raise SpecRejected("Historical evaluation requires a registered evidence protocol")
        if spec.leverage > policy.max_gross_exposure:
            raise SpecRejected("Leverage exceeds historical policy gross exposure limit")
    if spec.param_combinations() > config.loop.max_param_combos_per_spec:
        raise SpecRejected("Parameter combinations exceed limit")
    try:
        load_gate_profile(root, spec.gate_profile)
    except KeyError as error:
        raise SpecRejected(str(error)) from error


def _finish_spec(paths, pending: Path, operation: SpecWrite, card: HypothesisCard) -> HypothesisCard:
    spec = operation.spec
    if spec.hypothesis_id != card.id or pending != _pending_spec(paths, spec.hypothesis_id):
        raise SpecRejected("Spec işlem kaydı hipotezle eşleşmiyor.")
    before = (operation.prior_status, operation.prior_version)
    after = ("spec_ready", spec.version)
    current = (card.status, card.current_spec_version)
    if current not in (before, after):
        raise SpecRejected(f"{spec.spec_id} işlem kaydı kartın mevcut durumuyla çelişiyor.")
    target = paths.spec_path(spec.hypothesis_id, spec.version)
    if not target.exists():
        atomic_write_json(target, spec)
    elif _stored_spec(target) != spec:
        raise SpecRejected(f"Spec is immutable and already exists: {target.name}")
    if current == before:
        card = card.model_copy(update={
            "current_spec_version": spec.version, "revision_count": spec.version - 1,
            "status": "spec_ready", "updated": spec.created,
        })
        atomic_write_json(paths.card_path(spec.hypothesis_id), card)
    repair_jsonl_tail(paths.events)
    if not any(row.get("type") == "spec_added" and row.get("ref") == spec.spec_id
               for row in read_jsonl(paths.events)):
        append_jsonl(paths.events, Event(
            ts=spec.created, type="spec_added", actor="cli", hypothesis_id=card.id,
            ref=spec.spec_id, message=f"Added spec: {spec.spec_id}",
        ))
    pending.unlink()
    return card


def _start_spec(paths, spec: Spec, card: HypothesisCard) -> HypothesisCard:
    pending = _pending_spec(paths, spec.hypothesis_id)
    operation = SpecWrite(spec=spec, prior_status=card.status, prior_version=card.current_spec_version)
    atomic_write_json(pending, operation)
    return _finish_spec(paths, pending, operation, card)


def recover_spec_writes(root: Path) -> None:
    """Resume durable spec operations before choosing the next job. The caller holds the state lock."""
    paths = paths_for(root)
    config = load_system_config(root)
    for card in load_cards(root):
        pending = _pending_spec(paths, card.id)
        if pending.is_file():
            _finish_spec(paths, pending, SpecWrite.model_validate(read_json(pending)), card)
        elif card.status in SPEC_EDIT_STATES:
            # Recognize a legacy write that reached the immutable document before its card.
            target = paths.spec_path(card.id, (card.current_spec_version or 0) + 1)
            if target.is_file():
                spec = _stored_spec(target)
                if spec.hypothesis_id != card.id:
                    raise SpecRejected(f"{target.name} hipotezle eşleşmiyor.")
                _check_spec(root, spec, card, config)
                _start_spec(paths, spec, card)


def add_spec(root: Path, spec: Spec) -> HypothesisCard:
    config = load_system_config(root)
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        try:
            card = load_card(root, spec.hypothesis_id)
        except FileNotFoundError as error:
            raise SpecRejected(f"Hypothesis does not exist: {spec.hypothesis_id}") from error
        pending = _pending_spec(paths, spec.hypothesis_id)
        if pending.is_file():
            operation = SpecWrite.model_validate(read_json(pending))
            if not _same_spec(spec, operation.spec):
                raise SpecRejected(f"{operation.spec.spec_id} farklı içerikle yazılmaya başlanmış.")
            return _finish_spec(paths, pending, operation, card)
        target = paths.spec_path(spec.hypothesis_id, spec.version)
        if card.status == "spec_ready" and card.current_spec_version == spec.version and target.is_file():
            if _same_spec(spec, _stored_spec(target)):
                return card
            raise SpecRejected(f"Spec is immutable and already exists: {target.name}")
        _check_spec(root, spec, card, config)
        if target.is_file():
            stored = _stored_spec(target)
            if not _same_spec(spec, stored):
                raise SpecRejected(f"Spec is immutable and already exists: {target.name}")
            spec = stored
        else:
            spec = spec.model_copy(update={"created": utcnow()})
        return _start_spec(paths, spec, card)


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
    historical = load_evaluation_policy(root).historical
    if (new_status == "qualified_historical" and not historical) or (new_status == "accepted" and historical):
        raise ValueError("Final status does not match the evaluation policy")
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
