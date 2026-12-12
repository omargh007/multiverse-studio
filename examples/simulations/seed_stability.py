"""How stable is the verdict when only a random sample of the analyses is run?

When a multiverse has more analyses than the limit, the app runs a seeded random
sample. This script takes two simulated data sets (a real effect, and no effect with
a hidden common cause), uses the suggested choices (90 analyses), and repeats the
whole analysis for 20 sampling seeds with a limit of 30 analyses. The data are the
same every time; only the sample of analyses changes. The full 90 analyses are run
once for comparison.

    python examples/simulations/seed_stability.py     # writes results/seed_stability.csv

Takes a few minutes.
"""

from __future__ import annotations

import csv
from pathlib import Path

from multiverse_studio.core import api

SEEDS = range(20)
LIMIT = 30
DRAWS = 200
OUT = Path(__file__).with_name("results") / "seed_stability.csv"


def verdict(df, decisions, specs, seed):
    results = api.run_multiverse(df, "grade", "sleep_hours", "linear", decisions, specs)
    p = api.permutation_test(
        df, "grade", "sleep_hours", "linear", decisions, specs, results,
        n_permutations=DRAWS, seed=seed,
    )  # fmt: skip
    return api.summarize(results, permutation_p=p)


def main() -> None:
    rows = []
    for scenario in ("real_effect", "confounded"):
        df = api.simulate(scenario, n=300, seed=1)
        profile = api.profile_data(df)
        decisions = api.suggest_decisions(profile, "grade", "sleep_hours", df)
        full = verdict(df, decisions, api.build_specs(decisions, seed=0), 0)
        rows.append(_row(scenario, "all 90", full))
        for seed in SEEDS:
            specs = api.build_specs(decisions, max_specs=LIMIT, seed=seed)
            rows.append(_row(scenario, f"seed {seed}", verdict(df, decisions, specs, seed)))
        sample = [r for r in rows if r["scenario"] == scenario and r["run"] != "all 90"]
        labels = [r["label"] for r in sample]
        print(
            scenario,
            "full:", full.label,
            "| sampled:", {k: labels.count(k) for k in sorted(set(labels))},
            "| significant share range:",
            min(r["significant"] for r in sample), "to", max(r["significant"] for r in sample),
        )  # fmt: skip
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _row(scenario, run, v) -> dict:
    return {
        "scenario": scenario,
        "run": run,
        "analyses": v.n_valid,
        "median": round(v.median_estimate, 3),
        "significant": round(v.share_significant, 3),
        "luck_check_p": round(v.permutation_p, 4),
        "label": v.label,
    }


if __name__ == "__main__":
    main()
