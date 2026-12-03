from __future__ import annotations

import pandas as pd
import pytest

from multiverse_studio.core.choices import suggest_decisions
from multiverse_studio.core.profiling import profile_data
from multiverse_studio.core.types import DecisionKind


def test_suggestions_for_simulated_students(real_df):
    decisions = suggest_decisions(profile_data(real_df), "grade", "sleep_hours", real_df)
    kinds = {d.kind for d in decisions}
    assert {DecisionKind.OUTLIERS, DecisionKind.CONTROLS, DecisionKind.MISSING} <= kinds
    controls = next(d for d in decisions if d.kind is DecisionKind.CONTROLS)
    assert controls.options[0].params["columns"] == []
    assert controls.options[1].params["columns"] == ["study_hours"]
    assert all(d.explanation for d in decisions)


def test_subset_levels_need_30_rows():
    df = pd.DataFrame(
        {"y": range(100), "x": [i % 7 + 0.5 for i in range(100)], "g": ["a"] * 80 + ["b"] * 20}
    )
    decisions = suggest_decisions(profile_data(df), "y", "x", df)
    subset = next(d for d in decisions if d.kind is DecisionKind.SUBSET)
    assert [o.id for o in subset.options] == ["all", "g=a"]


def test_skewed_positive_x_gets_log_option():
    xs = [1.0] * 50 + [2.0] * 20 + [5.0] * 5 + [40.0, 60.0, 90.0]
    df = pd.DataFrame({"y": [v * 0.5 + i % 3 for i, v in enumerate(xs)], "x": xs})
    decisions = suggest_decisions(profile_data(df), "y", "x", df)
    assert any(d.id == "transform_x" for d in decisions)


def test_no_decisions_for_clean_two_column_data():
    df = pd.DataFrame({"y": [1.0, 2.1, 2.9, 4.2, 5.1], "x": [1.1, 2.0, 3.2, 3.9, 5.0]})
    assert suggest_decisions(profile_data(df), "y", "x", df) == []


@pytest.mark.parametrize(
    "y,x,msg", [("y", "y", "different"), ("y", "nope", "not in the data"), ("y", "t", "must be")]
)
def test_invalid_questions(y, x, msg):
    df = pd.DataFrame({"y": [1.0, 2.0, 3.0], "t": ["a", "b", "c"]})
    with pytest.raises(ValueError, match=msg):
        suggest_decisions(profile_data(df), y, x, df)


def test_id_columns_are_not_offered_as_controls():
    """Bug 6: a row number or ID is a label, not something to keep equal."""
    import numpy as np

    rng = np.random.default_rng(0)
    n = 120
    df = pd.DataFrame(
        {
            "id": np.arange(1, n + 1),  # named ID
            "rowno": rng.permutation(n) + 1000,  # unnamed, but a gap-free run of whole numbers
            "StudentID": rng.permutation(n) * 7,  # named ID, not consecutive
            "income": rng.normal(5e4, 1e4, n).round(0),  # all different, but a measurement
            "paid": rng.integers(0, 2, n),  # ends in "id", but not an ID
            "x": rng.normal(size=n),
        }
    )
    df["y"] = df.x + rng.normal(size=n)
    decisions = suggest_decisions(profile_data(df), "y", "x", df)
    controls = next(d for d in decisions if d.kind is DecisionKind.CONTROLS)
    offered = {c for o in controls.options for c in o.params["columns"]}
    assert offered == {"income", "paid"}


@pytest.mark.parametrize("name", ["rownames", "row.names", "Unnamed: 0", "...1"])
def test_row_name_columns_from_other_tools_are_not_offered(name):
    """R (Rdatasets), pandas/Excel and readr write the row names as a column. In the
    birth-weight data the rows are sorted by the outcome, so keeping that column equal
    hid the smoking effect (-284 g became -2 g)."""
    import numpy as np

    rng = np.random.default_rng(1)
    n = 120
    df = pd.DataFrame(
        {
            name: np.sort(rng.choice(np.arange(1, 400), n, replace=False)),  # gaps
            "age": rng.integers(18, 45, n),
            "x": rng.normal(size=n),
        }
    )
    df["y"] = df.x + rng.normal(size=n)
    decisions = suggest_decisions(profile_data(df), "y", "x", df)
    controls = next(d for d in decisions if d.kind is DecisionKind.CONTROLS)
    offered = {c for o in controls.options for c in o.params["columns"]}
    assert offered == {"age"}


def _birthweight_like():
    """Like the birth-weight data: an outcome-derived column comes first in the file and
    the real confounder comes after the first four usable columns (bug 26)."""
    import numpy as np

    rng = np.random.default_rng(2)
    n = 300
    df = pd.DataFrame({"x": rng.integers(0, 2, n).astype(float)})
    df["conf"] = rng.normal(size=n) + df.x
    df["y"] = -1.0 * df.x + 2.0 * df.conf + rng.normal(size=n)
    df.insert(0, "y_low", (df.y < 0).astype(int))  # derived from the outcome
    for i in range(3):
        df.insert(1 + i, f"noise{i}", rng.normal(size=n))
    return df[["y_low", "noise0", "noise1", "noise2", "x", "conf", "y"]]


def test_default_keeps_first_four_and_candidates_list_all():
    df = _birthweight_like()
    prof = profile_data(df)
    controls = next(d for d in suggest_decisions(prof, "y", "x", df) if d.id == "controls")
    assert controls.options[-1].params["columns"] == ["y_low", "noise0", "noise1", "noise2"]
    from multiverse_studio.core.choices import control_candidates

    assert control_candidates(prof, "y", "x", df) == ["y_low", "noise0", "noise1", "noise2", "conf"]


def test_user_chosen_controls_in_user_order():
    df = _birthweight_like()
    decisions = suggest_decisions(profile_data(df), "y", "x", df, controls=["conf", "noise1"])
    controls = next(d for d in decisions if d.id == "controls")
    assert [o.params["columns"] for o in controls.options] == [[], ["conf"], ["conf", "noise1"]]
    assert [o.label for o in controls.options] == ["Nothing", "conf", "conf + noise1"]


def test_no_controls_and_bad_controls():
    df = _birthweight_like()
    prof = profile_data(df)
    assert not any(d.id == "controls" for d in suggest_decisions(prof, "y", "x", df, controls=[]))
    with pytest.raises(ValueError, match="can't be kept equal"):
        suggest_decisions(prof, "y", "x", df, controls=["y"])


def test_choosing_the_right_control_recovers_the_effect():
    from multiverse_studio.core import api

    df = _birthweight_like()
    prof = profile_data(df)
    decisions = suggest_decisions(prof, "y", "x", df, controls=["conf"])
    results = api.run_multiverse(df, "y", "x", "linear", decisions, api.build_specs(decisions))
    everyone = [
        r
        for r in results
        if all(v in ("all", "none", "c1", "drop", "mean") for v in r.choices.values())
    ]
    with_conf = [r.estimate for r in everyone if r.choices["controls"] == "c1"]
    without = [r.estimate for r in everyone if r.choices["controls"] == "none"]
    assert with_conf and all(abs(e - (-1.0)) < 0.3 for e in with_conf)
    assert all(e > 0 for e in without)  # the confounder flips the sign when not kept equal
