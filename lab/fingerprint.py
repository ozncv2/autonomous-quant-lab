"""Mechanical hypothesis fingerprints and token-based similarity."""

from hashlib import sha256
import json

from lab.schemas import GraveyardEntry, HypothesisCard, SimilarRef


def similarity_tokens(card: HypothesisCard) -> list[str]:
    tokens = [f"family:{card.family}", f"dir:{card.direction}"]
    for prefix, values in (
        ("data", card.data_inputs),
        ("tf", card.timeframes),
        ("sig", card.signal_components),
        ("entry", card.entry_logic),
        ("exit", card.exit_logic),
    ):
        tokens.extend(f"{prefix}:{value}" for value in values)
    return sorted(tokens)


def fingerprint(card: HypothesisCard) -> str:
    payload = json.dumps(similarity_tokens(card), separators=(",", ":"))
    return sha256(payload.encode("utf-8")).hexdigest()[:16]


def jaccard(a: list[str], b: list[str]) -> float:
    left, right = set(a), set(b)
    union = left | right
    return len(left & right) / len(union) if union else 1.0


def find_similar(
    card: HypothesisCard,
    registry_cards: list[HypothesisCard],
    graveyard: list[GraveyardEntry],
    threshold: float,
) -> list[SimilarRef]:
    tokens = similarity_tokens(card)
    refs = []
    for other in registry_cards:
        if other.id is None or (card.id is not None and other.id == card.id):
            continue
        if other.status == "killed":
            continue  # killed ideas are matched through the graveyard, so skip them here

        similarity = jaccard(tokens, similarity_tokens(other))
        if similarity >= threshold:
            refs.append(SimilarRef(id=other.id, similarity=similarity, source="registry"))
    for entry in graveyard:
        similarity = jaccard(tokens, entry.tokens)
        if similarity >= threshold:
            refs.append(SimilarRef(id=entry.hypothesis_id, similarity=similarity, source="graveyard"))
    return sorted(refs, key=lambda ref: (-ref.similarity, ref.id))
