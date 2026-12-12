"""Case study 2 can be repeated from the files in the repository."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm

from multiverse_studio.core import api
from multiverse_studio.io.loaders import load_table
from multiverse_studio.io.session_store import load_session

ROOT = Path(__file__).resolve().parents[2]
CASE = ROOT / "examples" / "fertility"

if not (ROOT / "examples" / "data").exists():  # left out of the published package
    pytest.skip("example data not present", allow_module_level=True)

_spec = importlib.util.spec_from_file_location("fertility_case", CASE / "case.py")
case = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(case)


@pytest.fixture(autouse=True)
def at_repo_root(monkeypatch):
    monkeypatch.chdir(ROOT)  # the saved files use paths relative to the repository


def test_prepared_table_matches_the_generator():
    table = case.prepare(pd.read_csv(case.SOURCE))
    assert len(table) == 502
    pd.testing.assert_frame_equal(table, pd.read_csv(case.PREPARED), check_dtype=False)


def test_preparation_reproduces_the_published_test():
    """Durante et al., study 2, as re-run by Steegen et al.: F(1,299) = 8.21, p = .004."""
    table = case.prepare(pd.read_csv(case.SOURCE))
    frame = table.rename(columns={"fertility_F1_NMO1": "fert", "status_R1": "status"})
    frame = frame[frame.fert.notna() & frame.status.isin(case.GROUPS)]
    model = smf.ols("religiosity ~ C(fert, Sum) * C(status, Sum)", frame).fit()
    row = anova_lm(model, typ=3).loc["C(fert, Sum):C(status, Sum)"]
    assert int(model.df_resid) == 299
    assert row["F"] == pytest.approx(8.21, abs=0.005)
    assert row["PR(>F)"] == pytest.approx(0.004, abs=0.0005)


def test_significant_interactions_over_all_data_sets():
    """The README's 91 of 210 (Steegen et al. report 88)."""
    table = case.prepare(pd.read_csv(case.SOURCE))
    p_values = []
    for rule in case.FERTILITY:
        for nmo, cycles in case.NEXT_PERIOD.items():
            for status in case.RELATIONSHIP:
                for cycle in cycles:
                    for sure_only in (False, True):
                        fert = table[f"fertility_{rule}_{nmo}"]
                        group = table[f"status_{status}"]
                        keep = fert.notna() & group.isin(case.GROUPS)
                        if cycle != "none":
                            keep &= table[f"keep_{cycle}_25_35"] == "yes"
                        if sure_only:
                            keep &= table.keep_certain == "yes"
                        frame = pd.DataFrame(
                            {"y": table.religiosity, "high": fert == "high", "single": group}
                        )[keep]
                        frame["high"] = frame.high.astype(int)
                        frame["single"] = (frame.single == "single").astype(int)
                        model = smf.ols("y ~ high * single", frame).fit()
                        p_values.append(model.pvalues["high:single"])
    assert len(p_values) == 210
    assert sum(p < 0.05 for p in p_values) == 91


def test_every_saved_analysis_repeats():
    saved = pd.read_csv(case.RESULTS / "all_analyses.csv")
    assert len(saved) == 420 and saved.groupby("group").size().tolist() == [210, 210]
    table = load_table(case.PREPARED)
    keys = ["relationship", "cycle_length", "certainty"]
    for (group, rule, nmo), part in saved.groupby(["group", "fertility", "next_period"]):
        decisions = case.decisions(rule, nmo, group)
        results = api.run_multiverse(
            table,
            "religiosity",
            f"fertility_{rule}_{nmo}",
            "linear",
            decisions,
            api.build_specs(decisions),
        )
        new = {tuple(r.choices[k] for k in ("status", "cycle", "certainty")): r for r in results}
        assert len(new) == len(part)
        for old in part.itertuples():
            r = new[tuple(getattr(old, k) for k in keys)]
            assert r.n_obs == old.rows
            assert r.estimate == pytest.approx(old.estimate, abs=1e-8)
            assert r.p_value == pytest.approx(old.p_value, abs=1e-8)


@pytest.mark.parametrize("group", case.GROUPS)
def test_original_choices_still_verify(group):
    saved = load_session(case.RESULTS / f"original_choices_{group}.msession")
    assert api.verify_plan(saved, saved.blind), "the plan or the data file changed"
    assert saved.decisions == case.decisions(*case.ORIGINAL, group)
    assert all(r.valid for r in saved.results)


