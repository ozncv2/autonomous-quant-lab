"""Briefing sections that save an agent from looking things up: results in full, record fields."""

import json

from pydantic import BaseModel

from lab.paths import Paths
from lab.schemas import Decision, HypothesisCard, Lesson, Outcome, ResultCard, RunRecord, Spec
from lab.store import read_json, read_jsonl


def _inline(text: str) -> str:
    return text.replace("\r", " ").replace("\n", " ").replace("|", "\\|")


def _number(value: float | None) -> str:
    return "—" if value is None else f"{value:.4g}"


def result_details(paths: Paths, hid: str, version: int | None) -> str:
    """Everything a review needs from the result cards, the ledger and the scored prediction."""
    results = [result for path in sorted(paths.results_dir(hid).glob("RC-*.json"))
               if (result := ResultCard.model_validate(read_json(path))).spec_version == version]
    rows = [row for data in read_jsonl(paths.ledger)
            if (row := RunRecord.model_validate(data)).hypothesis_id == hid and row.spec_version == version]
    params = {row.run_id: row.params for row in rows}
    blocks = []
    if results:
        lines = [
            "| Sonuç | Koşular | Varyant | Parametreler | Kapı | Arş. net | Arş. Sharpe | Arş. düşüş | Arş. işlem | "
            "Doğ. net | Doğ. Sharpe | Doğ. düşüş | Doğ. işlem | Doğ. ücret | Doğ. fonlama | Doğ. maruziyet | "
            "Maliyet stresi net | Gecikme net | En iyi ay hariç (doğ.) | Deflated Sharpe |",
            "|" + "---|" * 20,
        ]
        for result in results:
            research, validation = result.research, result.validation
            chosen = next((params[rid] for rid in result.run_ids if rid in params), {})
            lines.append(
                f"| {result.result_id} | {', '.join(result.run_ids)} | {_inline(result.variant_id)} | "
                f"{_inline(json.dumps(chosen, ensure_ascii=False))} | {'geçti' if result.gate.passed else 'kaldı'} | "
                f"{_number(research.net_return)} | {_number(research.sharpe)} | {_number(research.max_drawdown)} | "
                f"{research.trades} | {_number(validation.net_return)} | {_number(validation.sharpe)} | "
                f"{_number(validation.max_drawdown)} | {validation.trades} | {_number(validation.fees_paid)} | "
                f"{_number(validation.funding_paid)} | {_number(validation.exposure)} | "
                f"{_number(result.stress.cost_stress_net_return)} | {_number(result.stress.delay_net_return)} | "
                f"{_number(validation.ex_best_month_net_return)} | {_number(result.deflated_sharpe)} |"
            )
        blocks.append("\n".join(lines))
        failed = [
            f"- {result.result_id}: " + "; ".join(
                f"{check.name} = {_number(check.value)} (gereken {check.op} {_number(check.threshold)})"
                for check in result.gate.checks if not check.passed)
            for result in results if not result.gate.passed
        ]
        if failed:
            blocks.append("Başarısız kontroller:\n" + "\n".join(failed))
    broken = [f"- {row.run_id} · {row.variant_id} · {row.zone} · {row.status}: {_inline(row.error or '')}"
              for row in rows if row.status != "ok"]
    if broken:
        blocks.append("Çöken ya da geçersiz varyantlar (performans değeri yok):\n" + "\n".join(broken))
    ids = {result.result_id for result in results}
    outcome = next((item for data in reversed(read_jsonl(paths.outcomes))
                    if (item := Outcome.model_validate(data)).result_id in ids), None)
    spec_path = paths.spec_path(hid, version) if version is not None else None
    if outcome is not None and spec_path is not None and spec_path.is_file():
        spec = Spec.model_validate(read_json(spec_path))
        scored = [
            f"- {item.metric}: tahmin {_number(item.low)} – {_number(item.high)}, gerçekleşen "
            f"{_number(outcome.actual.get(item.metric))}"
            + ("" if item.metric not in outcome.actual else
               " (isabet)" if item.low <= outcome.actual[item.metric] <= item.high else " (ıska)")
            for item in spec.prediction
        ]
        if scored:
            blocks.append(f"Tahmin karşılaştırması (puanlanan sonuç {outcome.result_id}, en yüksek doğrulama "
                          "Sharpe'lı varyant; spec'in önceden seçtiği ileri aday bundan farklı olabilir):\n"
                          + "\n".join(scored))
    return "\n\n".join(blocks)


def _kind(spec: dict, defs: dict) -> str:
    if "$ref" in spec:
        return spec["$ref"].rsplit("/", 1)[1]
    if "anyOf" in spec:
        return " | ".join(_kind(option, defs) for option in spec["anyOf"])
    if "enum" in spec:
        return "one of " + ", ".join(json.dumps(value, ensure_ascii=False) for value in spec["enum"])
    kind = spec.get("type", "any")
    if kind == "array":
        kind = f"list of {_kind(spec.get('items', {}), defs)}"
    limits = [f"{label} {spec[key]}" for key, label in (
        ("minLength", "min length"), ("maxLength", "max length"), ("minItems", "min items"),
        ("maxItems", "max items"), ("minimum", ">="), ("maximum", "<="), ("exclusiveMinimum", ">"),
    ) if key in spec]
    return kind + (f" ({', '.join(limits)})" if limits else "")


def _fields(schema: dict, defs: dict, skip: frozenset[str]) -> list[str]:
    required = set(schema.get("required", []))
    return [f"  - {name}{'' if name in required else ' (optional)'}: {_kind(spec, defs)}"
            for name, spec in schema.get("properties", {}).items() if name not in skip]


def record_fields(new_card: bool) -> str:
    """Field names, types and limits of the records an analyst writes, from the live models."""
    wanted: list[tuple[str, type[BaseModel], frozenset[str]]] = []
    if new_card:
        wanted.append(("Draft card (`lab register <file>`)", HypothesisCard, frozenset({
            "id", "created", "updated", "status", "fingerprint", "similar_to", "revision_count",
            "current_spec_version"})))
    wanted.append(("Spec (`lab add-spec <file>`)", Spec, frozenset({"created"})))
    wanted.append(("Decision (`lab decide <file>`)", Decision, frozenset({"decision_id", "ts"})))
    lines, nested = [], {}
    for title, model, skip in wanted:
        schema = model.model_json_schema()
        nested.update(schema.get("$defs", {}))
        lines.append(f"- {title}")
        lines.extend(_fields(schema, nested, skip))
    nested.pop("SimilarRef", None)  # set by the registry, never written by an agent
    for name, schema in sorted(nested.items()):
        if schema.get("type") == "object":
            lines.append(f"- {name}")
            lines.extend(_fields(schema, nested, frozenset()))
        elif "enum" in schema:
            lines.append(f"- {name}: {_kind(schema, nested)}")
    text = Lesson.model_json_schema()["properties"]["text"]
    lines.append(f"- Lesson (`lab lesson ...`): text {_kind(text, nested)}")
    lines.append("- In a prediction, low must not exceed high. A too-similar card needs a novelty_note of at "
                 "least 40 characters.")
    return "\n".join(lines)
