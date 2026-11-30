"""Resolve repository paths without depending on the working directory."""

from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
import tomllib

from lab.config import PathConfig, load_system_config
from lab.native_disk import assert_allowed_path, resolve_allowed_path


def repo_root() -> Path:
    current = resolve_allowed_path(Path.cwd(), label="repository cwd")
    for candidate in (current, *current.parents):
        config = resolve_allowed_path(candidate / "config" / "system.toml", label="repository configuration")
        if config.is_file():
            return candidate
    raise FileNotFoundError("Repository root not found: config/system.toml is missing")


@dataclass(frozen=True)
class Paths:
    root: Path
    config: PathConfig
    native: bool = False

    def resolve(self, value: str) -> Path:
        if self.native:
            return resolve_allowed_path(value, base=self.root, label="native configured path")
        return (self.root / value).resolve()

    @property
    def research(self) -> Path:
        return self.resolve(self.config.research_dir)

    @property
    def state(self) -> Path:
        return self.resolve(self.config.state_dir)

    @property
    def schemas(self) -> Path:
        return self.resolve(self.config.schemas_dir)

    @property
    def status(self) -> Path:
        return self.resolve(self.config.status_file)

    @property
    def notes(self) -> Path:
        return self.resolve(self.config.notes_file)

    @property
    def stop(self) -> Path:
        return self.resolve(self.config.stop_file)

    @property
    def data_dir(self) -> Path:
        return self.resolve(self.config.data_dir)

    @property
    def locked_dir(self) -> Path:
        return self.resolve(self.config.locked_dir)

    @property
    def data_quality_report(self) -> Path:
        return self.state / "data_quality.md"

    def hypothesis_dir(self, hid: str) -> Path:
        return self.research / hid

    def card_path(self, hid: str) -> Path:
        return self.hypothesis_dir(hid) / "card.json"

    def spec_path(self, hid: str, version: int) -> Path:
        return self.hypothesis_dir(hid) / f"spec_v{version}.json"

    def impl_note_path(self, hid: str, version: int) -> Path:
        return self.hypothesis_dir(hid) / f"impl_v{version}.json"

    def questions_path(self, hid: str) -> Path:
        return self.hypothesis_dir(hid) / "questions.jsonl"

    def results_dir(self, hid: str) -> Path:
        return self.hypothesis_dir(hid) / "results"

    @property
    def ledger(self) -> Path:
        return self.state / "ledger.jsonl"

    @property
    def decisions(self) -> Path:
        return self.state / "decisions.jsonl"

    @property
    def outcomes(self) -> Path:
        return self.state / "outcomes.jsonl"

    @property
    def events(self) -> Path:
        return self.state / "events.jsonl"

    @property
    def lessons(self) -> Path:
        return self.state / "lessons.jsonl"

    @property
    def graveyard(self) -> Path:
        return self.state / "graveyard.jsonl"

    @property
    def summary(self) -> Path:
        return self.state / "summary.md"

    @property
    def memory_curation(self) -> Path:
        return self.state / "memory_curation.json"

    @property
    def lock(self) -> Path:
        return self.state / ".lock"


def paths_for(root: Path) -> Paths:
    """Resolve native-owned paths or legacy environment overrides."""
    assert_allowed_path(root, label="repository root")
    root = resolve_allowed_path(root, label="repository root")
    resolve_allowed_path(root / "config" / "system.toml", label="system configuration")
    config = load_system_config(root).paths
    native_file = resolve_allowed_path(root / "config" / "native.toml", label="native configuration")
    native = {}
    native_active = False
    if native_file.is_file():
        with native_file.open("rb") as handle:
            native = tomllib.load(handle)
        native_active = native.get("runtime", {}).get("enabled", True) is True
    if native_active:
        values = native.get("paths", {})
        config = replace(config, **{field: values[field] for field in ("data_dir", "locked_dir") if field in values})
    overrides = {
        field: os.environ[variable]
        for field, variable in (("data_dir", "LAB_DATA_DIR"), ("locked_dir", "LAB_LOCKED_DIR"))
        if not native_active and variable in os.environ
    }
    installation = root / "state" / "native_installation.json"
    if native_active:
        installation = resolve_allowed_path(installation, label="native installation")
    if native_active and installation.is_file():
        receipt = json.loads(installation.read_text(encoding="utf-8"))
        if not isinstance(receipt, dict):
            raise ValueError("Native installation must be a JSON object")
        if "root" in receipt and receipt["root"] != str(root.resolve()):
            raise ValueError("Native installation path overrides belong to another checkout")
        for field in ("data_dir", "locked_dir"):
            if field in receipt:
                if not isinstance(receipt[field], str) or not receipt[field]:
                    raise ValueError("Invalid native installation path override")
                overrides[field] = receipt[field]
    return Paths(root, replace(config, **overrides), native=native_active)
