from dataclasses import asdict, dataclass
import hashlib
import json
from math import isfinite
from pathlib import Path
import tomllib
from typing import TYPE_CHECKING

from lab.config import load_data_config

if TYPE_CHECKING:
    from lab.schemas import Spec


def _identity(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class EvaluationPolicy:
    mode: str = "prospective"
    gate_policy: str = "legacy"
    max_drawdown: float = 0.25
    max_gross_exposure: float = 100.0

    def __post_init__(self) -> None:
        if not isinstance(self.mode, str) or not isinstance(self.gate_policy, str) or (self.mode, self.gate_policy) not in {
            ("prospective", "legacy"), ("retrospective_archive", "practical_historical_v1"),
        }:
            raise ValueError("Unsupported evaluation mode or gate policy")
        if (isinstance(self.max_drawdown, bool) or not isinstance(self.max_drawdown, (int, float))
                or not isfinite(self.max_drawdown) or not 0 < self.max_drawdown <= 1):
            raise ValueError("max_drawdown must be finite and within (0, 1]")
        if (isinstance(self.max_gross_exposure, bool) or not isinstance(self.max_gross_exposure, (int, float))
                or not isfinite(self.max_gross_exposure) or self.max_gross_exposure <= 0):
            raise ValueError("max_gross_exposure must be finite and positive")

    @property
    def historical(self) -> bool:
        return self.mode == "retrospective_archive"

    @property
    def policy_id(self) -> str:
        return _identity(asdict(self))


def load_evaluation_policy(root: Path) -> EvaluationPolicy:
    path = root / "config" / "native.toml"
    if not path.is_file():
        return EvaluationPolicy()
    with path.open("rb") as handle:
        config = tomllib.load(handle)
    section = config.get("evaluation")
    if not isinstance(section, dict):
        raise ValueError("native.toml requires an evaluation section")
    required = {"mode", "gate_policy", "max_drawdown", "max_gross_exposure"}
    if set(section) != required:
        raise ValueError("evaluation must define mode, gate_policy, max_drawdown and max_gross_exposure")
    return EvaluationPolicy(**section)


def split_id(root: Path) -> str:
    config = load_data_config(root)
    return _identity({name: str(getattr(config, name)) for name in (
        "window_start", "research_end", "validation_end", "holdout_start", "evaluation_start", "window_end",
    )})


def evaluation_context(root: Path, spec: "Spec") -> dict[str, str]:
    policy = load_evaluation_policy(root)
    split = split_id(root)
    protocol = spec.evidence_protocol.model_dump(mode="json") if spec.evidence_protocol else None
    return {
        "evaluation_mode": policy.mode, "gate_policy": policy.gate_policy,
        "policy_id": policy.policy_id, "split_id": split,
        "protocol_id": _identity({"policy": policy.policy_id, "split": split, "evidence": protocol}),
    }
