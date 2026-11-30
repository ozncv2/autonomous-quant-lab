from pathlib import Path
import re
from typing import Any, Self

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, model_validator

from lab.paths import paths_for
from lab.store import read_json


EXTERNAL_NAME = re.compile(r"^free_[a-z][a-z0-9_]{0,39}_[a-f0-9]{24}$")


class ExternalRelease(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    dataset: str
    data_release_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    descriptor_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    descriptor: dict[str, Any]
    columns: dict[str, str]
    symbols: list[str]
    raw_path: str
    descriptor_path: str
    partitions: dict[str, str]
    rows: int = Field(ge=0)
    quality: dict[str, Any]

    @model_validator(mode="after")
    def valid_identity_and_schema(self) -> Self:
        if not EXTERNAL_NAME.fullmatch(self.dataset) or not self.dataset.endswith(self.data_release_id[:24]):
            raise ValueError("Invalid immutable external dataset identity")
        if self.columns.get("ts") != "int64" or self.columns.get("available_ts") != "int64":
            raise ValueError("External datasets require integer event and availability timestamps")
        if any(dtype != "float64" for column, dtype in self.columns.items() if column not in {"ts", "available_ts"}):
            raise ValueError("External value columns must be float64")
        if "symbol" in self.columns:
            raise ValueError("Symbol is supplied by the declared partition scope")
        return self


def catalog(root: Path) -> list[dict[str, Any]]:
    path = paths_for(root).data_dir / "external" / "catalog.json"
    if not path.is_file():
        return []
    value = read_json(path)
    if value.get("version") != 1 or not isinstance(value.get("releases"), list):
        raise ValueError("Invalid external catalog")
    releases = [ExternalRelease.model_validate(item) for item in value["releases"]]
    if len({release.dataset for release in releases}) != len(releases):
        raise ValueError("Duplicate immutable external dataset names")
    return [release.model_dump(mode="json") for release in sorted(releases, key=lambda item: item.dataset)]


def is_external(root: Path, name: str) -> bool:
    return bool(EXTERNAL_NAME.fullmatch(name)) and any(item["dataset"] == name for item in catalog(root))


def external_empty(root: Path, name: str) -> pd.DataFrame:
    item = next((item for item in catalog(root) if item["dataset"] == name), None)
    if item is None:
        raise ValueError(f"Unknown external dataset: {name}")
    return pd.DataFrame({column: pd.Series(dtype=dtype) for column, dtype in item["columns"].items()})
