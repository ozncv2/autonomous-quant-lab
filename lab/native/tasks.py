import hashlib
from pathlib import Path

from lab.config import load_data_config, load_system_config
from lab.native.context import focus, history, render_output_contract, render_task, render_task_turns
from lab.native.queue import NativeQueue, QueueError
from lab.native.results import result_schema
from lab.native.settings import controller_enabled, digest, file_hash, runtime_dir, settings, source_identity
from lab.paths import paths_for
from lab.policy import load_evaluation_policy
from lab.registry import load_card
from lab.store import append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import to_iso, utcnow


SKILLS = {"idea": "analysis", "critique": "analysis", "synthesis": "synthesis",
          "developer": "develop", "audit": "audit", "review": "synthesis", "data": "data"}
INSTRUCTIONS = {
    "idea": "Independently propose one specific executable Hyblock-centered hypothesis. Use the full card and spec schema. Register an evidence_protocol with explicit eligible variants before measurements. Choose an underexplored mechanism from coverage. State sourced facts versus assumptions. Past tests are historical feedback. Do not inspect another worker's proposal.",
    "critique": "Independently challenge the supplied anonymous proposals against the frozen evidence. Identify real implementability, timing and risk defects and propose concrete repairs. Statistical uncertainty is a warning. Do not see another critic's output.",
    "synthesis": "Synthesize the independently generated proposals and critiques into one executable card and full spec. Resolve concrete defects. Require at least one actually used hb_ input, an evidence_protocol and leverage <=1. Choose no_candidate only when the current proposals cannot be repaired; the next round continues. Choose needs_data only for a concrete free auxiliary source need.",
    "developer": "Implement exactly the frozen spec as strategy source in the structured output, with an implementation note. The controller writes the files. Use TIMEFRAME, DATASETS, SYMBOLS and target_weights(ctx, params). Use only allowed imports (numpy, numpy.linalg, numpy.fft, numpy.random, numpy.typing, pandas, pandas.api.types, math, statistics, typing, dataclasses, functools, itertools, collections, collections.abc, lab.harness.api), declare a spec Hyblock dataset in DATASETS, and read it via ctx.hyblock(). If previous_implementation_failure is supplied, fix every reported mechanical defect against the same frozen spec without silently altering its economics. Do not read files, execute commands, edit framework code or view test data. If the spec is ambiguous, ask one concrete blocking question with options. Include no comments or emojis in generated source.",
    "audit": "Independently audit the frozen candidate, code, spec, leak evidence and train/validation results. Echo its exact candidate_id. Return specific findings with literal source/spec quotes and correct source lines when applicable. Critical/major findings must identify an actual correctness, timing, spec or risk defect. Treat Sharpe, statistical confidence, sample size and stress as warnings. Do not see the other auditor's report.",
    "review": "Review this candidate's current evidence. Revise with a full next spec, answer a blocking question, retire the candidate for a concrete reason, or promote an audit_passed candidate to its historical test. Do not veto solely for low significance, small sample, Sharpe or stress. Do not optimize against the same candidate's test result. A retired candidate never stops the research campaign.",
    "data": "Find a relevant zero-cost public source for the supplied request. Use native web search if available. Return a declarative FreeSource descriptor with documented license, historical availability and revision semantics, or an honest unavailable result. No authentication, purchase, Hyblock API calls, generated adapter code or model/provider calls. Never guess an availability timestamp for revised data.",
}
REVIEW_LENSES = {
    "analysis-carbon": "Prioritize a causal market mechanism and a small, interpretable Hyblock rule. Explain why the effect could survive costs and when it should fail.",
    "analysis-neon": "Independently prioritize underexplored regimes, counterexamples and alternative Hyblock interactions. Prefer evidence-supported diversity over another name for a previously rejected idea.",
    "audit-carbon": "Prioritize timing, data availability, causality, execution accounting and reproducibility. Still report any concrete correctness defect you identify.",
    "audit-neon": "Independently prioritize spec fidelity, exposure, cost sensitivity and implementation edge cases. Still report any concrete correctness defect you identify.",
}
EXPLICIT_SCHEMA_KINDS = frozenset({"idea", "synthesis"})
ANALYSIS_EXTRA_CONTRACT_RULES = (
    'If outcome is "candidate", both card and spec must be non-null objects; if outcome is "needs_data", data_requests must be a non-empty list.',
    "Every executable candidate spec must include a non-null evidence_protocol.",
    "Every item in spec.prediction must satisfy low <= high.",
    "Parameter names in spec.parameters must be unique, and values inside each parameter must be unique.",
    "spec.evidence_protocol.eligible_variants must contain unique zero-padded variant IDs (p01..pNN) within the total parameter combination count (product of parameter value counts, or 1 when parameters is empty).",
    "card.data_inputs and spec.data_inputs must contain the same normalized dataset names, include at least one hb_ dataset, keep spec.leverage within the policy max_gross_exposure limit, keep total parameter combinations within implementation_limits.max_param_combinations, and use a supported timeframe from implementation_limits.timeframes and a valid gate_profile.",
)


