"""Compare the two luck checks (D-17): shuffling X versus the bootstrap under the null.

Data: Z causes Y, and X is correlated with Z (r about 0.9). Every analysis adjusts
for Z, so the analyses differ only in other choices (extra controls, extreme
values). In the "no effect" setting X has no effect at all; in the "small effect"
setting X adds 0.15 to Y per unit.

For each setting and each of N_DATASETS data sets, both luck checks are run and we
record whether p < 0.05. A well-calibrated check rejects about 5% of the time when
there is no effect.

    python examples/simulations/luck_check.py            # writes results/luck_check.csv

Takes about ten minutes on a laptop.
"""

from __future__ import annotations

import csv
import time
from pathlib import Path

import numpy as np
import pandas as pd

from multiverse_studio.core import api
from multiverse_studio.core.types import Decision, DecisionKind, Option

N_DATASETS = 200
N_DRAWS = 100
N_ROWS = 200
OUT = Path(__file__).with_name("results") / "luck_check.csv"

DECISIONS = [
    Decision(
        "controls",
        DecisionKind.CONTROLS,
        "Things to keep equal",
        (
            Option("z", "z", {"columns": ["z"]}),
            Option("zw", "z + w", {"columns": ["z", "w"]}),
            Option("zwv", "z + w + v", {"columns": ["z", "w", "v"]}),
        ),
    ),
    Decision(
        "outliers",
        DecisionKind.OUTLIERS,
        "Extreme values",
        (
            Option("keep", "Keep all", {"rule": "none"}),
            Option("sd3", "Drop beyond 3 SD", {"rule": "sd", "k": 3.0, "columns": ["y", "x"]}),
            Option("iqr", "Drop beyond 1.5 IQR", {"rule": "iqr", "k": 1.5, "columns": ["y", "x"]}),
        ),
    ),
]


def make_data(seed: int, effect: float) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    z = rng.normal(size=N_ROWS)
    x = 0.9 * z + 0.45 * rng.normal(size=N_ROWS)
    w, v = rng.normal(size=N_ROWS), rng.normal(size=N_ROWS)
    y = 2.0 * z + effect * x + 0.3 * w + rng.standard_t(5, size=N_ROWS)
    return pd.DataFrame({"y": y, "x": x, "z": z, "w": w, "v": v})


def main() -> None:
    specs = api.build_specs(DECISIONS, seed=0)
    rows = []
    start = time.time()
    for setting, effect in (("no effect", 0.0), ("small effect", 0.15)):
        for i in range(N_DATASETS):
            df = make_data(1000 + i, effect)
            results = api.run_multiverse(df, "y", "x", "linear", DECISIONS, specs)
            row = {"setting": setting, "dataset": i}
            for method in ("shuffle", "null_bootstrap"):
                row[method] = api.permutation_test(
                    df,
                    "y",
                    "x",
                    "linear",
                    DECISIONS,
                    specs,
                    results,
                    n_permutations=N_DRAWS,
                    seed=i,
                    method=method,
                )
            rows.append(row)
        print(f"{setting}: done after {time.time() - start:.0f} s")
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    table = pd.DataFrame(rows)
    summary = table.groupby("setting")[["shuffle", "null_bootstrap"]].agg(
        lambda p: (p < 0.05).mean()
    )
    print("Share of data sets with p < 0.05:")
    print(summary.round(3).to_string())


if __name__ == "__main__":
    main()
