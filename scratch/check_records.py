"""Final self-check: summary length and the records of H-0002."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
text = (ROOT / "state" / "summary.md").read_text(encoding="utf-8")
print("summary words:", len(text.split()))
card = json.loads((ROOT / "research" / "H-0002" / "card.json").read_text(encoding="utf-8"))
print("card:", card["id"], card["status"], "spec version", card["current_spec_version"], "family", card["family"])
spec = json.loads((ROOT / "research" / "H-0002" / "spec_v1.json").read_text(encoding="utf-8"))
print("spec:", spec["hypothesis_id"], spec["version"], spec["timeframe"], spec["parameters"])
for name in ("decisions", "lessons"):
    rows = [json.loads(x) for x in (ROOT / "state" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    for r in rows[-3:]:
        print(name, r.get("decision_id") or r.get("lesson_id"), r.get("hypothesis_id", ""), r.get("kind", r.get("status")), len(r.get("text", r.get("summary", ""))))
