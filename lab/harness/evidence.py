"""Evaluate economic exposure and blockwise net-return uncertainty."""

from math import comb

import numpy as np
import pandas as pd

from lab.harness.simulate import SimResult
from lab.schemas import EvidenceProtocol, SampleEvidence


DAY_MS = 86_400_000


def measure_sample(
    sim: SimResult, daily: pd.Series, bounds: tuple[int, int], protocol: EvidenceProtocol, trials: int,
) -> SampleEvidence:
    start, _ = bounds
    block_ms = protocol.block_days * DAY_MS
    complete = len(daily) // protocol.block_days
    if not complete:
        return SampleEvidence(observations=0, active_blocks=0, positive_blocks=0, selection_trials=trials)
    indices = sim.index.to_numpy()
    x = np.sign(sim.X.to_numpy())
    active = (x != 0).any(axis=1)
    if protocol.observation == "episode":
        observed = active & ~np.r_[False, active[:-1]]
    elif protocol.observation == "entry_block":
        previous = np.vstack((np.zeros_like(x[:1]), x[:-1]))
        observed = ((x != 0) & (x != previous)).any(axis=1)
    else:
        observed = active
    blocks = (indices - start) // block_ms
    inside = (blocks >= 0) & (blocks < complete)
    observations = len(np.unique(blocks[inside & observed]))

    # Nonoverlapping UTC blocks preserve time dependence inside each block.
    # Use the portfolio return, so replicating a symbol does not replicate evidence.
    returns = daily.to_numpy()[:complete * protocol.block_days].reshape(complete, protocol.block_days)
    net = np.prod(1 + returns, axis=1) - 1
    # Roundoff in portfolio sums should not turn a flat block into a win or a loss.
    nonzero = net[np.abs(net) > 1e-12]
    n = len(nonzero)
    positive = int(np.count_nonzero(nonzero > 0))
    p_value = sum(comb(n, k) for k in range(positive, n + 1)) / (2 ** n) if n else None
    return SampleEvidence(observations=observations, active_blocks=n, positive_blocks=positive,
                          p_value=p_value, selection_trials=trials)
