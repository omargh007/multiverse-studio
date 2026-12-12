"""Adapted re-analysis of fertility and religiosity (see README.md).

Run from the repository root (about 20 minutes):  python examples/fertility/case.py

The choices follow Table 1 of Steegen et al. (2016) and were fixed before any model
was run. Each of the 30 runs locks its plan with a SHA-256 fingerprint first.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from multiverse_studio.core import api
from multiverse_studio.core.types import Decision, DecisionKind, GuardrailAnswers, Option, Session
from multiverse_studio.io.export_pdf import export_pdf
from multiverse_studio.io.export_script import export_script
from multiverse_studio.io.loaders import load_table
from multiverse_studio.io.session_store import save_session
from multiverse_studio.plots.spec_curve import spec_curve_figure

# paths are relative to the repository root, so the saved files hold no personal folders
SOURCE = Path("examples/data/fertility.csv")
PREPARED = Path("examples/data/fertility_prepared.csv")
RESULTS = Path("examples/fertility/results")
DRAWS = 500

# Fertility rule -> (cycle days counted as high, cycle days counted as low); others are left out
FERTILITY = {
    "F1": (range(7, 15), range(17, 26)),
    "F2": (range(6, 15), range(17, 28)),
    "F3": (range(9, 18), range(18, 26)),
    "F4": (range(8, 15), [*range(1, 8), *range(15, 29)]),
    "F5": (range(9, 18), [*range(1, 9), *range(18, 29)]),
}
# How the next period is dated -> cycle-length exclusions that are consistent with it
NEXT_PERIOD = {
    "NMO1": ("none", "computed"),  # last period + computed cycle length
    "NMO2": ("none", "reported"),  # last period + reported cycle length
    "NMO3": ("none", "computed", "reported"),  # the woman's own estimate of the date
}
# Relationship rule -> answer options counted as (single, partnered); others are left out
RELATIONSHIP = {
    "R1": ((1, 2), (3, 4)),
    "R2": ((1,), (2, 3, 4)),
    "R3": ((1,), (3, 4)),
}
GROUPS = ("single", "partnered")
ORIGINAL = ("F1", "NMO1")  # the choices of Durante et al., saved in full


def prepare(raw: pd.DataFrame) -> pd.DataFrame:
    """One column per way of coding fertility, relationship status and exclusions."""
    tested, last, before, own = (
        pd.to_datetime(raw[c])
        for c in (
            "DateTesting",
            "StartDateofLastPeriod",
            "StartDateofPeriodBeforeLast",
            "StartDateNext",
        )
    )
    computed = (last - before).dt.days
    reported = raw["ReportedCycleLength"]
    onset = {
        "NMO1": last + pd.to_timedelta(computed, unit="D"),
        "NMO2": last + pd.to_timedelta(reported, unit="D"),
        "NMO3": own,
    }
    table = pd.DataFrame(
        {
            "worker": raw["WorkerID"].astype(int),
            "religiosity": raw[["Rel1", "Rel2", "Rel3"]].mean(axis=1).round(10),
        }
    )
    for nmo, date in onset.items():
        day = 28 - (date - tested).dt.days
        # Steegen et al. kept the original processed cycle day for these two women,
        # whose period dates are missing from the raw file.
        day = day.mask(table.worker == 15, 11).mask(table.worker == 16, 18)
        day = day.clip(lower=1, upper=28)
        for rule, (high, low) in FERTILITY.items():
            words = np.where(day.isin(list(high)), "high", None)
            words = np.where(day.isin(list(low)), "low", words)
            table[f"fertility_{rule}_{nmo}"] = words
    for rule, (single, partnered) in RELATIONSHIP.items():
        words = np.where(raw["Relationship"].isin(single), "single", "left out")
        table[f"status_{rule}"] = np.where(raw["Relationship"].isin(partnered), "partnered", words)
    # inclusive limits and "sure about both dates", as the paper words them
    table["keep_computed_25_35"] = np.where(computed.between(25, 35), "yes", "no")
    table["keep_reported_25_35"] = np.where(reported.between(25, 35), "yes", "no")
    table["keep_certain"] = np.where((raw.Sure1 >= 6) & (raw.Sure2 >= 6), "yes", "no")
    return table


def decisions(rule: str, nmo: str, group: str) -> list[Decision]:
    status = Decision(
        "status",
        DecisionKind.SUBSET,
        "Relationship coding",
        tuple(
            Option(r, f"Rule {r}", {"column": f"status_{r}", "value": group}) for r in RELATIONSHIP
        ),
    )
    cycle_options = {
        "none": Option("none", "Any cycle length", {"column": None}),
        "computed": Option(
            "computed",
            "Computed length 25-35",
            {"column": "keep_computed_25_35", "value": "yes"},
        ),
        "reported": Option(
            "reported",
            "Reported length 25-35",
            {"column": "keep_reported_25_35", "value": "yes"},
        ),
    }
    cycle = Decision(
        "cycle",
        DecisionKind.SUBSET,
        "Cycle length",
        tuple(cycle_options[k] for k in NEXT_PERIOD[nmo]),
    )
    certainty = Decision(
        "certainty",
        DecisionKind.SUBSET,
        "Sure of the dates",
        (
            Option("all", "Everyone", {"column": None}),
            Option("sure", "Sure of both dates", {"column": "keep_certain", "value": "yes"}),
        ),
    )
    column = f"fertility_{rule}_{nmo}"
    return [status, cycle, certainty, api.level_decision("x", column, "high", "low")]


def interaction_decisions(rule: str, nmo: str) -> list[Decision]:
    """The original test (D-20): does the effect of fertility differ between partnered and
    single women? The relationship coding becomes the moderator; nobody is subset."""
    moderator = Decision(
        "moderator",
        DecisionKind.INTERACTION,
        "relationship status (partnered rather than single)",
        tuple(
            Option(
                r,
                f"Rule {r}",
                {"column": f"status_{r}", "value": "partnered", "other": "single"},
            )
            for r in RELATIONSHIP
        ),
    )
    return [*decisions(rule, nmo, "single")[1:], moderator]


def fairness_answers(plan: list[Decision]) -> dict[str, GuardrailAnswers]:
    """(happens before fertility, caused by fertility, caused by religiosity,
    affects religiosity)."""
    out = {}
    for variable in api.variables_to_assess(plan):
        if variable.startswith("status_"):
            # religiosity may well influence whether someone is in a relationship
            out[variable] = GuardrailAnswers(True, False, None)
        else:
            # cycle length and sureness about dates are not caused by either,
            # and do not change how religious someone is
            out[variable] = GuardrailAnswers(True, False, False, False)
    return out


def plan(rule: str, nmo: str, group: str, table: pd.DataFrame) -> Session:
    chosen = decisions(rule, nmo, group)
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


def run(session: Session, table: pd.DataFrame) -> None:
    session.specs = api.build_specs(
        session.decisions, max_specs=session.max_specs, seed=session.seed
    )
    results = api.run_multiverse(
        table, session.y, session.x, "linear", session.decisions, session.specs
    )
    session.results = api.mark_validity(results, session.decisions, session.assessments)
    p = api.permutation_test(
        table,
        session.y,
        session.x,
        "linear",
        session.decisions,
        session.specs,
        session.results,
        n_permutations=session.n_permutations,
        alpha=session.alpha,
        seed=session.seed,
    )
    session.verdict = api.summarize(session.results, alpha=session.alpha, permutation_p=p)


def _overview(group: str, results: list) -> None:
    """All of one group's analyses on one curve."""
    shown = [
        Decision(
            "fertility",
            DecisionKind.TRANSFORM,
            "Fertility rule",
            tuple(Option(r, r) for r in FERTILITY),
        ),
        Decision(
            "next_period",
            DecisionKind.TRANSFORM,
            "Next period dated by",
            (
                Option("NMO1", "computed length"),
                Option("NMO2", "reported length"),
                Option("NMO3", "own estimate"),
            ),
        ),
        *decisions("F1", "NMO3", group)[:3],
    ]
    figure = spec_curve_figure(
        results, shown, y_label="High minus low fertility", figsize=(11, 7.5)
    )
    figure.savefig(RESULTS / f"{group}_curve.png", dpi=150)


