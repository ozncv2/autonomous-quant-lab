"""Render a Turkish status report using only repository records."""

from datetime import datetime
from pathlib import Path

from lab.config import load_system_config
from lab.context import build_analyst_briefing
from lab.memory import load_curation, load_lessons, tours_until_curation
from lab.paths import Paths, paths_for
from lab.registry import load_cards, load_graveyard
from lab.schemas import Answer, Decision, Event, HypothesisCard, Metrics, Question, ResultCard, RunRecord
from lab.state import TRANSITIONS, pick_next, resting_count
from lab.store import FileLock, atomic_write_text, process_started, read_json, read_jsonl
from lab.timeutil import to_istanbul, utcnow


INTERRUPTED = "Interrupted cycle"


def open_cycle(events: list[dict]) -> dict | None:
    """The last cycle_start that no cycle_end followed, if any."""
    current = None
    for row in events:
        if row.get("type") == "cycle_start":
            current = row
        elif row.get("type") == "cycle_end":
            current = None
    return current


def _inline(text: str) -> str:
    return text.replace("\r", " ").replace("\n", " ").replace("|", "\\|")


def _percent(value: float) -> str:
    return f"%{value * 100:.1f}".replace(".", ",")


def _run_state(paths: Paths, now: datetime) -> str:
    if paths.stop.exists():
        return "DURDURULDU (STOP dosyası var)"
    try:
        run = read_json(paths.state / "run.json")
        if end_ts := run.get("end_ts"):
            end = to_istanbul(datetime.fromisoformat(end_ts))
            return f"BOŞTA (son çalışma {end:%Y-%m-%d %H:%M} bitti: {run['result']})"

        start = to_istanbul(datetime.fromisoformat(run["start_ts"]))
        pid, started = run.get("pid"), run.get("started")
        if not (isinstance(pid, int) and isinstance(started, int) and process_started(pid) == started):
            return f"BOŞTA (son çalışma yarıda kesildi, başlangıç {start:%Y-%m-%d %H:%M})"

        try:
            pause = read_json(paths.state / "pause.json")
        except FileNotFoundError:
            pass
        else:
            until = to_istanbul(datetime.fromisoformat(pause["until"]))
            if until > now:
                return f"DURAKLADI (çalışma sürüyor, devam {until:%Y-%m-%d %H:%M})"
        return f"ÇALIŞIYOR ({run['tours']} tur, başlangıç {start:%Y-%m-%d %H:%M})"
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return "BOŞTA (çalışan tur yok)"


def _demo_candidates(paths: Paths, cards: list[HypothesisCard], results: list[ResultCard]) -> list[str]:
    by_id = {result.result_id: result for result in results}
    rows = []
    for card in cards:
        if card.status != "accepted" or card.current_spec_version is None:
            continue
        target = paths.hypothesis_dir(card.id) / f"holdout_v{card.current_spec_version}.json"
        if not target.is_file():
            continue
        saved = read_json(target)
        result = by_id.get(saved["result_id"])
        if result is None or result.validation is None:
            continue
        validation = result.validation
        holdout = Metrics.model_validate(saved["metrics"])
        demo = (Path(paths.config.research_dir) / card.id / "demoya_hazir.md").as_posix()
        validation_sharpe = f"{validation.sharpe:.2f}".replace(".", ",")
        holdout_sharpe = f"{holdout.sharpe:.2f}".replace(".", ",")
        rows.append(
            f"| {card.id} | {result.result_id} | {_percent(validation.net_return)} | {validation_sharpe} | "
            f"{_percent(validation.max_drawdown)} | {_percent(holdout.net_return)} | {holdout_sharpe} | "
            f"{_percent(holdout.max_drawdown)} | [demoya_hazir.md]({demo}) |"
        )
    if not rows:
        return ["Henüz yok."]
    return [
        "| Hipotez | Sonuç | Doğ. net getiri | Doğ. Sharpe | Doğ. en büyük düşüş | "
        "Kilitli net getiri | Kilitli Sharpe | Kilitli en büyük düşüş | Dosya |",
        "|" + "---|" * 9, *rows,
    ]


