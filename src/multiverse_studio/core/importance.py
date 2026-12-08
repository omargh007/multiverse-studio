"""Which decision moves the result most? Owner: A (Core).

Method: for each decision, the share of variance in the estimates explained by
that decision alone (eta-squared from grouping estimates by the decision's
option). Simple, transparent and standard in the multiverse literature
(cf. Boba's sensitivity view). Not claimed as novel.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .types import Decision, SpecResult


def decision_importance(
    results: Sequence[SpecResult], decisions: Sequence[Decision]
) -> dict[str, float]:
    """Return {decision_id: eta_squared in [0, 1]}, sorted from most to least important.

    Uses valid, fitted universes. Decisions with a single option score 0.
    """
    usable = [r for r in results if r.ok and r.valid]
    if not usable:
        return {d.id: 0.0 for d in decisions}
    est = np.array([r.estimate for r in usable], dtype=float)
    grand = est.mean()
    ss_total = float(np.sum((est - grand) ** 2))
    scores: dict[str, float] = {}
    for d in decisions:
        if ss_total == 0:
            scores[d.id] = 0.0
            continue
        groups: dict[str, list[float]] = {}
        for r, e in zip(usable, est, strict=True):
            groups.setdefault(r.choices.get(d.id, ""), []).append(e)
        ss_between = sum(len(v) * (np.mean(v) - grand) ** 2 for v in groups.values())
        scores[d.id] = float(min(max(ss_between / ss_total, 0.0), 1.0))
    return dict(sorted(scores.items(), key=lambda kv: kv[1], reverse=True))


def option_effects(
    results: Sequence[SpecResult], decisions: Sequence[Decision], alpha: float = 0.05
) -> list[dict]:
    """What each option of each choice does to the effect (explainability).

    For every decision with two or more options, and every option, over the valid,
    fitted analyses that used it: how many there are, the typical (median) effect and
    how many are significant in the overall direction. Medians follow decision D-14:
    within a group, only analyses on the original scale are used when scales mix.
    Each decision also gets one plain sentence saying what changing it does.

    Returns ``[{"id", "label", "sentence", "options": [{"label", "n", "median",
    "significant", "flips"}]}]`` in the order of ``decisions``.
    """
    from .scale import comparable

    usable = [r for r in results if r.ok and r.valid]
    if not usable:
        return []
    overall = float(np.median([r.estimate for r in comparable(usable)]))
    direction = 1.0 if overall >= 0 else -1.0
    out = []
    for d in decisions:
        if len(d.options) < 2:
            continue
        rows = []
        for o in d.options:
            group = [r for r in usable if r.choices.get(d.id) == o.id]
            if not group:
                continue
            sizes = [r.estimate for r in comparable(group)]
            median = float(np.median(sizes))
            sig = sum(1 for r in group if r.p_value < alpha and np.sign(r.estimate) == direction)
            rows.append(
                {
                    "label": o.label,
                    "n": len(group),
                    "median": median,
                    "significant": sig,
                    "flips": bool(np.sign(median) == -direction and median != 0),
                }
            )
        if len(rows) < 2:
            continue
        out.append(
            {"id": d.id, "label": d.label, "sentence": _sentence(d.label, rows), "options": rows}
        )
    return out


def _sentence(label: str, rows: list[dict]) -> str:
    """One plain sentence about what changing this choice does."""

    def share(r: dict) -> float:
        """Fraction of this option's analyses that are significant."""
        return r["significant"] / r["n"]

    biggest = max(abs(r["median"]) for r in rows)
    first = rows[0]
    # near zero and not significant: the effect is gone, whatever its sign
    gone = [
        r for r in rows if abs(r["median"]) < 0.2 * biggest and share(r) < 0.5 and r is not first
    ]
    if gone:
        r = gone[0]
        return (
            f'With "{r["label"]}" the effect almost disappears ({r["median"]:+.3g}, against '
            f'{first["median"]:+.3g} with "{first["label"]}").'
        )
    flips = [r for r in rows if r["flips"]]
    if flips:
        names = ", ".join(f'"{r["label"]}"' for r in flips)
        return f"With {names} the typical effect points the other way."
    weakest = min(rows, key=share)
    strongest = max(rows, key=lambda r: abs(r["median"]))
    smallest = min(rows, key=lambda r: abs(r["median"]))
    if share(weakest) < 0.5 <= max(share(r) for r in rows):
        return (
            f'With "{weakest["label"]}" most analyses are no longer significant '
            f"({weakest['significant']} of {weakest['n']})."
        )
    if abs(strongest["median"]) > 1.5 * abs(smallest["median"]):
        return (
            "The effect keeps its direction, but its size depends on this choice: "
            f'{strongest["median"]:+.3g} with "{strongest["label"]}", '
            f'{smallest["median"]:+.3g} with "{smallest["label"]}".'
        )
    return "Every option gives a similar effect."
