"""Make the paper's figures and its simulation table from the repository.

Run from the repository root (about ten minutes):  python paper/make_figures.py
"""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

from multiverse_studio.core import api
from multiverse_studio.core.types import GuardrailAnswers
from multiverse_studio.io.session_store import load_session
from multiverse_studio.plots.palette import palette
from multiverse_studio.plots.spec_curve import spec_curve_figure

OUT = Path("paper/figures")
SEEDS = range(1, 201)
ROWS = 300
SCENARIOS = {
    "real_effect": "Real effect",
    "no_effect": "No effect",
    "confounded": "Hidden common cause",
    "mediated": "Mediator trap",
    "collider": "Collider trap",
}
SCREENSHOT = "docs/screenshots/paper-results.png"


def answers(variable: str, scenario: str) -> GuardrailAnswers:
    """The true answers, read from core/simulate.py:
    (before X, caused by X, caused by Y, affects Y)."""
    if variable == "tiredness":
        if scenario == "mediated":
            return GuardrailAnswers(False, True, False, True)
        return GuardrailAnswers(False, False, False, False)
    if variable == "scholarship":
        return GuardrailAnswers(False, True, True, False)
    # study time and a job affect the grade in every scenario; the year does not
    return GuardrailAnswers(True, False, False, variable != "year")


def one_run(scenario: str, seed: int) -> list[dict]:
    data = api.simulate(scenario, n=ROWS, seed=seed)
    profile = api.profile_data(data)
    decisions = api.suggest_decisions(profile, "grade", "sleep_hours", data)
    specs = api.build_specs(decisions, max_specs=1000, seed=seed)
    results = api.run_multiverse(data, "grade", "sleep_hours", "linear", decisions, specs)
    given = {v: answers(v, scenario) for v in api.variables_to_assess(decisions)}
    marked = api.mark_validity(results, decisions, api.assess_controls(given))
    rows = []
    # each distinct analysis counts once, as in the app (D-18)
    for guardrails, chosen in (
        ("off", [r for r in results if r.counted]),
        ("on", [r for r in marked if r.counted]),
    ):
        estimate = np.array([r.estimate for r in chosen])
        rows.append(
            {
                "scenario": scenario,
                "seed": seed,
                "guardrails": guardrails,
                "analyses": len(chosen),
                "true_effect": data.attrs["true_effect"],
                "median_estimate": round(float(np.median(estimate)), 4),
                "share_significant": round(float(np.mean([r.p_value < 0.05 for r in chosen])), 4),
            }
        )
    return rows


def simulation() -> pd.DataFrame:
    table = pd.DataFrame([row for s in SCENARIOS for seed in SEEDS for row in one_run(s, seed)])
    table.to_csv(OUT / "simulation_runs.csv", index=False, lineterminator="\n")
    summary = (
        table.groupby(["scenario", "guardrails"], sort=False)
        .agg(
            true_effect=("true_effect", "first"),
            median=("median_estimate", "median"),
            lowest=("median_estimate", lambda x: x.quantile(0.025)),
            highest=("median_estimate", lambda x: x.quantile(0.975)),
            significant=("share_significant", "mean"),
        )
        .round(3)
        .reset_index()
    )
    summary.to_csv(OUT / "simulation_summary.csv", index=False, lineterminator="\n")
    return summary


def simulation_figure(summary: pd.DataFrame) -> None:
    colors = palette(False)
    figure = Figure(figsize=(6.4, 3.3), layout="constrained")
    ax = figure.subplots()
    for i, scenario in enumerate(SCENARIOS):
        part = summary[summary.scenario == scenario].set_index("guardrails")
        truth = part.true_effect.iloc[0]
        ax.plot([truth, truth], [i - 0.35, i + 0.35], color="black", linewidth=2)
        for offset, key, marker, filled in ((-0.13, "off", "o", False), (0.13, "on", "o", True)):
            row = part.loc[key]
            color = colors.sig_opposite if key == "off" else colors.sig_same
            ax.plot([row.lowest, row.highest], [i + offset] * 2, color=color, linewidth=1.4)
            ax.plot(
                row["median"],
                i + offset,
                marker,
                color=color,
                markerfacecolor=color if filled else "white",
                markersize=7,
            )
    ax.plot([], [], "o", color=colors.sig_opposite, markerfacecolor="white", label="Guardrails off")
    ax.plot([], [], "o", color=colors.sig_same, label="Guardrails on")
    ax.plot([], [], "|", color="black", markersize=12, markeredgewidth=2, label="True effect")
    ax.set_yticks(range(len(SCENARIOS)), list(SCENARIOS.values()))
    ax.invert_yaxis()
    ax.set_xlabel("Typical effect of one more hour of sleep on the grade (points)")
    ax.spines[["top", "right"]].set_visible(False)
    figure.legend(loc="outside upper center", ncols=3, frameon=False)
    figure.savefig(OUT / "simulation.pdf", metadata={"CreationDate": None})


