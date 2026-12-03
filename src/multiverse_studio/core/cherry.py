"""Cherry-pick check: where does a reported result sit in the multiverse?

Owner: A (Core).  [NOVEL FEATURE]
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .scale import comparable, mixes_scales
from .types import CherryPickResult, SpecResult


def against(results: Sequence[SpecResult], reported_estimate: float) -> tuple[int, int]:
    """(valid universes with the opposite sign to the reported effect, valid universes)."""
    est = [r.estimate for r in results if r.ok and r.valid]
    return sum(e * reported_estimate < 0 for e in est), len(est)


def cherry_pick_check(
    results: Sequence[SpecResult], reported_estimate: float, tail: float = 0.05
) -> CherryPickResult:
    """Percentile of ``reported_estimate`` among valid universes.

    ``share_weaker`` counts universes with a smaller effect in the reported
    direction (for a negative reported effect, "smaller" means closer to zero
    or positive). ``flagged`` is True when most valid universes point the other
    way (D-10), or when share_weaker >= 1 - tail, i.e. the reported result is
    in the most favourable 5% of valid analyses.
    """
    # a reported effect is compared with analyses in the same units (D-14)
    valid = [r for r in results if r.ok and r.valid]
    est = np.array([r.estimate for r in comparable(valid)], dtype=float)
    if est.size == 0:
        raise ValueError("There are no valid analyses to compare the reported result with.")
    rep = float(reported_estimate)
    percentile = float(np.mean(est <= rep) * 100)
    share_weaker = float(np.mean(est < rep)) if rep >= 0 else float(np.mean(est > rep))
    flagged = share_weaker >= 1 - tail
    n = est.size
    which = "fair analyses on the original scale" if mixes_scales(valid) else "fair analyses"
    text = (
        f"{share_weaker:.0%} of the {n} {which} give a weaker effect than the reported {rep:+.3g}."
    )
    if share_weaker == 1.0:
        text = f"The reported {rep:+.3g} is stronger than all {n} {which}."
    if flagged:
        text += " It is one of the most favourable possible results and may be cherry-picked."
    else:
        text += " It is within the range that reasonable analyses produce."

    # signs compare across scales, so the direction check uses every fair analysis
    opposite, n_all = against(results, rep)
    if 2 * opposite > n_all:
        # "stronger" or "weaker" means nothing when most analyses disagree on the direction
        same = sum(r.estimate * rep > 0 for r in valid)
        text = (
            f"None of the {n_all} fair analyses points the same way as the reported {rep:+.3g}."
            if same == 0
            else f"Only {same} of the {n_all} fair analyses point the same way as the reported "
            f"{rep:+.3g}."
        )
        text += (
            f" {opposite} find the opposite direction. Check the sign of the number you typed; "
            "if it is right, it may be cherry-picked."
        )
        flagged = True
    return CherryPickResult(
        reported_estimate=rep,
        percentile=percentile,
        share_weaker=share_weaker,
        flagged=flagged,
        explanation=text,
    )
