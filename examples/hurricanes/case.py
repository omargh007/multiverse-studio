"""Adapted re-analysis of "female hurricanes are deadlier" (see README.md).

Run from the repository root:  python examples/hurricanes/case.py

Every choice below was fixed from the published decision lists before any model was
run. The plan is locked with a SHA-256 fingerprint before the results are computed.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from multiverse_studio.core import api
from multiverse_studio.core.types import Decision, DecisionKind, GuardrailAnswers, Option, Session
from multiverse_studio.io.export_json import export_json
from multiverse_studio.io.export_pdf import export_pdf
from multiverse_studio.io.export_script import export_script
from multiverse_studio.io.loaders import load_table
from multiverse_studio.io.session_store import save_session
from multiverse_studio.plots.spec_curve import spec_curve_figure

# paths are relative to the repository root, so the saved files hold no personal folders
SOURCE = Path("examples/data/hurricanes.csv")
PREPARED = Path("examples/data/hurricanes_prepared.csv")
RESULTS = Path("examples/hurricanes/results")

DEADLIEST = (1, 2)  # drop this many of the storms with the most deaths
COSTLIEST = (1, 2, 3)  # drop this many of the storms with the most damage
DRAWS = 500
RUNS = {
    # file name: (the factor, the model)
    # the first two are the main analyses, on log(deaths + 1); the rest are the same
    # choices with the death count itself, to see what the choice of count model does
    "rating": ("femininity", "linear"),  # coders' rating, 1 (very masculine) to 11 (very feminine)
    "female_or_male": ("female_name", "linear"),
    "rating_negbin": ("femininity", "negbin"),  # the model of the original study
    "female_or_male_negbin": ("female_name", "negbin"),
    "rating_poisson": ("femininity", "poisson"),
    "female_or_male_poisson": ("female_name", "poisson"),
}
OUTCOME = {"linear": "log_deaths", "negbin": "deaths", "poisson": "deaths"}
EFFECT_WORDS = {
    "linear": "log(deaths + 1)",
    "negbin": "log(expected deaths)",
    "poisson": "log(expected deaths)",
}


def prepare(raw: pd.DataFrame) -> pd.DataFrame:
    """The analysis table: logs, plain names and one yes/no column per exclusion rule."""
    table = pd.DataFrame(
        {
            "name": raw["Name"],
            "year": raw["Year"],
            "femininity": raw["MasFem"],
            "female_name": np.where(raw["Gender_MF"] == 1, "female", "male"),
            "deaths": raw["alldeaths"],
            "log_deaths": np.log(raw["alldeaths"] + 1).round(10),
            "damage": raw["NDAM"],
            "log_damage": np.log(raw["NDAM"]).round(10),
            "pressure": raw["Minpressure_Updated_2014"],
            "wind": raw["HighestWindSpeed"],
        }
    )
    for column, counts, word in (
        ("alldeaths", DEADLIEST, "deadliest"),
        ("NDAM", COSTLIEST, "costliest"),
    ):
        rank = raw[column].rank(ascending=False, method="first")
        for k in counts:
            table[f"without_{k}_{word}"] = np.where(rank > k, "yes", "no")
    return table


def _exclusions(decision_id: str, label: str, word: str, counts: tuple[int, ...]) -> Decision:
    options = [Option("all", "Keep every storm", {"column": None})]
    options += [
        Option(
            f"drop{k}",
            f"Without the {k} {word}",
            {"column": f"without_{k}_{word}", "value": "yes"},
        )
        for k in counts
    ]
    return Decision(decision_id, DecisionKind.SUBSET, label, tuple(options))


def decisions(x: str) -> list[Decision]:
    kept_equal = tuple(
        Option(f"{damage}+{strength}", f"{damage} + {strength}", {"columns": [damage, strength]})
        for damage in ("damage", "log_damage")
        for strength in ("pressure", "wind")
    )
    out = [
        _exclusions("deaths", "Deadliest storms", "deadliest", DEADLIEST),
        _exclusions("cost", "Costliest storms", "costliest", COSTLIEST),
        Decision("controls", DecisionKind.CONTROLS, "Storm strength kept equal", kept_equal),
    ]
    if x == "female_name":
        out.append(api.level_decision("x", x, "female", "male"))
    return out


def fairness_answers() -> dict[str, GuardrailAnswers]:
    """(happens before the name, caused by the name, caused by deaths)."""
    # Names are assigned before a storm forms, so nothing here comes before them.
    unaffected = GuardrailAnswers(False, False, False)
    answers = {v: unaffected for v in ("damage", "log_damage", "pressure", "wind")}
    answers |= {f"without_{k}_costliest": unaffected for k in COSTLIEST}
    # Which storms are "deadliest" is decided by the outcome itself.
    answers |= {f"without_{k}_deadliest": GuardrailAnswers(False, False, True) for k in DEADLIEST}
    return answers


def plan(x: str, table: pd.DataFrame, family: str = "linear") -> Session:
    guardrails = fairness_answers()
    return Session(
        data_path=PREPARED.as_posix(),
        profile=api.profile_data(table),
        y=OUTCOME[family],
        x=x,
        family=family,
        decisions=decisions(x),
        guardrails=guardrails,
        assessments=api.assess_controls(guardrails),
        n_permutations=DRAWS,
    )


def run(session: Session, table: pd.DataFrame):
    """Fit every analysis. Returns the verdict over all of them, as the papers count."""
    session.specs = api.build_specs(
        session.decisions, max_specs=session.max_specs, seed=session.seed
    )
    results = api.run_multiverse(
        table, session.y, session.x, session.family, session.decisions, session.specs
    )
    session.results = api.mark_validity(results, session.decisions, session.assessments)
    verdicts = []
    for counted in (session.results, [replace(r, valid=True) for r in session.results]):
        p = api.permutation_test(
            table,
            session.y,
            session.x,
            session.family,
            session.decisions,
            session.specs,
            counted,
            n_permutations=session.n_permutations,
            alpha=session.alpha,
            seed=session.seed,
        )
        verdicts.append(api.summarize(counted, alpha=session.alpha, permutation_p=p))
    session.verdict, everything = verdicts
    return everything


def _row(name: str, scope: str, v) -> str:
    return (
        f"| {name} | {scope} | {v.n_valid} | {v.median_estimate:+.3f} | "
        f"{round(v.share_same_sign * v.n_valid)} | {round(v.share_significant * v.n_valid)} | "
        f"{v.permutation_p:.3f} | {v.label} |"
    )


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit("Run this from the repository root.")
    table = prepare(pd.read_csv(SOURCE))
    table.to_csv(PREPARED, index=False, lineterminator="\n")
    table = load_table(PREPARED)
    RESULTS.mkdir(parents=True, exist_ok=True)

    lines = [
        "# Hurricane results",
        "",
        "Written by `case.py`. The effect is the change in log(deaths + 1) (linear) or in the "
        "log of the expected number of deaths (negative binomial, Poisson) for one more point "
        "of femininity (rating), or for a female compared with a male name.",
        "",
        "| Factor | Analyses counted | Number | Median effect | Same sign | Significant | "
        "Luck check p | Label |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, (x, family) in RUNS.items():
        session = plan(x, table, family)
        session.blind = api.lock_plan(session)  # before any result exists
        everything = run(session, table)
        lines.append(_row(name, "fair only", session.verdict))
        lines.append(_row(name, "all, as in the papers", everything))
        save_session(session, RESULTS / f"{name}.msession")
        export_json(session, RESULTS / f"{name}.json")
        export_pdf(session, RESULTS / f"{name}.pdf")
        export_script(session, RESULTS / f"{name}.py")
        figure = spec_curve_figure(
            session.results, session.decisions, y_label=f"Effect on {EFFECT_WORDS[family]}"
        )
        figure.savefig(RESULTS / f"{name}_curve.png", dpi=150)
        lines.append(f"<!-- {name} plan sha256 {session.blind.sha256} -->")
    # keep the table rows together: move the fingerprints to the end
    marks = [x for x in lines if x.startswith("<!--")]
    text = "\n".join([x for x in lines if x not in marks] + ["", *marks, ""])
    (RESULTS / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