def render_status(root: Path) -> str:
    from lab.native.settings import native_enabled
    if native_enabled(root):
        from lab.native.status import render_native_status
        return render_native_status(root)
    paths = paths_for(root)
    now = utcnow()
    cards = load_cards(root)
    ledger = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)]
    decisions = [Decision.model_validate(row) for row in read_jsonl(paths.decisions)]
    events = [Event.model_validate(row) for row in read_jsonl(paths.events)]
    lessons = load_lessons(paths)
    curation = load_curation(paths)
    remaining = tours_until_curation(curation, resting_count(cards), load_system_config(root).memory.curate_every_tours)
    last = "henüz yok"
    if curation.get("last_ts"):
        when = to_istanbul(datetime.fromisoformat(curation["last_ts"]))
        last = f"{when:%Y-%m-%d %H:%M} İstanbul ({'ok' if curation['last_ok'] else 'başarısız'})"
    schedule = "zamanlama kapalı" if remaining is None else f"sonraki {remaining} tur sonra"
    results = [
        ResultCard.model_validate(read_json(path))
        for path in sorted(paths.research.glob("*/results/RC-*.json"))
    ]
    passed = sorted(
        (result for result in results if result.gate.passed and result.validation is not None),
        key=lambda result: (result.created, result.result_id), reverse=True,
    )
    state = _run_state(paths, now)
    lines = [
        "# Sistem durumu", "",
        f"Son güncelleme: {now:%Y-%m-%d %H:%M} UTC ({to_istanbul(now):%H:%M} İstanbul)",
        f"Durum: {state}", f"Hafıza derlemesi: son {last}, {schedule}", "", "## Sayaçlar", "",
        "| Gösterge | Değer |", "|---|---|",
        f"| Toplam hipotez | {len(cards)} |",
        f"| Toplam deneme (ledger satırı) | {len(ledger)} |",
        f"| Kapıyı geçen sonuç | {len(passed)} |",
        f"| Kilitli veri bakışı | {sum(row.zone == 'holdout' for row in ledger)} |",
        f"| İkinci sınavda elenen aday | {sum(card.status == 'rejected' for card in cards)} |",
        f"| Mezarlıktaki fikir | {len(load_graveyard(root))} |",
        f"| Aktif ders | {sum(lesson.status == 'active' for lesson in lessons)} |",
        "", "## Hipotezler (duruma göre)", "",
        "| Durum | Sayı | Kimlikler |", "|---|---|---|",
    ]
    for status in TRANSITIONS:
        ids = sorted(card.id for card in cards if card.status == status and card.id is not None)
        if ids:
            shown = ", ".join(ids[:10]) + (", …" if len(ids) > 10 else "")
            label = "holdout_test (ikinci sınav bekliyor)" if status == "holdout_test" else status
            lines.append(f"| {label} | {len(ids)} | {shown} |")
    actor, hid = pick_next(cards)
    next_job = "İkinci sınav" if actor == "holdout" else actor
    target = hid or ("hafıza derlemesi" if remaining == 0 else "yeni hipotez")
    lines.extend([
        "", "## Sıradaki iş", "", f"{next_job} → {target}",
        "", "## Demoya hazır adaylar", "", *_demo_candidates(paths, cards, passed),
        "", "## Kapıyı geçen adaylar", "",
    ])
    if passed:
        lines.extend([
            "| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |",
            "|---|---|---|---|---|---|",
        ])
        for result in passed[:10]:
            validation = result.validation
            sharpe = f"{validation.sharpe:.2f}".replace(".", ",")
            drawdown = max(result.research.max_drawdown, validation.max_drawdown)
            trades = result.research.trades + validation.trades
            lines.append(
                f"| {result.result_id} | {result.hypothesis_id} | {sharpe} | "
                f"{_percent(validation.net_return)} | {_percent(drawdown)} | {trades} |"
            )
    else:
        lines.append("Henüz yok.")
    lines.extend(["", "## Son kararlar", ""])
    for decision in sorted(decisions, key=lambda item: item.ts, reverse=True)[:10]:
        lines.append(
            f"- {decision.decision_id} · {decision.ts:%Y-%m-%d %H:%M} · "
            f"{decision.hypothesis_id or '-'} · {decision.kind} · {_inline(decision.summary)}"
        )
    if not decisions:
        lines.append("Henüz yok.")
    lines.extend(["", "## Son olaylar", ""])
    for event in sorted(events, key=lambda item: item.ts, reverse=True)[:15]:
        lines.append(
            f"- {event.ts:%Y-%m-%d %H:%M} · {event.actor} · {event.type} · "
            f"{event.hypothesis_id or '-'} · {_inline(event.message)}"
        )
    if not events:
        lines.append("Henüz yok.")
    questions: list[Question] = []
    answered: set[str] = set()
    for path in sorted(paths.research.glob("*/questions.jsonl")):
        for row in read_jsonl(path):
            if row.get("type") == "answer":
                answered.add(Answer.model_validate(row).question_id)
            else:
                questions.append(Question.model_validate(row))
    open_questions = [question for question in questions if question.question_id not in answered]
    lines.extend(["", "## Açık sorular", ""])
    for question in open_questions:
        lines.append(
            f"- {question.question_id} · {question.hypothesis_id} v{question.spec_version} · "
            f"{_inline(question.text[:120])}"
        )
    if not open_questions:
        lines.append("Yok.")
    gaps = root / "EKSIKLER.md"
    if gaps.is_file():
        count = sum(line.startswith("- [ ]") for line in gaps.read_text(encoding="utf-8").splitlines())
        lines.extend(["", "## Bilinen eksikler", "", f"{count} açık madde · [{gaps.name}]({gaps.name})"])

    alerts = []
    if events and (now - max(event.ts for event in events)).total_seconds() > 3 * 3600:
        alerts.append("Son olay 3 saatten eski")
    lock = FileLock(paths.state / "orchestrator.lock", stale_seconds=3 * 3600)
    holder = lock.holder_alive() if lock.path.exists() else None
    if holder is False:
        alerts.append("Döngü kilidi ölü bir sürece ait; sonraki döngü kilidi kaldırıp devam eder")
    unfinished = open_cycle([event.model_dump(mode="json") for event in events])
    if unfinished is not None and holder is not True:
        alerts.append(f"Son döngü yarıda kaldı: {unfinished['message']} "
                      f"{unfinished.get('hypothesis_id') or 'yeni'}, başlangıç {unfinished['ts'][:16]} UTC")
    interrupted = sum(event.type == "error" and event.message.startswith(INTERRUPTED)
                      and (now - event.ts).total_seconds() <= 24 * 3600 for event in events)
    if interrupted:
        alerts.append(f"Son 24 saatte {interrupted} döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)")
    crashes = sum(row.status == "crash" for row in ledger[-20:])
    if crashes:
        alerts.append(f"Son 20 denemenin {crashes}'i çöktü")
    briefings = [("odaksız", build_analyst_briefing(root))]
    latest = max(cards, key=lambda card: (card.updated, card.id or ""), default=None)
    if latest is not None and latest.id is not None:
        briefings.append((latest.id, build_analyst_briefing(root, latest.id)))
    for label, briefing in briefings:
        if briefing.cuts:
            alerts.append(f"Analist brifingi kısaltıldı ({label}) · {', '.join(briefing.cuts)}")
    lines.extend(["", "## Uyarılar", ""])
    lines.extend(f"- {alert}" for alert in alerts)
    if not alerts:
        lines.append("Yok.")
    return "\n".join(lines) + "\n"


def write_status(root: Path) -> Path:
    target = paths_for(root).status
    atomic_write_text(target, render_status(root))
    return target