def queue_for(root: Path) -> NativeQueue:
    return NativeQueue(runtime_dir(root) / "queue.sqlite3",
                       max_active=int(settings(root)["runtime"].get("max_active", 2)))


def remember(root: Path, key: str, text: str, *, hid: str | None = None, category: str = "observation",
             evidence: list[str] | None = None) -> None:
    path = paths_for(root).state / "native_lessons.jsonl"
    if any(row.get("key") == key for row in read_jsonl(path)):
        return
    append_jsonl(path, {"key": key, "ts": to_iso(utcnow()), "hypothesis_id": hid,
                        "category": category, "text": text, "evidence": evidence or []})


def owned(root: Path) -> dict:
    path = paths_for(root).state / "native_ownership.json"
    return read_json(path) if path.is_file() else {"system_id": "antigravity-native", "hypotheses": []}


def own(root: Path, hid: str) -> None:
    value = owned(root)
    if hid not in value["hypotheses"]:
        value["hypotheses"].append(hid)
        atomic_write_json(paths_for(root).state / "native_ownership.json", value)


def _task_id(key: str) -> str:
    return "task-" + hashlib.sha256(key.encode()).hexdigest()[:32]


def lookup(queue: NativeQueue, key: str):
    try:
        return queue.get(_task_id(key))
    except QueueError:
        return None


def enqueue(root: Path, queue: NativeQueue, *, kind: str, lane: str, key: str, context: dict,
            hid: str | None = None, round_id: str | None = None, instruction: str = ""):
    existing = lookup(queue, key)
    if existing is not None:
        return existing
    skill_root = root / ".agents" / "skills"
    skill = (skill_root / f"ag-native-{SKILLS[kind]}" / "SKILL.md").read_text(encoding="utf-8")
    protocol = (skill_root / "ag-native-protocol" / "SKILL.md").read_text(encoding="utf-8")
    identity = source_identity(root)
    hashes = {"source_hash": identity["source_hash"], "policy_id": load_evaluation_policy(root).policy_id,
              "context_sha256": digest(context), "workflow_sha256": file_hash(root / "workflows/native_task.py")}
    if controller_enabled(root):
        profile = "hyblock-data-worker" if kind == "data" else "hyblock-research-worker"
        hashes["worker_profile_sha256"] = file_hash(root / ".agents/agents" / (profile + ".md"))
        instruction = instruction + "\n" + REVIEW_LENSES.get(lane, "")
    if context.get("candidate_id"):
        hashes["candidate_id"] = context["candidate_id"]
    schema = result_schema(kind)
    output_contract = None
    if kind in EXPLICIT_SCHEMA_KINDS:
        output_contract = render_output_contract(kind, schema, extra_rules=ANALYSIS_EXTRA_CONTRACT_RULES)
    delivery = render_task_turns(
        kind, context, INSTRUCTIONS[kind] + "\n" + instruction, protocol + "\n" + skill,
        output_contract=output_contract,
    )
    payload = {"kind": kind, "role": SKILLS[kind], "prompt": delivery["prompt"],
               "output_schema": schema, "hashes": hashes,
               "context": context, "hid": hid, "round_id": round_id, "node_key": key,
               "source_commit": identity["source_commit"]}
    if delivery["mode"] == "multi_turn":
        payload["prompt_turns"] = {"standing": delivery["standing"], "turns": delivery["turns"]}
    return queue.enqueue(kind, payload, lane, key)


