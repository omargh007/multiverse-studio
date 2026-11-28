"""Two-word columns: the user can see and choose which word counts as 1."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from multiverse_studio.core import api
from multiverse_studio.core.types import Session, Spec


@pytest.fixture
def trial() -> pd.DataFrame:
    """The drug raises the score by 2 and makes recovery more likely."""
    rng = np.random.default_rng(1)
    drug = rng.random(300) < 0.5
    return pd.DataFrame(
        {
            "group": np.where(drug, "drug", "placebo"),
            "score": 50 + 2 * drug + rng.normal(0, 2, 300),
            "recovered": np.where(rng.random(300) < 0.3 + 0.4 * drug, "recovered", "still ill"),
        }
    )


def _decisions(df, y):
    return api.suggest_decisions(api.profile_data(df), y, "group", df)


def _level(decisions, role):
    return next(d for d in decisions if d.id == f"level_{role}")


def _fit(df, y, family, decisions):
    return api.fit_one(df, y, "group", family, decisions, api.build_specs(decisions)[0])


def test_default_keeps_the_old_coding_but_says_so(trial):
    decisions = _decisions(trial, "score")
    option = _level(decisions, "x").options
    assert len(option) == 1  # never two codings in one multiverse
    assert option[0].label == "placebo compared with drug"
    assert _fit(trial, "score", "linear", decisions).estimate < 0


def test_swapping_flips_the_sign_and_nothing_else(trial):
    decisions = _decisions(trial, "score")
    before = _fit(trial, "score", "linear", decisions)
    swapped = [
        api.level_decision("x", "group", "drug", "placebo") if d.id == "level_x" else d
        for d in decisions
    ]
    after = _fit(trial, "score", "linear", swapped)
    assert after.estimate == pytest.approx(-before.estimate)
    assert after.p_value == pytest.approx(before.p_value) and after.n_obs == before.n_obs
    assert after.estimate == pytest.approx(2, abs=0.6)


def test_outcome_words_get_their_own_choice(trial):
    decisions = _decisions(trial, "recovered")
    assert _level(decisions, "y").options[0].params["value"] == "still ill"
    chosen = [
        api.level_decision("x", "group", "drug", "placebo"),
        api.level_decision("y", "recovered", "recovered", "still ill"),
    ]
    assert _fit(trial, "recovered", "logistic", chosen).estimate > 0


def test_numbers_and_yes_no_booleans_need_no_choice(trial):
    df = trial.assign(group=(trial.group == "drug").astype(int))
    assert not [d for d in _decisions(df, "score") if d.id.startswith("level_")]


def test_changed_words_are_reported_not_silently_recoded(trial):
    decisions = _decisions(trial, "score")
    df = trial.assign(group=trial.group.replace({"placebo": "control"}))
    result = api.fit_one(
        df,
        "score",
        "group",
        "linear",
        decisions,
        Spec(0, {d.id: d.options[0].id for d in decisions}),
    )
    assert result.estimate is None and "control" in result.error


def test_methods_text_names_the_comparison(trial):
    decisions = _decisions(trial, "recovered")
    s = Session(y="recovered", x="group", family="logistic", decisions=decisions)
    text = api.methods_paragraph(s)
    assert "compares group = placebo with drug" in text
    assert "recovered = still ill was counted as 1" in text
    assert "which group counts" not in text.lower() and "(1 options)" not in text


def test_choice_survives_save_and_changes_the_fingerprint(trial, tmp_path):
    path = tmp_path / "t.csv"
    trial.to_csv(path, index=False)
    decisions = _decisions(trial, "score")
    s = Session(data_path=str(path), y="score", x="group", family="linear", decisions=decisions)
    default = api.plan_hash(s)
    s.decisions = [api.level_decision("x", "group", "drug", "placebo")]
    assert api.plan_hash(s) != default
    assert api.session_from_dict(api.session_to_dict(s)).decisions == s.decisions
