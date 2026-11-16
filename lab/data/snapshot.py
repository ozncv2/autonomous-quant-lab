"""A dated, universe-filtered copy of public exchange metadata."""

import json
from pathlib import Path

from lab.config import load_data_config, load_universe
from lab.data.download import Fetch
from lab.paths import paths_for
from lab.store import atomic_write_json
from lab.timeutil import to_iso, utcnow


def snapshot_exchange_info(root: Path, fetch: Fetch) -> Path:
    config = load_data_config(root)
    universe = set(load_universe(root).symbols)
    response = json.loads(fetch(config.rest_url.rstrip("/") + "/fapi/v1/exchangeInfo"))
    now = utcnow()
    path = paths_for(root).data_dir / "meta" / f"exchange_info_{now:%Y-%m-%d}.json"
    atomic_write_json(path, {
        "fetched_at": to_iso(now),
        "symbols": [entry for entry in response["symbols"] if entry["symbol"] in universe],
    })
    return path
