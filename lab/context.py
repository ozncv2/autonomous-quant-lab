"""Build role-specific briefings from the repository's research records."""

from collections import Counter
import json
from pathlib import Path
import re
import tomllib

from lab.paths import Paths, paths_for
from lab.registry import load_card, load_cards, load_graveyard
from lab.schemas import Decision, Lesson, ResultCard, RunRecord
from lab.store import read_json, read_jsonl
from lab.timeutil import to_iso, utcnow


MARKER = "[... kısaltıldı]"
MAX_CONTEXT = 60_000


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


def _results(paths: Paths, hid: str, version: int | None) -> list[ResultCard]:
    return [result for path in sorted(paths.results_dir(hid).glob("RC-*.json"))
            if (result := ResultCard.model_validate(read_json(path))).spec_version == version]


def _result_table(paths: Paths, hid: str, version: int | None) -> str:
    results = _results(paths, hid, version)
    if not results:
        return ""
    runs = {row.run_id: row for data in read_jsonl(paths.ledger)
            if (row := RunRecord.model_validate(data)).hypothesis_id == hid}
    lines = [
        "| Sonuç | Varyant | Parametreler | Araştırma net getiri | Araştırma Sharpe | "
        "Doğrulama net getiri | Doğrulama Sharpe | En büyük düşüş | İşlem | Kapı geçti | Başarısız kontroller |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for result in results:
        params = next((runs[rid].params for rid in result.run_ids if rid in runs), {})
        research, validation = result.research, result.validation
        lines.append(
            f"| {result.result_id} | {_inline(result.variant_id)} | "
            f"{_inline(json.dumps(params, ensure_ascii=False))} | {research.net_return:g} | "
            f"{research.sharpe:g} | {validation.net_return:g} | {validation.sharpe:g} | "
            f"{max(research.max_drawdown, validation.max_drawdown):g} | "
            f"{research.trades + validation.trades} | {result.gate.passed} | "
            f"{_inline(', '.join(result.gate.failed)) or '—'} |"
        )
    return "\n".join(lines)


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
    parts.append(("Sonuçlar", _result_table(paths, hid, version)))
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


def _analyst(root: Path, paths: Paths, hid: str | None, header: str) -> str:
    cards = load_cards(root)
    summary = _short(_optional(paths.summary), 10_000)
    ledger = read_jsonl(paths.ledger)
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
                                         reverse=True) if item.status == "active"][:40]
    graves = sorted(enumerate(load_graveyard(root)), key=lambda pair: (pair[1].ts, pair[0]),
                    reverse=True)[:60]
    decisions = sorted(enumerate(Decision.model_validate(row) for row in read_jsonl(paths.decisions)),
                       key=lambda pair: (pair[1].ts, pair[0]), reverse=True)[:15]
    lesson_lines = [f"- {item.lesson_id} · {item.evidence_strength} · "
                    f"{', '.join(item.scope)} · {_inline(item.text)}" for item in lessons]
    grave_lines = [f"- {item.hypothesis_id} · {_inline(item.title)} · "
                   f"{_inline(_short(item.cause_of_death, 160))} · yeniden açma: "
                   f"{_inline(_short(item.reopen_condition, 1_000)) or '—'}" for _, item in graves]
    decision_lines = [f"- {item.decision_id} · {item.hypothesis_id or '—'} · {item.kind} · "
                      f"{_inline(item.summary)}" for _, item in decisions]
    hypothesis_lines = "\n".join(f"- {card.id} · {card.status} · {card.family} · {card.mode} · "
                                 f"{_inline(card.title)}" for card in cards)
    coverage = _coverage(cards)
    focus = _focus(paths, hid) if hid else ""
    catalog = _catalog(root)

    def render() -> str:
        return _document([
            ("İnsan yönergeleri", _guidance(paths.notes)),
            ("Araştırma hafızası", summary), ("Sayaçlar", counters),
            ("Kapı eşikleri", _thresholds(root)), ("Aktif dersler", "\n".join(lesson_lines)),
            ("Mezarlık", "\n".join(grave_lines)),
            ("Tüm hipotezler", "\n\n".join(text for text in (hypothesis_lines, coverage) if text)),
            ("Son kararlar", "\n".join(decision_lines)),
            ("Odak hipotez", focus), ("Veri kataloğu", catalog),
        ], header)

    text = render()
    if len(text) > MAX_CONTEXT:
        coverage = ""
        text = render()
    for lines, keep in ((grave_lines, 20), (decision_lines, 5), (lesson_lines, 15)):
        if len(text) > MAX_CONTEXT and len(lines) > keep:
            del lines[keep:]
            lines.append(f"- {MARKER}")
            text = render()
    if len(text) > MAX_CONTEXT and summary:
        budget = len(summary) - (len(text) - MAX_CONTEXT)
        summary = _short(summary, max(len(MARKER), budget))
        text = render()
    # Required focus/catalog content takes precedence if it alone exceeds the budget.
    return text


def build_context(root: Path, actor: str, hid: str | None = None) -> str:
    if actor not in {"analyst", "developer", "auditor"}:
        raise ValueError(f"Unknown briefing actor: {actor}")
    if actor != "analyst" and hid is None:
        raise ValueError(f"{actor} briefing requires a hypothesis id")
    paths = paths_for(root)
    header = f"# Brifing\n\nOluşturulma: {to_iso(utcnow())}\n"
    if actor == "analyst":
        return _analyst(root, paths, hid, header)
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
        results = _results(paths, hid, version)
        if results:
            best = max(results, key=lambda item: item.validation.sharpe)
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
    return _document(parts, header)