def hurricane_figure() -> None:
    session = load_session("examples/hurricanes/results/rating.msession")
    figure = spec_curve_figure(
        session.results,
        session.decisions,
        y_label="Effect on log(deaths + 1)",
        figsize=(8.4, 5.8),
    )
    # the longest heading ("STORM STRENGTH KEPT EQUAL") needs more room on the left
    figure.axes[0].get_subplotspec().get_gridspec().update(left=0.3)
    figure.savefig(OUT / "hurricanes.pdf", metadata={"CreationDate": None})


def fertility_figure() -> None:
    every = pd.read_csv("examples/fertility/results/all_analyses.csv")
    every = every[~every.repeat]  # each distinct analysis once (D-18)
    colors = palette(False)
    figure = Figure(figsize=(6.4, 3.4), layout="constrained")
    axes = figure.subplots(1, 2, sharex=True, sharey=True)
    rules = sorted(every.fertility.unique())
    groups = (("single", "Single"), ("partnered", "In a relationship"))
    for ax, (group, title) in zip(axes, groups, strict=True):
        for i, rule in enumerate(rules):
            part = every[(every.group == group) & (every.fertility == rule)]
            part = part.sort_values("estimate")
            # spread the points of one rule so they can be told apart
            y = i + ((np.arange(len(part)) * 17) % len(part) / len(part) - 0.5) * 0.7
            sig = (part.p_value < 0.05).to_numpy()
            for mask, face, edge in (
                (~sig, "white", colors.not_significant),
                (sig, colors.sig_same, colors.sig_same),
            ):
                ax.scatter(
                    part.estimate[mask], y[mask], s=13, facecolor=face, edgecolor=edge, lw=0.8
                )
        ax.axvline(0, color="black", linewidth=1)
        ax.set_title(title, fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_yticks(range(len(rules)), rules)
    axes[0].invert_yaxis()
    figure.supxlabel("Religiosity, high minus low fertility (points)", fontsize=9)
    figure.savefig(OUT / "fertility.pdf", metadata={"CreationDate": None})


def architecture_figure() -> None:
    figure = Figure(figsize=(6.4, 3.6))
    ax = figure.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)
    ax.axis("off")

    def box(x, y, w, h, title, body, fill):
        ax.add_patch(
            FancyBboxPatch(
                (x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5", fc=fill, ec="#44546a"
            )
        )
        ax.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", weight="bold", size=9)
        ax.text(x + w / 2, y + (h - 4.5) / 2, body, ha="center", va="center", size=7.5)

    def arrow(start, end):
        ax.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "->", "color": "#44546a"})

    box(
        4,
        39,
        92,
        14,
        "gui: local web page (Streamlit)",
        "app.py draws   |   state.py holds the controller (no Streamlit import)\n"
        "jobs.py runs the analyses in a worker thread   |   charts.py draws the curve",
        "#eaf1fb",
    )
    box(
        4,
        20,
        58,
        13,
        "core: analysis engine",
        "api.py (public facade): profiling, choices, specifications,\n"
        "models, inference, guardrails, plan lock, cherry-pick check",
        "#eef6ec",
    )
    box(
        66,
        20,
        30,
        13,
        "io and plots",
        "load files; script, JSON,\nPDF, session; figures",
        "#fdf3e1",
    )
    box(
        4,
        3,
        92,
        11,
        "shared state: one Session dataclass",
        "question, choices, fairness answers, seed, plan fingerprint, results",
        "#f2f2f2",
    )
    arrow((33, 39), (33, 33))
    arrow((81, 39), (81, 33))
    arrow((66, 26.5), (62, 26.5))
    arrow((33, 20), (33, 14))
    arrow((81, 20), (81, 14))
    figure.savefig(OUT / "architecture.pdf", metadata={"CreationDate": None})


def main() -> None:
    if not Path("paper").is_dir():
        raise SystemExit("Run this from the repository root.")
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SCREENSHOT, OUT / "interface.png")
    architecture_figure()
    hurricane_figure()
    fertility_figure()
    summary = simulation()
    simulation_figure(summary)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
