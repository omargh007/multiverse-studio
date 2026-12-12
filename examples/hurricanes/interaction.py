"""Jung et al.'s claim, as an interaction (D-20).

Run from the repository root after case.py (a few minutes):
    python examples/hurricanes/interaction.py

Jung et al. (2014) reported that feminine names were deadlier for storms with more
damage. Each run adds "does the effect depend on damage?" to the plan of case.py, with
damage in dollars (as in the original) or its logarithm, so the estimate is how much the
effect of a name grows with damage. The two measures are separate runs because their
estimates are in different units. Each run locks its plan with a SHA-256 fingerprint first.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case import PREPARED, RESULTS, plan, run  # noqa: E402

from multiverse_studio.core import api  # noqa: E402
from multiverse_studio.io.export_pdf import export_pdf  # noqa: E402
from multiverse_studio.io.export_script import export_script  # noqa: E402
from multiverse_studio.io.loaders import load_table  # noqa: E402
from multiverse_studio.io.session_store import save_session  # noqa: E402

RUNS = {
    # file name: (the factor, the model, the damage measure)
    f"{name}_by_{damage}{suffix}": (x, family, damage)
    for damage in ("damage", "log_damage")
    for suffix, family in (("", "linear"), ("_negbin", "negbin"))  # negbin: the original model
    for name, x in (("rating", "femininity"), ("female_or_male", "female_name"))
}


def _row(name: str, scope: str, v) -> str:
    # significant figures: an effect per million dollars of damage is tiny
    return (
        f"| {name} | {scope} | {v.n_valid} | {v.median_estimate:+.3g} | "
        f"{round(v.share_same_sign * v.n_valid)} | {round(v.share_significant * v.n_valid)} | "
        f"{v.permutation_p:.3f} | {v.label} |"
    )


def main() -> None:
    if not PREPARED.exists():
        raise SystemExit("Run case.py first, from the repository root.")
    table = load_table(PREPARED)
    lines = [
        "# Hurricane results: does the effect grow with damage?",
        "",
        "Written by `interaction.py`. The estimate is how much the effect of a name on "
        "log(deaths + 1) (linear) or on the log of the expected deaths (negative binomial) "
        "grows with damage, per million dollars (`by_damage`) or per unit of log(damage) "
        "(`by_log_damage`).",
        "",
        "| Factor | Analyses counted | Number | Median | Same sign | Significant | "
        "Luck check p | Label |",
        "|---|---|---|---|---|---|---|---|",
    ]
    analyses = []
    for name, (x, family, damage) in RUNS.items():
        session = plan(x, table, family)
        session.decisions = [*session.decisions, api.moderator_decision(damage)]
        session.blind = api.lock_plan(session)  # before any result exists
        everything = run(session, table)
        lines.append(_row(name, "fair only", session.verdict))
        lines.append(_row(name, "all, as in the papers", everything))
        lines.append(f"<!-- {name} plan sha256 {session.blind.sha256} -->")
        analyses += [
            {
                "run": name,
                **r.choices,
                "estimate": r.estimate,
                "p_value": r.p_value,
                "fair": r.valid,
                "repeat": r.repeat_of is not None,
            }
            for r in session.results
        ]
        if name == "rating_by_damage_negbin":
            save_session(session, RESULTS / f"{name}.msession")
            export_pdf(session, RESULTS / f"{name}.pdf")
            export_script(session, RESULTS / f"{name}.py")
        print(name, session.verdict.label, flush=True)
    every = pd.DataFrame(analyses)
    every.to_csv(RESULTS / "interaction_analyses.csv", index=False, lineterminator="\n")
    marks = [x for x in lines if x.startswith("<!--")]
    text = "\n".join([x for x in lines if x not in marks] + ["", *marks, ""])
    (RESULTS / "interaction_summary.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
