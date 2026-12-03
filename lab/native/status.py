from collections import Counter
from pathlib import Path

from lab.native.bootstrap import runtime_status
from lab.native.contracts import LANES
from lab.paths import paths_for
from lab.registry import load_cards
from lab.schemas import RunRecord
from lab.store import read_json, read_jsonl
from lab.timeutil import to_istanbul, utcnow


def _inline(value) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").replace("|", "\\|")


def render_native_status(root: Path) -> str:
    paths = paths_for(root)
    observed = runtime_status(root)
    now = utcnow()
    ownership = paths.state / "native_ownership.json"
    owned = set(read_json(ownership).get("hypotheses", [])) if ownership.is_file() else set()
    cards = load_cards(root)
    native = [card for card in cards if card.id in owned]
    inherited = [card for card in cards if card.id not in owned]
    missing = owned - {card.id for card in native}
    ledger = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)
              if row.get("hypothesis_id") in owned]
    rounds = read_jsonl(paths.state / "native_rounds.jsonl")
    decisions = read_jsonl(paths.state / "native_decisions.jsonl")
    lessons = read_jsonl(paths.state / "native_lessons.jsonl")
    exposures = {row["exposure_id"] for row in read_jsonl(paths.state / "test_exposures.jsonl")
                 if row.get("hypothesis_id") in owned}
    if observed["stopped"]:
        state = "DURDURULDU (STOP dosyası var; çalışan görevler sonlanmış sayılmaz)"
    elif observed["service_verified_running"]:
        state = "KONTROL SERVİSİ ÇALIŞIYOR (süreç kimliği ve güncel heartbeat doğrulandı)"
    elif not observed["installed"]:
        state = "KURULUM BEKLİYOR (yerel bootstrap kaydı yok)"
    else:
        state = "CANLI SERVİS DOĞRULANMADI (yerel kayıt çalışır süreç kanıtı değildir)"
    lines = [
        "# Antigravity native sistem durumu", "",
        f"Son gözlem: {now:%Y-%m-%d %H:%M} UTC ({to_istanbul(now):%H:%M} İstanbul)",
        f"Durum: {state}", "",
        "Bu rapor üretildiği anın gözlemidir. Kontrol servisinin çalışması, modelin o anda yanıt "
        "ürettiği veya karlı strateji bulunduğu anlamına gelmez. Eski A döngüsünün süreç kayıtları "
        "native çalışma durumu olarak kullanılmaz.", "",
        "## Yerel kurulum", "",
        "| Gösterge | Gözlem |", "|---|---|",
        f"| Bootstrap kayıt dosyası | {'Var' if observed['installed'] else 'Yok'} |",
        f"| Görev kuyruğu dosyası | {'Var' if observed['queue_exists'] else 'Yok'} |",
        f"| Kayıtlı normal konuşma | {len(observed['lanes'])}/{len(LANES)} |", "",
        "Dosya ve konuşma kaydı tek başına gerçek kurulum kabulü değildir. Güncel kontrol için "
        "`python -m lab native status`, tam kabul için `python -m lab native preflight --strict` "
        "kullanılır. İlk kurulum [ANTIGRAVITY_START.md](ANTIGRAVITY_START.md) içindedir.", "",
        "## B araştırması", "",
        "| Gösterge | Değer |", "|---|---|",
        f"| B sistemine ait hipotez | {len(native)} |",
        f"| Tamamlanan native araştırma turu | {len(rounds)} |",
        f"| B ölçüm kaydı (ledger satırı) | {len(ledger)} |",
        f"| B tarihsel test adayı | {len(exposures)} |",
        f"| qualified_historical aday | {sum(card.status == 'qualified_historical' for card in native)} |",
        f"| Native ders kaydı | {len(lessons)} |",
        f"| Devralınan tarihsel hipotez | {len(inherited)} |", "",
        "B sahipliği `state/native_ownership.json` ile belirlenir. Devralınan A hipotezleri ve "
        "sonuçları başlangıç hafızasıdır; yeni B üretimi veya native başarı olarak sayılmaz.", "",
        "## Native adaylar", "",
    ]
    if native:
        lines.extend(["| Durum | Sayı | Kimlikler |", "|---|---|---|"])
        for status, count in sorted(Counter(card.status for card in native).items()):
            ids = sorted(card.id for card in native if card.status == status)
            shown = ", ".join(ids[:10]) + (", …" if len(ids) > 10 else "")
            lines.append(f"| {_inline(status)} | {count} | {shown} |")
    else:
        lines.append("Henüz B sistemine kayıtlı aday yok.")
    lines.extend(["", "## Görev kuyruğu", ""])
    populated = {state: count for state, count in observed["queue"]["counts"].items() if count}
    if populated:
        lines.extend(["| Kayıtlı görev durumu | Sayı |", "|---|---|"])
        lines.extend(f"| {_inline(state)} | {count} |" for state, count in populated.items())
    else:
        lines.append("Kayıtlı native görev yok.")
    active_batch = observed["queue"].get("active_batch")
    if active_batch:
        lines.extend([
            "",
            f"Aktif paralel batch: `{_inline(active_batch['batch_id'])}` ({_inline(active_batch['state'])}, "
            f"{_inline(active_batch['pair_kind'])} / {_inline(active_batch['group_key'])}).",
        ])
    lines.extend(["", "Kuyruktaki RUNNING/DISPATCHED etiketi tek başına canlı model kanıtı değildir. "
                  "Terminal kanıtı bilinmeyen görev, tamamlanmış veya yeniden kullanılabilir sayılmaz.",
                  "", "## Son native kararlar", ""])
    for row in decisions[-10:][::-1]:
        lines.append(f"- {_inline(row.get('ts', ''))} · {_inline(row.get('hypothesis_id') or '-')} · "
                     f"{_inline(row.get('action', ''))} · {_inline(str(row.get('rationale', ''))[:500])}")
    if not decisions:
        lines.append("Henüz native karar kaydı yok.")
    lines.extend(["", "## Sınırlar ve gözlem hataları", "",
                  "[EKSIKLER.md](EKSIKLER.md), eski açık maddelerin native karşılığını ve devam eden "
                  "araştırma sınırlarını açıklar. Eski kutular kurulum engeli sayısı olarak kullanılmaz. "
                  "Başarılı tarihsel ürün canlı piyasa başarısı değildir.", ""])
    warnings = list(observed["errors"])
    if missing:
        warnings.append("Native sahiplik kaydında kartı bulunamayan kimlikler: " + ", ".join(sorted(missing)))
    if warnings:
        lines.extend(f"- {_inline(warning)}" for warning in warnings)
    else:
        lines.append("Bu durum raporu okunurken kayıt hatası gözlenmedi; gerçek App kabulü yerine geçmez.")
    return "\n".join(lines) + "\n"
