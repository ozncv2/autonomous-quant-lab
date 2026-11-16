import pytest

from lab.fingerprint import find_similar, fingerprint, jaccard, similarity_tokens
from lab.schemas import GraveyardEntry, HypothesisCard
from lab.timeutil import utcnow


def test_fingerprint_ignores_token_order_and_case(draft: HypothesisCard) -> None:
    data = draft.model_dump(mode="json")
    for field in ("data_inputs", "timeframes", "signal_components", "entry_logic", "exit_logic"):
        data[field] = [value.upper().replace("_", "-") for value in reversed(data[field])]
    equivalent = HypothesisCard.model_validate(data)
    assert fingerprint(draft) == fingerprint(equivalent)
    assert len(fingerprint(draft)) == 16
    assert similarity_tokens(draft) == sorted(similarity_tokens(draft))


def test_family_changes_fingerprint(draft: HypothesisCard) -> None:
    assert fingerprint(draft) != fingerprint(draft.model_copy(update={"family": "trend"}))


@pytest.mark.parametrize("a,b,expected", [
    ([], [], 1.0), (["x"], [], 0.0), (["a", "b"], ["b", "c"], 1 / 3),
    (["a", "a"], ["a"], 1.0), (["a"], ["b"], 0.0),
])
def test_jaccard(a: list[str], b: list[str], expected: float) -> None:
    assert jaccard(a, b) == pytest.approx(expected)


def test_find_similar_sorts_sources_and_applies_threshold(draft: HypothesisCard) -> None:
    own = draft.model_copy(update={"id": "H-0009"})
    exact = draft.model_copy(update={"id": "H-0003"})
    weaker = draft.model_copy(update={"id": "H-0004", "family": "trend"})
    grave = GraveyardEntry(
        hypothesis_id="H-0002", ts=utcnow(), fingerprint=fingerprint(draft),
        tokens=similarity_tokens(draft), title=draft.title, cause_of_death="Failed cost stress check",
    )
    refs = find_similar(own, [weaker, own, exact], [grave], 0.6)
    assert [(ref.id, ref.source) for ref in refs] == [
        ("H-0002", "graveyard"), ("H-0003", "registry"), ("H-0004", "registry"),
    ]
    assert refs[0].similarity == refs[1].similarity == 1.0
    assert refs[2].similarity < 1.0
    assert [ref.id for ref in find_similar(own, [weaker, exact], [grave], 1.0)] == ["H-0002", "H-0003"]
    assert find_similar(own, [own], [], 0.0) == []
