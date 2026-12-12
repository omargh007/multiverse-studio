"""Case study 1 can be repeated from the files in the repository."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from multiverse_studio.core import api
from multiverse_studio.io.loaders import load_table
from multiverse_studio.io.session_store import load_session

ROOT = Path(__file__).resolve().parents[2]
CASE = ROOT / "examples" / "hurricanes"
DATA = ROOT / "examples" / "data"

if not DATA.exists():  # the data are left out of the published package
    pytest.skip("example data not present", allow_module_level=True)

_spec = importlib.util.spec_from_file_location("hurricane_case", CASE / "case.py")
case = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(case)


@pytest.fixture(autouse=True)
def at_repo_root(monkeypatch):
    monkeypatch.chdir(ROOT)  # the saved files use paths relative to the repository


def test_prepared_table_matches_the_generator():
    table = case.prepare(pd.read_csv(case.SOURCE))
    pd.testing.assert_frame_equal(table, pd.read_csv(case.PREPARED), check_dtype=False)
    assert len(table) == 94
    dropped = table.loc[table.without_2_deadliest == "no", "name"]
    assert sorted(dropped) == ["Audrey", "Katrina"]
    dropped = table.loc[table.without_3_costliest == "no", "name"]
    assert sorted(dropped) == ["Andrew", "Katrina", "Sandy"]


@pytest.mark.parametrize("name", list(case.RUNS))
def test_saved_analysis_still_verifies_and_repeats(name):
    saved = load_session(case.RESULTS / f"{name}.msession")
    assert api.verify_plan(saved, saved.blind), "the plan or the data file changed"
    assert saved.decisions == case.decisions(case.RUNS[name][0])
    assert saved.guardrails == case.fairness_answers()

    table = load_table(case.PREPARED)
    again = api.run_multiverse(
        table, saved.y, saved.x, saved.family, saved.decisions, saved.specs, alpha=saved.alpha
    )
    again = api.mark_validity(again, saved.decisions, saved.assessments)
    assert len(again) == 48 and sum(r.valid for r in again) == 16
    for new, old in zip(again, saved.results, strict=True):
        assert (new.choices, new.n_obs, new.valid) == (old.choices, old.n_obs, old.valid)
        assert new.estimate == pytest.approx(old.estimate, abs=1e-8)
        assert new.p_value == pytest.approx(old.p_value, abs=1e-8)


def test_written_numbers_match_the_saved_results():
    """The table in the write-up is what the saved analyses hold."""
    text = (CASE / "README.md").read_text(encoding="utf-8")
    for name, label in (("rating", "Rating"), ("female_or_male", "Female or male")):
        v = load_session(case.RESULTS / f"{name}.msession").verdict
        row = f"| {label} | fair only | {v.n_valid} | {v.median_estimate:+.3f} |"
        assert row in text
        assert v.label == "fragile" and v.share_significant == 0


def test_interaction_with_damage_is_significant_only_without_the_deadliest_storms():
    """D-20: Jung et al.'s claim, tested directly. The saved run still verifies. With damage
    in dollars, as in the original, every significant analysis drops Katrina and Audrey,
    which selects storms by the outcome; with log(damage) one fair analysis of 16 is."""
    saved = load_session(case.RESULTS / "rating_by_damage_negbin.msession")
    assert api.verify_plan(saved, saved.blind), "the plan or the data file changed"
    assert saved.decisions == [*case.decisions("femininity"), api.moderator_decision("damage")]
    every = pd.read_csv(case.RESULTS / "interaction_analyses.csv")
    distinct = every[~every.repeat]
    significant = distinct[distinct.p_value < 0.05]
    dollars = significant[~significant.run.str.contains("log_damage")]
    assert len(dollars) == 4 and set(dollars.deaths) == {"drop2"} and not dollars.fair.any()
    logged = significant[significant.run.str.contains("log_damage")]
    assert logged.run.tolist() == ["female_or_male_by_log_damage_negbin"] and logged.fair.all()
    original = distinct[distinct.run == "rating_by_damage_negbin"]
    assert (original.p_value < 0.05).sum() == 2
    summary = (case.RESULTS / "interaction_summary.md").read_text(encoding="utf-8")
    assert summary.count("| fragile |") == 16
