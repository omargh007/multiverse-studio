"""Which analyses report the effect in the data's own units.

A "Log scale" choice for the factor or the outcome changes what one unit of the
effect means, so a log-scale estimate and a raw one cannot share one median or
one ranking. Their sign and significance still compare fine (decision D-14).
"""

from __future__ import annotations

from collections.abc import Sequence

from .types import SpecResult

SCALE_DECISIONS = ("transform_x", "transform_y")


def on_original_scale(result: SpecResult) -> bool:
    """True if neither the factor nor the outcome was put on a log scale."""
    return all(result.choices.get(d, "raw") == "raw" for d in SCALE_DECISIONS)


def comparable(results: Sequence[SpecResult]) -> list[SpecResult]:
    """The results whose sizes can be compared: those on the original scale.

    If every result uses a log scale (the "As is" option was unticked), they all
    share that scale and are returned unchanged.
    """
    raw = [r for r in results if on_original_scale(r)]
    return raw or list(results)


def mixes_scales(results: Sequence[SpecResult]) -> bool:
    """True if some results are on the original scale and some on a log scale."""
    flags = {on_original_scale(r) for r in results}
    return len(flags) == 2
