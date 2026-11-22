"""Informational Bailey/Lopez de Prado Deflated Sharpe on daily returns."""

from math import e, isfinite, sqrt
from statistics import NormalDist

import numpy as np
import pandas as pd

from lab.schemas import RunRecord


def deflated_sharpe(daily: pd.Series | None, ledger: list[RunRecord]) -> float | None:
    if daily is None:
        return None
    # The trial count includes research-only trials.
    trials = {row.trial_number for row in ledger}
    n = len(trials)
    t = len(daily)
    if n < 2 or t < 30:
        return None
    # Each trial contributes once, even if a ledger was imported with duplicates.
    sharpes = {row.trial_number: row.metrics.sharpe / sqrt(365) for row in ledger
               if row.zone == "validation" and row.status == "ok" and row.metrics is not None}
    if len(sharpes) < 2:
        return None
    values = daily.to_numpy(dtype=float)
    std = float(values.std(ddof=1))
    if std <= 0 or not isfinite(std):
        return None
    sr = float(values.mean()) / std
    centered = values - values.mean()
    m2 = float(np.mean(centered ** 2))
    skew = float(np.mean(centered ** 3) / m2 ** 1.5)
    kurt = float(np.mean(centered ** 4) / m2 ** 2)
    denominator = 1 - skew * sr + (kurt - 1) / 4 * sr ** 2
    if denominator <= 0 or not isfinite(denominator):
        return None
    # Sample variance across the observed trial Sharpes.
    variance = float(np.var(list(sharpes.values()), ddof=1))
    normal = NormalDist()
    gamma = 0.5772156649
    sr0 = sqrt(variance) * ((1 - gamma) * normal.inv_cdf(1 - 1 / n)
                            + gamma * normal.inv_cdf(1 - 1 / (n * e)))
    return normal.cdf((sr - sr0) * sqrt(t - 1) / sqrt(denominator))
