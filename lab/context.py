"""Build role-specific briefings from the repository's research records."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import re
import tomllib

from lab.briefing_parts import load_results, record_fields, result_details
from lab.gate import best_result, eligible_result
from lab.memory import LessonHistory, load_curation
from lab.paths import Paths, paths_for
from lab.registry import load_card, load_cards, load_graveyard
from lab.schemas import Decision, GraveyardEntry, HypothesisCard, Lesson, ResultCard, Spec
from lab.state import resting_count
from lab.store import read_json, read_jsonl
from lab.timeutil import to_iso, utcnow


MARKER = "[... kısaltıldı]"
# Analyst briefing budget in characters. The data catalogue is never cut, so the budget follows its size:
# with the 20 Hyblock datasets (2026-11-26) the 200-tour scale test needs ~95,500 characters after all cuts.
MAX_CONTEXT = 100_000


@dataclass(frozen=True)
class AnalystBriefing:
    text: str
    cuts: tuple[str, ...]


def _short(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    if limit < len(MARKER):
        return MARKER
    return text[:limit - len(MARKER)] + MARKER


def _inline(value: object) -> str:
    return str(value).replace("\n", " ").replace("\r", " ").replace("|", "\\|")


def _json(value: object) -> str:
    return "```json\n" + json.dumps(value, ensure_ascii=False, indent=2) + "\n```"


def _optional(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _document(parts: list[tuple[str, str]], header: str) -> str:
    return header + "".join(f"\n## {title}\n\n{body}\n" for title, body in parts if body)


def _catalog(root: Path) -> str:
    path = root / "config" / "data_catalog.md"
    return path.read_text(encoding="utf-8") if path.is_file() else "Katalog dosyası yok."


def _questions(paths: Paths, hid: str) -> str:
    return "\n".join(
        f"- {row['question_id']} · {row['type']} · {_inline(row['text'])}"
        + (" · seçenekler: " + "; ".join(map(_inline, row["options"])) if row.get("options") else "")
        + (f" · yeni spec: {row['new_spec_version']}" if row.get("new_spec_version") else "")
        for row in read_jsonl(paths.questions_path(hid))
    )


def _focus(paths: Paths, hid: str, card: HypothesisCard) -> str:
    version = card.current_spec_version
    parts = [("Kart", _json(card.model_dump(mode="json")))]
    if version is not None:
        for title, path in (
            ("Spec", paths.spec_path(hid, version)),
            ("Uygulama notu", paths.impl_note_path(hid, version)),
        ):
            if path.is_file():
                parts.append((title, _json(read_json(path))))
    parts.append(("Sorular ve yanıtlar", _questions(paths, hid)))
    parts.append(("Sonuçlar", result_details(paths, hid, version)))
    if version is not None:
        for title, name in (("Sızıntı raporu", "leak"), ("Denetim raporu", "audit")):
            path = paths.hypothesis_dir(hid) / f"{name}_v{version}.json"
            if path.is_file():
                parts.append((title, _json(read_json(path))))
    return "\n\n".join(f"### {title}\n\n{body}" for title, body in parts if body)


def _guidance(path: Path) -> str:
    active = False
    lines = []
    for line in _optional(path).splitlines():
        if line.strip() == "## Yönergeler":
            active = True
        elif line.startswith("## "):
            active = False
        elif active and re.match(r"^\s*[-*+]\s+", line) and line.strip() != "- (boş)":
            lines.append(line)
    return "\n".join(lines)


def _thresholds(root: Path) -> str:
    text = (root / "config" / "gate.toml").read_text(encoding="utf-8")
    values = tomllib.loads(text)["profiles"]["default"]
    comments = {}
    active = False
    for line in text.splitlines():
        if line.strip().startswith("["):
            active = line.strip() == "[profiles.default]"
        elif active and "=" in line:
            name = line.split("=", 1)[0].strip()
            comments[name] = line.partition("#")[2].strip()
    return "\n".join([
        "| Ad | Değer | Açıklama |", "|---|---|---|",
        *(f"| {_inline(name)} | {_inline(value)} | {_inline(comments.get(name, ''))} |"
          for name, value in values.items()),
    ])


def _coverage(cards) -> str:
    if not cards:
        return ""
    counts = Counter((card.family, data) for card in cards for data in dict.fromkeys(card.data_inputs))
    inputs = sorted({data for _, data in counts})
    return "\n".join([
        "### Kapsama", "",
        "Her hücre, o ailede o veri setini kullanan hipotez sayısıdır; "
        "bir hipotez birden çok veri seti kullanıyorsa her birinde sayılır.", "",
        "| Aile | " + " | ".join(map(_inline, inputs)) + " |",
        "|---|" + "---|" * len(inputs),
        *(f"| {family} | " + " | ".join(str(counts[family, data]) for data in inputs) + " |"
          for family in sorted({family for family, _ in counts})),
    ])


def _lesson_title(item: Lesson) -> str:
    return item.title or (item.text[:90] + ("…" if len(item.text) > 90 else ""))


def _lesson_id(item: Lesson, history: LessonHistory) -> str:
    sources = history.predecessors.get(item.lesson_id)
    return f"{item.lesson_id} (← {', '.join(sources)})" if sources else item.lesson_id


def _lesson_line(item: Lesson, history: LessonHistory, *, index: bool = False) -> str:
    return (f"- {_lesson_id(item, history)} · {item.evidence_strength} · "
            f"{', '.join(map(_inline, item.scope))} · {_inline(_lesson_title(item) if index else item.text)}")


def _related_lessons(paths: Paths, hid: str, card: HypothesisCard, lessons: list[Lesson]) -> list[Lesson]:
    scope = {f"family:{card.family}", *(f"data:{tag}" for tag in card.data_inputs)}
    evidence = {hid, *(path.stem for path in paths.results_dir(hid).glob("RC-*.json"))}
    # Evidence may be an id or a repository path to the record.
    return [item for item in lessons if not scope.isdisjoint(item.scope) or any(
        not evidence.isdisjoint(re.findall(r"\b(?:H|RC)-\d{4,}\b", ref)) for ref in item.evidence_refs
    )]


def _limited_lines(lines: list[str], limit: int, label: str) -> str:
    shown = lines[:limit]
    if len(lines) > limit:
        shown.append(f"- {MARKER} {len(lines) - limit} {label} gösterilmedi.")
    return "\n".join(shown)


def _graveyard(graves: list[GraveyardEntry], cards: list[HypothesisCard], title_limit: int = 70) -> str:
    families = {card.id: card.family for card in cards}
    lines = [f"- {item.hypothesis_id} · {_inline(item.title)} · "
             f"{_inline(_short(item.cause_of_death, 160))} · yeniden açma: "
             f"{_inline(_short(item.reopen_condition, 1_000)) or '—'}" for item in graves[:15]]
    grouped: dict[str, list[str]] = {}
    shortened = 0
    for item in graves[15:]:
        family = families.get(item.hypothesis_id) or next(
            (token.removeprefix("family:") for token in item.tokens if token.startswith("family:")),
            "belirtilmemiş",
        )
        title = _inline(item.title)
        if len(title) > title_limit:
            title = title[:title_limit - 1] + "…"
            shortened += 1
        grouped.setdefault(family, []).append(f"{item.hypothesis_id} {title}")
    for family, entries in sorted(grouped.items()):
        lines.append(f"- {_inline(family)} ({len(entries)}): " + "; ".join(entries))
    if grouped:
        notice = f"- {MARKER} {len(graves) - 15} eski kaydın ayrıntıları gösterilmedi."
        if shortened:
            notice += f" {shortened} başlık {title_limit} karaktere kısaltıldı."
        lines.append(notice)
    return "\n".join(lines)


def _header() -> str:
    return f"# Brifing\n\nOluşturulma: {to_iso(utcnow())}\n"


def _counters(paths: Paths, cards: list[HypothesisCard]) -> str:
    ledger = [row for row in read_jsonl(paths.ledger) if row["zone"] != "holdout"]
    passed = sum(ResultCard.model_validate(read_json(path)).gate.passed
                 for path in paths.research.glob("H-*/results/RC-*.json"))
    counts = Counter(card.status for card in cards)
    return "\n".join([
        "| Gösterge | Sayı |", "|---|---|",
        *(f"| {status} | {count} |" for status, count in sorted(counts.items())),
        f"| Toplam deneme | {len({row['trial_number'] for row in ledger})} |",
        f"| Kapıyı geçen sonuç | {passed} |",
    ])


def _visible_graves(root: Path, cards: list[HypothesisCard]) -> list[GraveyardEntry]:
    rejected = {card.id for card in cards if card.status == "rejected"}
    visible_graves = [entry for entry in load_graveyard(root) if entry.hypothesis_id not in rejected]
    return sorted(reversed(visible_graves), key=lambda item: item.ts, reverse=True)


def _decisions(paths: Paths) -> list[Decision]:
    rows = (Decision.model_validate(row) for row in reversed(read_jsonl(paths.decisions)))
    return sorted(rows, key=lambda item: item.ts, reverse=True)


def _decision_line(item: Decision) -> str:
    return f"- {item.decision_id} · {item.hypothesis_id or '—'} · {item.kind} · {_inline(item.summary)}"


def _hypotheses(cards: list[HypothesisCard], graves: list[GraveyardEntry]) -> str:
    grave_ids = {item.hypothesis_id for item in graves}
    recent = sorted(cards, key=lambda card: (card.created, card.id or ""), reverse=True)[:3]
    recent_families = ", ".join(card.family for card in recent) or "—"
    return "\n".join([
        f"Son üç hipotezin ailesi: {recent_families}",
        "Öldürülen fikirler Mezarlık bölümünde.",
        *(f"- {card.id} · {card.status} · {card.family} · {card.mode} · {_inline(card.title)}"
          for card in cards if card.id not in grave_ids),
    ])


def build_analyst_briefing(root: Path, hid: str | None = None) -> AnalystBriefing:
    """Build the analyst briefing and record budget cuts."""
    paths = paths_for(root)
    cards = load_cards(root)
    summary = _optional(paths.summary)
    cuts = []
    # The analyst may keep up to 2000 words; Turkish runs to about 8 characters a word.
    if len(summary) > 20_000:
        notice = f"\n- {MARKER} {{}} karakter gösterilmedi."
        keep = 20_000 - len(notice.format(len(summary)))
        summary = summary[:keep] + notice.format(len(summary) - keep)
        cuts.append("Araştırma hafızası")
    history = LessonHistory.read(paths)
    lessons = [item for item in history.latest.values() if item.status == "active"]
    index = ("Tam metin: `.venv/Scripts/python -m lab lesson-show L-NNNN ...` ya da `--scope family:<aile>`. "
             "← işaretli derslerin birleştirdiği veya yerini aldığı eski derslerin özgün metnini `lab lesson-show` gösterir.")
    if lessons:
        index += "\n" + _limited_lines([_lesson_line(item, history, index=True) for item in lessons], 150, "ders")
    if len(lessons) > 150:
        cuts.append("Ders dizini")
    if hid:
        card = load_card(root, hid)
        focus = _focus(paths, hid, card)
        matches = _related_lessons(paths, hid, card, lessons)
        related = _limited_lines([_lesson_line(item, history) for item in matches], 15, "ilgili ders") or "Yok."
    else:
        focus = ""
        general = [_lesson_line(item, history) for item in lessons if "general" in item.scope]
        related = _limited_lines(general, 10, "genel ders")
    counters = _counters(paths, cards)
    graves = _visible_graves(root, cards)
    decision_lines = [_decision_line(item) for item in _decisions(paths)]
    hypothesis_lines = _hypotheses(cards, graves)
    coverage = _coverage(cards)
    catalog = _catalog(root)
    guidance = _guidance(paths.notes)
    thresholds = _thresholds(root)
    fields = record_fields(hid is None)
    header = _header()
    decision_limit = 15
    title_limit = 70

    def render() -> AnalystBriefing:
        text = _document([
            ("İnsan yönergeleri", guidance),
            ("Araştırma hafızası", summary), ("Sayaçlar", counters),
            ("Kapı eşikleri", thresholds), ("Ders dizini", index), ("İlgili dersler (tam metin)", related),
            ("Mezarlık", _graveyard(graves, cards, title_limit)),
            ("Mezarlık dışındaki hipotezler", "\n\n".join(part for part in (hypothesis_lines, coverage) if part)),
            ("Son kararlar", _limited_lines(decision_lines, decision_limit, "karar")),
            ("Odak hipotez", focus), ("Veri kataloğu", catalog),
            ("Kayıt alanları", fields),
        ], header)
        return AnalystBriefing(text, tuple(cuts))

    briefing = render()
    if len(briefing.text) > MAX_CONTEXT and coverage:
        coverage = f"- {MARKER} Kapsama tablosu çıkarıldı ({len({card.family for card in cards})} aile satırı)."
        cuts.append("Kapsama")
        briefing = render()
    if len(briefing.text) > MAX_CONTEXT and any(len(_inline(item.title)) > 40 for item in graves[15:]):
        title_limit = 40
        cuts.append("Mezarlık başlıkları")
        briefing = render()
    if len(briefing.text) > MAX_CONTEXT and len(decision_lines) > 8:
        decision_limit = 8
        cuts.append("Son kararlar")
        briefing = render()
    return briefing


def build_curation_briefing(root: Path) -> str:
    paths = paths_for(root)
    cards = load_cards(root)
    state = load_curation(paths)
    summary = _optional(paths.summary)
    history = LessonHistory.read(paths)
    lessons = history.latest.values()
    active = [
        f"{_lesson_line(item, history)} · title: {_inline(item.title or '—')} · "
        f"supersedes: {', '.join(item.supersedes) or '—'} · evidence_refs: {', '.join(map(_inline, item.evidence_refs))}"
        for item in lessons if item.status == "active"
    ]
    retired = [f"- {_lesson_id(item, history)} · {_inline(_lesson_title(item))}"
               for item in lessons if item.status == "retired"]
    graves = _visible_graves(root, cards)
    decisions = _decisions(paths)
    if state.get("last_ts"):
        last_ts = datetime.fromisoformat(state["last_ts"])
        decisions = [item for item in decisions if item.ts > last_ts]
    else:
        decisions = decisions[:30]
    tours = resting_count(cards) - state.get("resting_at_last", 0)
    sections = [
        ("İnsan yönergeleri", _guidance(paths.notes)),
        ("Araştırma hafızası", summary),
        ("Aktif dersler (tam metin)", "\n".join(active)),
        ("Emekli dersler", "\n".join(retired)),
        ("Mezarlık", _graveyard(graves, cards)),
        ("Mezarlık dışındaki hipotezler", "\n\n".join(filter(None, (_hypotheses(cards, graves), _coverage(cards))))),
        ("Son derlemeden beri kararlar", "\n".join(map(_decision_line, decisions))),
        ("Sayaçlar", _counters(paths, cards)), ("Veri kataloğu", _catalog(root)),
        ("Derleme ölçüleri", f"Aktif ders: {len(active)}\nÖzet sözcük sayısı: {len(summary.split())}\n"
                            f"Son derlemeden beri tamamlanan tur: {tours}"),
    ]
    return _document([(title, body or "Yok.") for title, body in sections], _header())


def build_context(root: Path, actor: str, hid: str | None = None) -> str:
    if actor not in {"analyst", "developer", "auditor"}:
        raise ValueError(f"Unknown briefing actor: {actor}")
    if actor != "analyst" and hid is None:
        raise ValueError(f"{actor} briefing requires a hypothesis id")
    if actor == "analyst":
        return build_analyst_briefing(root, hid).text
    paths = paths_for(root)
    card = load_card(root, hid)
    version = card.current_spec_version
    if version is None:
        raise ValueError(f"{hid} has no current spec version")
    parts = []
    if actor == "developer":
        parts.append(("Hipotez kartı", _json(card.model_dump(mode="json"))))
    spec_data = read_json(paths.spec_path(hid, version))
    parts.append(("Spec", _json(spec_data)))
    if actor == "developer":
        parts.append(("Sorular ve yanıtlar", _questions(paths, hid)))
        leak = paths.hypothesis_dir(hid) / f"leak_v{version}.json"
        if leak.is_file():
            parts.append(("Sızıntı raporu", _json(read_json(leak))))
    else:
        source = (paths.hypothesis_dir(hid) / f"strategy_v{version}.py").read_text(encoding="utf-8")
        parts.append(("Strateji kaynak kodu", "```python\n" + "\n".join(
            f"{number}: {line}" for number, line in enumerate(source.splitlines(), 1)) + "\n```"))
        note = paths.impl_note_path(hid, version)
        if note.is_file():
            parts.append(("Uygulama notu", _json(read_json(note))))
        results = load_results(paths, hid, version)
        if results:
            protocol = Spec.model_validate(spec_data).evidence_protocol
            selected = eligible_result(results, protocol) if protocol is not None else best_result(results)
            if selected is not None:
                parts.append(("Kapı kararı", _json({"result_id": selected.result_id, "variant": selected.variant_id,
                             "passed": selected.gate.passed,
                             "checks": [check.model_dump(mode="json") for check in selected.gate.checks]})))
    parts.extend([
        ("Veri kataloğu", _catalog(root)),
        ("Strateji sözleşmesi", _optional(root / "templates" / "strategy.example.README.md")),
    ])
    if actor == "developer":
        source = _optional(root / "templates" / "strategy.example.py")
        if source:
            parts.append(("Örnek strateji", f"```python\n{source}\n```"))
    return _document(parts, _header())