PRE_DISPATCH_REFRESH_REASONS = (
    "Framework source changed before dispatch",
    "Pinned lane workflow must be refreshed before dispatch",
)
POST_DISPATCH_REFRESH_REASONS = (
    "Framework source changed after dispatch",
    "Workflow changed after dispatch",
)


def _is_framework_refresh_failure(job) -> bool:
    if job is None or job.state != "FAILED":
        return False
    reason = job.reason or ""
    if job.attempt_id is None and any(marker in reason for marker in PRE_DISPATCH_REFRESH_REASONS):
        return True
    return any(marker in reason for marker in POST_DISPATCH_REFRESH_REASONS)


def node(root: Path, queue: NativeQueue, *, key: str, **kwargs):
    count = int(settings(root)["runtime"].get("max_task_attempts", 3))
    max_refreshes = 3
    attempt_failures = 0
    refresh_failures = 0
    generation = 0
    previous = None
    last_real_failure = None
    while attempt_failures < count and refresh_failures <= max_refreshes:
        current_key = key if generation == 0 else f"{key}:repair:{generation}"
        current = lookup(queue, current_key)
        if current is None:
            context = dict(kwargs.pop("context"))
            if last_real_failure is not None:
                context["previous_task_failure"] = {"task_id": last_real_failure.task_id, "reason": last_real_failure.reason}
            return enqueue(root, queue, key=current_key, context=context, **kwargs)
        if current.state != "FAILED":
            return current
        previous = current
        if _is_framework_refresh_failure(current):
            refresh_failures += 1
        else:
            attempt_failures += 1
            last_real_failure = current
        generation += 1
    return previous


def schedule_data(root: Path, queue: NativeQueue, requests: list[str], origin: str) -> None:
    for index, request in enumerate(requests):
        enqueue(root, queue, kind="data", lane="data-neon", key=f"data:{origin}:{index}",
                context={"request": request, "origin": origin, "catalog": history(root)["catalog"],
                         "free_sources": history(root).get("free_sources", [])})


def hypothesis_context(root: Path, hid: str, kind: str) -> dict:
    context = focus(root, hid, auditor=kind == "audit", developer=kind == "developer")
    context["native_lessons"] = [row for row in read_jsonl(paths_for(root).state / "native_lessons.jsonl")
                                  if row.get("hypothesis_id") == hid][-20:]
    if kind == "audit":
        from lab.harness.holdout import candidate_for_audit
        binding = candidate_for_audit(root, hid, load_card(root, hid).current_spec_version)
        context["candidate_id"] = binding["candidate_id"]
        context["candidate_binding"] = binding
    return context


def round_context(root: Path, round_id: str) -> dict:
    config = load_system_config(root)
    data = load_data_config(root)
    result = history(root)
    result.update(round_id=round_id, trading={"initial_capital_usdt": config.trading.initial_capital_usdt,
                  "taker_fee": config.trading.taker_fee, "slippage_bps": config.trading.slippage_bps},
                  split={key: str(getattr(data, key)) for key in
                         ("window_start", "research_end", "validation_end", "holdout_start", "window_end")},
                  implementation_limits={"max_param_combinations": config.loop.max_param_combos_per_spec,
                                         "timeframes": list(config.harness.timeframes)})
    return result