def test_label_counts_match_the_runs():
    runs = pd.read_csv(case.RESULTS / "runs.csv")
    assert len(runs) == 30 and (runs.repeats > 0).all()
    assert "mixed" not in set(runs.label)
    text = (CASE / "README.md").read_text(encoding="utf-8")
    for group, label in (("single", "Single"), ("partnered", "Partnered")):
        part = runs[runs.group == group]
        consistent = part[part.label == "consistent"]
        row = f"| {label} | {len(consistent)} of 15"
        assert row in text, row
    single = runs[(runs.group == "single") & (runs.label == "consistent")]
    names = ", ".join(f"{r.fertility} {r.next_period}" for r in single.itertuples())
    assert f"| Single | {len(single)} of 15 ({names}) |" in text
    original = runs.set_index(["group", "fertility", "next_period"]).loc[("single", "F1", "NMO1")]
    assert f"p = {original.luck_check_p:.3f}" in text


def test_summary_counts_match_the_analyses():
    every = pd.read_csv(case.RESULTS / "all_analyses.csv")
    text = (CASE / "README.md").read_text(encoding="utf-8")
    # within one group, one other relationship rule picks the same women as R3
    for group, label, twin in (("single", "Single", "R2"), ("partnered", "Partnered", "R1")):
        part = every[every.group == group]
        keys = ["fertility", "next_period", "cycle_length", "certainty"]
        same = [
            part[part.relationship == r].set_index(keys)[["estimate", "rows"]].sort_index()
            for r in (twin, "R3")
        ]
        pd.testing.assert_frame_equal(*same)
        for name, rows in (
            (f"{label}, all {len(part)} as planned", part),
            (f"{label}, each analysis once", part[~part.repeat]),
        ):
            sig = rows.p_value < 0.05
            row = (
                f"| {name} | {len(rows)} | {rows.estimate.median():+.3f} | "
                f"{(rows.estimate > 0).sum()} | {(rows.estimate < 0).sum()} | "
                f"{(sig & (rows.estimate > 0)).sum()} | {(sig & (rows.estimate < 0)).sum()} |"
            )
            assert row in text, row


def test_the_app_reproduces_the_published_interaction():
    """D-20: through the app's own engine, the original choices give F(1,299) = 8.21,
    p = .004, and 91 of the 210 data sets a significant interaction (as statsmodels above)."""
    table = load_table(case.PREPARED)
    significant = total = 0
    for rule in case.FERTILITY:
        for nmo in case.NEXT_PERIOD:
            decisions = case.interaction_decisions(rule, nmo)
            specs = api.build_specs(decisions)
            x = f"fertility_{rule}_{nmo}"
            results = api.run_multiverse(table, "religiosity", x, "linear", decisions, specs)
            total += len(results)
            significant += sum(r.ok and r.p_value < 0.05 for r in results)
            if (rule, nmo) == case.ORIGINAL:
                (original,) = [
                    r
                    for r in results
                    if r.choices
                    == {
                        "cycle": "none",
                        "certainty": "all",
                        "level_x": "fertility_F1_NMO1=high",
                        "moderator": "R1",
                    }
                ]
                assert original.n_obs == 303
                assert (original.estimate / original.std_error) ** 2 == pytest.approx(
                    8.21, abs=0.005
                )
                assert original.p_value == pytest.approx(0.004, abs=0.0005)
    assert (significant, total) == (91, 210)


def test_saved_interaction_run_verifies_and_matches_its_tables():
    saved = load_session(case.RESULTS / "original_choices_interaction.msession")
    assert api.verify_plan(saved, saved.blind), "the plan or the data file changed"
    assert saved.decisions == case.interaction_decisions(*case.ORIGINAL)
    every = pd.read_csv(case.RESULTS / "interaction_analyses.csv")
    runs = pd.read_csv(case.RESULTS / "interaction_runs.csv")
    assert len(every) == 210 and len(runs) == 15 and (runs.repeats == 0).all()
    assert (every.p_value < 0.05).sum() == 91
    summary = (case.RESULTS / "interaction_summary.md").read_text(encoding="utf-8")
    labels = " / ".join(str((runs.label == k).sum()) for k in ("consistent", "mixed", "fragile"))
    assert f"| 210 | {every.estimate.median():+.3f} |" in summary and labels in summary
