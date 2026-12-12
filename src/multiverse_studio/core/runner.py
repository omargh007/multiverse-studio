"""Run every universe, with progress reporting and cancellation. Owner: A (Core).

The runner is GUI-agnostic: the GUI runs it in a worker thread and passes a
``progress`` callback that only puts messages on a queue (never touches Tk).
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterator, Sequence
from dataclasses import replace

import pandas as pd

from .models import fit_one
from .types import Decision, ModelFamily, Spec, SpecResult

ProgressFn = Callable[[int, int], None]
"""Called as progress(done, total) after each step."""


class Cancelled(Exception):
    """Raised by long tasks (e.g. the luck check) when the user cancels."""


def iter_multiverse(
    df: pd.DataFrame,
    y: str,
    x: str,
    family: ModelFamily,
    decisions: Sequence[Decision],
    specs: Sequence[Spec],
    *,
    alpha: float = 0.05,
    progress: ProgressFn | None = None,
    cancel: threading.Event | None = None,
) -> Iterator[SpecResult]:
    """Yield results one by one (lets the GUI draw the curve progressively).

    A universe that fits the same analysis as an earlier one (same rows, outcome,
    design and model) is marked with ``repeat_of`` and counted once (D-18).
    Stops early, without error, when ``cancel`` is set.
    """
    total = len(specs)
    first: dict[str, int] = {}
    for i, spec in enumerate(specs, start=1):
        if cancel is not None and cancel.is_set():
            return
        result = fit_one(df, y, x, family, decisions, spec, alpha=alpha)
        if result.analysis_key is not None:
            if result.analysis_key in first:
                result = replace(result, repeat_of=first[result.analysis_key])
            else:
                first[result.analysis_key] = result.spec_id
        if progress is not None:
            progress(i, total)
        yield result


def mark_repeats(results: Sequence[SpecResult]) -> list[SpecResult]:
    """Mark analyses that repeat another one (same ``analysis_key``, D-18).

    For each key the first *fair* analysis is kept (the first one if none is fair);
    every other analysis with that key gets ``repeat_of`` set to the kept one.
    """
    keep: dict[str, int] = {}
    for r in results:
        if r.analysis_key is not None and r.ok:
            current = keep.get(r.analysis_key)
            if current is None or (r.valid and not _valid(results, current)):
                keep[r.analysis_key] = r.spec_id
    out = []
    for r in results:
        kept = keep.get(r.analysis_key) if r.analysis_key is not None else None
        out.append(replace(r, repeat_of=None if kept in (None, r.spec_id) else kept))
    return out


def _valid(results: Sequence[SpecResult], spec_id: int) -> bool:
    return next(r.valid for r in results if r.spec_id == spec_id)


def run_multiverse(
    df: pd.DataFrame,
    y: str,
    x: str,
    family: ModelFamily,
    decisions: Sequence[Decision],
    specs: Sequence[Spec],
    *,
    alpha: float = 0.05,
    progress: ProgressFn | None = None,
    cancel: threading.Event | None = None,
) -> list[SpecResult]:
    """Same arguments as :func:`iter_multiverse`; returns a list."""
    return list(
        iter_multiverse(
            df, y, x, family, decisions, specs, alpha=alpha, progress=progress, cancel=cancel
        )
    )
