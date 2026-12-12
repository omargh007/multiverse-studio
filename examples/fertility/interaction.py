"""The original fertility question, as an interaction (D-20).

Run from the repository root after case.py (a few minutes):
    python examples/fertility/interaction.py

Durante et al. (2013) and Steegen et al. (2016) tested whether the effect of fertility
on religiosity differs between partnered and single women. Each of the 15 runs (five
fertility rules, three ways of dating the next period) varies the relationship coding,
the cycle-length filter and the certainty filter: 210 analyses in all, as in Steegen
et al. Each run locks its plan with a SHA-256 fingerprint first.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case import (  # noqa: E402
    DRAWS,
    FERTILITY,
    NEXT_PERIOD,
    ORIGINAL,
    PREPARED,
    RESULTS,
    fairness_answers,
    interaction_decisions,
    run,
)

from multiverse_studio.core import api  # noqa: E402
from multiverse_studio.core.types import Session  # noqa: E402
from multiverse_studio.io.export_pdf import export_pdf  # noqa: E402
from multiverse_studio.io.export_script import export_script  # noqa: E402
from multiverse_studio.io.loaders import load_table  # noqa: E402
from multiverse_studio.io.session_store import save_session  # noqa: E402


def plan(rule: str, nmo: str, table: pd.DataFrame) -> Session:
    chosen = interaction_decisions(rule, nmo)
    guardrails = fairness_answers(chosen)
    return Session(
        data_path=PREPARED.as_posix(),
        profile=api.profile_data(table),
        y="religiosity",
        x=f"fertility_{rule}_{nmo}",
        family="linear",
        decisions=chosen,
        guardrails=guardrails,
        assessments=api.assess_controls(guardrails),
        n_permutations=DRAWS,
    )


def main() -> None:
    if not PREPARED.exists():
        raise SystemExit("Run case.py first, from the repository root.")
    table = load_table(PREPARED)
    analyses, runs = [], []
    for rule in FERTILITY:
        for nmo in NEXT_PERIOD:
            session = plan(rule, nmo, table)
            session.blind = api.lock_plan(session)  # before any result exists
            run(session, table)
            v = session.verdict
            runs.append(
                {
                    "fertility": rule,
                    "next_period": nmo,
                    "analyses": v.n_valid,
                    "repeats": v.n_repeats,
                    "median_interaction": round(v.median_estimate, 6),
                    "significant": round(v.share_significant * v.n_valid),
                    "luck_check_p": round(v.permutation_p, 6),
                    "label": v.label,
                    "plan_sha256": session.blind.sha256,
                }
            )
            for r in session.results:
                analyses.append(
                    {
                        "fertility": rule,
                        "next_period": nmo,
                        "relationship": r.choices["moderator"],
                        "cycle_length": r.choices["cycle"],
                        "certainty": r.choices["certainty"],
                        "estimate": r.estimate,
                        "std_error": r.std_error,
                        "p_value": r.p_value,
                        "rows": r.n_obs,
                    }
                )
            if (rule, nmo) == ORIGINAL:
                stem = RESULTS / "original_choices_interaction"
                save_session(session, stem)
                export_pdf(session, stem.with_suffix(".pdf"))
                export_script(session, stem.with_suffix(".py"))
            print(rule, nmo, v.label, f"{v.median_estimate:+.3f}", flush=True)

    every = pd.DataFrame(analyses)
    every.to_csv(RESULTS / "interaction_analyses.csv", index=False, lineterminator="\n")
    runs = pd.DataFrame(runs)
    runs.to_csv(RESULTS / "interaction_runs.csv", index=False, lineterminator="\n")
    labels = runs.label.value_counts()
    sig = every.p_value < 0.05
    text = "\n".join(
        [
            "# Fertility results: the interaction",
            "",
            "Written by `interaction.py`. The estimate is how much higher the effect of high "
            "against low fertility on religiosity (1 to 9) is for partnered than for single women.",
            "",
            "| Analyses | Median | Positive | Significant positive | Significant negative | "
            "Runs labelled consistent / mixed / fragile |",
            "|---|---|---|---|---|---|",
            f"| {len(every)} | {every.estimate.median():+.3f} | {(every.estimate > 0).sum()} | "
            f"{(sig & (every.estimate > 0)).sum()} | {(sig & (every.estimate < 0)).sum()} | "
            + " / ".join(str(labels.get(k, 0)) for k in ("consistent", "mixed", "fragile"))
            + " |",
            "",
        ]
    )
    (RESULTS / "interaction_summary.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