def _parts(every: pd.DataFrame):
    """Each group with every analysis, then with each distinct analysis counted once."""
    for group in GROUPS:
        part = every[every.group == group]
        yield f"{group}, all", part
        yield f"{group}, counted once", part[~part.repeat]


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit("Run this from the repository root.")
    prepare(pd.read_csv(SOURCE)).to_csv(PREPARED, index=False, lineterminator="\n")
    table = load_table(PREPARED)
    RESULTS.mkdir(parents=True, exist_ok=True)

    analyses, runs = [], []
    for group in GROUPS:
        combined = []
        for rule in FERTILITY:
            for nmo in NEXT_PERIOD:
                session = plan(rule, nmo, group, table)
                session.blind = api.lock_plan(session)  # before any result exists
                run(session, table)
                v = session.verdict
                runs.append(
                    {
                        "group": group,
                        "fertility": rule,
                        "next_period": nmo,
                        "analyses": v.n_valid,
                        "repeats": v.n_repeats,
                        "median_effect": round(v.median_estimate, 6),
                        "significant": round(v.share_significant * v.n_valid),
                        "luck_check_p": round(v.permutation_p, 6),
                        "label": v.label,
                        "plan_sha256": session.blind.sha256,
                    }
                )
                for r in session.results:
                    analyses.append(
                        {
                            "group": group,
                            "fertility": rule,
                            "next_period": nmo,
                            "relationship": r.choices["status"],
                            "cycle_length": r.choices["cycle"],
                            "certainty": r.choices["certainty"],
                            "estimate": r.estimate,
                            "std_error": r.std_error,
                            "p_value": r.p_value,
                            "rows": r.n_obs,
                            "repeat": r.repeat_of is not None,
                        }
                    )
                    choices = r.choices | {"fertility": rule, "next_period": nmo}
                    combined.append(replace(r, spec_id=len(combined), choices=choices))
                if (rule, nmo) == ORIGINAL:
                    stem = RESULTS / f"original_choices_{group}"
                    save_session(session, stem)
                    export_pdf(session, stem.with_suffix(".pdf"))
                    export_script(session, stem.with_suffix(".py"))
                print(group, rule, nmo, v.label, f"{v.median_estimate:+.3f}", flush=True)
        _overview(group, combined)

    for name, rows in (("all_analyses", analyses), ("runs", runs)):
        pd.DataFrame(rows).to_csv(RESULTS / f"{name}.csv", index=False, lineterminator="\n")
    every = pd.DataFrame(analyses)
    lines = [
        "# Fertility results",
        "",
        "Written by `case.py`. The effect is religiosity (1 to 9) at high minus low fertility.",
        "",
        "| Group | Analyses | Median effect | Positive | Negative | Significant positive | "
        "Significant negative | Runs labelled consistent / mixed / fragile "
        "(the app counts each analysis once) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for group, part in _parts(every):
        sig = part.p_value < 0.05
        labels = [r["label"] for r in runs if r["group"] == group.split(",")[0]]
        counts = "/".join(str(labels.count(k)) for k in ("consistent", "mixed", "fragile"))
        lines.append(
            f"| {group} | {len(part)} | {part.estimate.median():+.3f} | "
            f"{(part.estimate > 0).sum()} | {(part.estimate < 0).sum()} | "
            f"{(sig & (part.estimate > 0)).sum()} | {(sig & (part.estimate < 0)).sum()} | "
            f"{counts.replace('/', ' / ') if 'once' in group else '-'} |"
        )
    text = "\n".join([*lines, ""])
    (RESULTS / "summary.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
