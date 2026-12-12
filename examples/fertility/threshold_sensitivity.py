"""How much does the 90% same-direction cut-off decide the fertility labels?

Re-labels the 30 fertility runs (results/runs.csv) with other cut-offs. The label rule
(docs/decisions.md, D-2) is: fragile when the luck check gives p >= 0.05; otherwise
consistent when at least the cut-off share of analyses point the way of the median,
and mixed when fewer do. Nothing is fitted again: the shares come from
results/all_analyses.csv (each distinct analysis once) and the p-values from runs.csv.

Run from the repository root:  python examples/fertility/threshold_sensitivity.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd

RESULTS = "examples/fertility/results"
CUTOFFS = (0.80, 0.90, 0.95)
KEYS = ["group", "fertility", "next_period"]


def same_direction_share(estimates: pd.Series) -> float:
    direction = 1.0 if float(np.median(estimates)) >= 0 else -1.0
    return float(np.mean(np.sign(estimates) == direction))


def label(p: float, share: float, cutoff: float) -> str:
    if p >= 0.05:
        return "fragile"
    return "consistent" if share >= cutoff else "mixed"


def main() -> None:
    runs = pd.read_csv(f"{RESULTS}/runs.csv")
    every = pd.read_csv(f"{RESULTS}/all_analyses.csv")
    every = every[~every["repeat"]]
    shares = every.groupby(KEYS)["estimate"].apply(same_direction_share).rename("share")
    runs = runs.merge(shares.reset_index(), on=KEYS)
    rows = []
    for cutoff in CUTOFFS:
        runs[f"label_{int(cutoff * 100)}"] = [
            label(p, s, cutoff) for p, s in zip(runs.luck_check_p, runs.share, strict=True)
        ]
    for group, part in runs.groupby("group"):
        for cutoff in CUTOFFS:
            counts = part[f"label_{int(cutoff * 100)}"].value_counts()
            rows.append(
                {
                    "group": group,
                    "cutoff": cutoff,
                    "consistent": int(counts.get("consistent", 0)),
                    "mixed": int(counts.get("mixed", 0)),
                    "fragile": int(counts.get("fragile", 0)),
                }
            )
    table = pd.DataFrame(rows)
    table.to_csv(f"{RESULTS}/threshold_sensitivity.csv", index=False)
    print(table.to_string(index=False))
    n_changed = int((runs.label_80 != runs.label_95).sum())
    print(
        f"\nRuns whose label differs between the 80% and 95% cut-offs: {n_changed} of {len(runs)}"
    )


if __name__ == "__main__":
    main()
