"""Funding contrarian: decide at this close, execute at the next open."""

import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = ["funding"]
SYMBOLS = None


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    threshold = params["threshold"]
    weight = params["leverage_per_symbol"]
    rate = ctx.funding_rate
    return ((rate < -threshold).astype(float) - (rate > threshold).astype(float)) * weight
