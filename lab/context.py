"""Build role-specific briefings from the repository's research records."""

from collections import Counter
from dataclasses import dataclass
import json
from pathlib import Path
import re
import tomllib

from lab.briefing_parts import load_results, record_fields, result_details
from lab.gate import best_result
from lab.paths import Paths, paths_for
from lab.registry import load_card, load_cards, load_graveyard
from lab.schemas import Decision, GraveyardEntry, Lesson, ResultCard
from lab.store import read_json, read_jsonl
from lab.timeutil import to_iso, utcnow


MARKER = "[... kısaltıldı]"
MAX_CONTEXT = 90_000


@dataclass(frozen=True)
class AnalystBriefing:
    text: str
    cuts: tuple[str, ...]
    orphan_ids: tuple[str, ...]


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


def _focus(paths: Paths, hid: str) -> str:
    card = load_card(paths.root, hid)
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
    counts = Counter((card.family, card.data_inputs[0]) for card in cards)
    inputs = sorted({data for _, data in counts})
    return "\n".join([
        "### Kapsama", "",
        "| Aile | " + " | ".join(map(_inline, inputs)) + " |",
        "|---|" + "---|" * len(inputs),
        *(f"| {family} | " + " | ".join(str(counts[family, data]) for data in inputs) + " |"
          for family in sorted({family for family, _ in counts})),
    ])


def _lesson_line(item: Lesson) -> str:
    return (f"- {item.lesson_id} · {item.evidence_strength} · "
            f"{', '.join(item.scope)} · {_inline(item.text)}")


def _limited_lines(lines: list[str], limit: int, label: str) -> str:
    shown = lines[:limit]
    if len(lines) > limit:
        shown.append(f"- {MARKER} {len(lines) - limit} {label} gösterilmedi.")
    return "\n".join(shown)


def _graveyard(graves: list[GraveyardEntry], families: dict[str, str], title_limit: int) -> str:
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


def build_analyst_briefing(root: Path, hid: str | None = None) -> AnalystBriefing:
    """Build the analyst briefing and record budget cuts and uncited lesson ids."""
    paths = paths_for(root)
    cards = load_cards(root)
    raw_summary = _optional(paths.summary)
    summary = raw_summary
    cuts = []
    # The analyst may keep up to 2000 words; Turkish runs to about 8 characters a word.
    if len(summary) > 20_000:
        notice = f"\n- {MARKER} {{}} karakter gösterilmedi."
        keep = 20_000 - len(notice.format(len(summary)))
        summary = summary[:keep] + notice.format(len(summary) - keep)
        cuts.append("Araştırma hafızası")
    ledger = [row for row in read_jsonl(paths.ledger) if row["zone"] != "holdout"]
    passed = sum(ResultCard.model_validate(read_json(path)).gate.passed
                 for path in paths.research.glob("H-*/results/RC-*.json"))
    counts = Counter(card.status for card in cards)
    counters = "\n".join([
        "| Gösterge | Sayı |", "|---|---|",
        *(f"| {status} | {count} |" for status, count in sorted(counts.items())),
        f"| Toplam deneme | {len({row['trial_number'] for row in ledger})} |",
        f"| Kapıyı geçen sonuç | {passed} |",
    ])
    latest = {}
    for index, row in enumerate(read_jsonl(paths.lessons)):
        item = Lesson.model_validate(row)
        latest[item.lesson_id] = (index, item)
    lessons = [item for _, item in sorted(latest.values(), key=lambda pair: (pair[1].ts, pair[0]),
                                         reverse=True) if item.status == "active"]
    rejected = {card.id for card in cards if card.status == "rejected"}
    visible_graves = [entry for entry in load_graveyard(root) if entry.hypothesis_id not in rejected]
    graves = [item for _, item in sorted(enumerate(visible_graves),
                                        key=lambda pair: (pair[1].ts, pair[0]), reverse=True)]
    decisions = sorted(enumerate(Decision.model_validate(row) for row in read_jsonl(paths.decisions)),
                       key=lambda pair: (pair[1].ts, pair[0]), reverse=True)
    lesson_lines = [_lesson_line(item) for item in lessons]
    decision_lines = [f"- {item.decision_id} · {item.hypothesis_id or '—'} · {item.kind} · "
                      f"{_inline(item.summary)}" for _, item in decisions]
    grave_ids = {item.hypothesis_id for item in graves}
    families = {card.id: card.family for card in cards if card.id is not None}
    recent = sorted(cards, key=lambda card: (card.created, card.id or ""), reverse=True)[:3]
    recent_families = ", ".join(card.family for card in recent) or "—"
    hypothesis_lines = "\n".join([
        f"Son üç hipotezin ailesi: {recent_families}",
        "Öldürülen fikirler Mezarlık bölümünde.",
        *(f"- {card.id} · {card.status} · {card.family} · {card.mode} · {_inline(card.title)}"
          for card in cards if card.id not in grave_ids),
    ])
    coverage = _coverage(cards)
    focus = _focus(paths, hid) if hid else ""
    catalog = _catalog(root)
    guidance = _guidance(paths.notes)
    thresholds = _thresholds(root)
    fields = record_fields(hid is None)
    header = _header()
    decision_limit = 15
    lesson_limit = 40
    title_limit = 70

    def render() -> AnalystBriefing:
        orphans = [item for item in reversed(lessons[lesson_limit:]) if item.lesson_id not in raw_summary]
        orphan_section = ""
        if orphans:
            orphan_section = (
                "Bu dersler aktif listeden düştü ve özette anılmıyor. İncelemede kuralı ders kimliğiyle "
                "`state/summary.md` içindeki Kurallar bölümüne ekle veya mezarlıkta ya da başka bir kuralda "
                "karşılığı varsa dersi emekliye ayır.\n"
                + _limited_lines([_lesson_line(item) for item in orphans], 20, "sahipsiz ders")
            )
        text = _document([
            ("İnsan yönergeleri", guidance),
            ("Araştırma hafızası", summary), ("Sayaçlar", counters),
            ("Kapı eşikleri", thresholds), ("Aktif dersler", _limited_lines(lesson_lines, lesson_limit, "aktif ders")),
            ("Sahipsiz dersler", orphan_section),
            ("Mezarlık", _graveyard(graves, families, title_limit)),
            ("Mezarlık dışındaki hipotezler", "\n\n".join(part for part in (hypothesis_lines, coverage) if part)),
            ("Son kararlar", _limited_lines(decision_lines, decision_limit, "karar")),
            ("Odak hipotez", focus), ("Veri kataloğu", catalog),
            ("Kayıt alanları", fields),
        ], header)
        return AnalystBriefing(text, tuple(cuts), tuple(item.lesson_id for item in orphans))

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
    if len(briefing.text) > MAX_CONTEXT and len(lesson_lines) > 25:
        lesson_limit = 25
        cuts.append("Aktif dersler")
        briefing = render()
    return briefing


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
    parts.append(("Spec", _json(read_json(paths.spec_path(hid, version)))))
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
            best = best_result(results)
            parts.append(("Kapı kararı", _json({"passed": best.gate.passed,
                         "checks": [check.model_dump(mode="json") for check in best.gate.checks]})))
    parts.extend([
        ("Veri kataloğu", _catalog(root)),
        ("Strateji sözleşmesi", _optional(root / "templates" / "strategy.example.README.md")),
    ])
    if actor == "developer":
        source = _optional(root / "templates" / "strategy.example.py")
        if source:
            parts.append(("Örnek strateji", f"```python\n{source}\n```"))
    return _document(parts, _header())
