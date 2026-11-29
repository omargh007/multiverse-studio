from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from multiverse_studio.core.models import fit_one, prepare_data
from multiverse_studio.core.types import Decision, DecisionKind, Option, Spec


def _data(n=200, seed=0):
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n)
    z = rng.normal(0, 1, n)
    y = 2.0 * x + 1.0 * z + rng.normal(0, 1, n)
    return pd.DataFrame({"y": y, "x": x, "z": z, "g": np.where(rng.random(n) < 0.5, "a", "b")})


CONTROLS = Decision(
    "controls",
    DecisionKind.CONTROLS,
    "c",
    (Option("none", "none", {"columns": []}), Option("z", "z", {"columns": ["z"]})),
)


def test_ols_matches_statsmodels_directly():
    df = _data()
    r = fit_one(df, "y", "x", "linear", [CONTROLS], Spec(0, {"controls": "z"}))
    ref = sm.OLS(df["y"], sm.add_constant(df[["x", "z"]])).fit()
    assert r.ok and r.n_obs == 200
    assert r.estimate == pytest.approx(ref.params["x"])
    assert r.p_value == pytest.approx(ref.pvalues["x"])
    assert r.ci_low < r.estimate < r.ci_high


def test_logistic_and_poisson():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, 400)
    yb = (rng.random(400) < 1 / (1 + np.exp(-1.5 * x))).astype(int)
    yc = rng.poisson(np.exp(0.5 + 0.4 * x))
    df = pd.DataFrame({"x": x, "yb": yb, "yc": yc})
    rb = fit_one(df, "yb", "x", "logistic", [], Spec(0, {}))
    rc = fit_one(df, "yc", "x", "poisson", [], Spec(0, {}))
    assert rb.estimate == pytest.approx(1.5, abs=0.4)
    assert rc.estimate == pytest.approx(0.4, abs=0.1)


def test_binary_text_outcome_and_categorical_control():
    df = _data()
    df["passed"] = np.where(df["y"] > 0, "yes", "no")
    df["city"] = np.tile(["x", "y", "z", "w"], 50)
    dec = Decision(
        "controls", DecisionKind.CONTROLS, "c", (Option("c", "city", {"columns": ["city"]}),)
    )
    r = fit_one(df, "passed", "x", "logistic", [dec], Spec(0, {"controls": "c"}))
    assert r.ok and r.estimate > 0


def test_processing_order_subset_missing_outliers_transform():
    df = pd.DataFrame(
        {
            "y": [1.0, 2.0, 3.0, 4.0, 100.0, 5.0, None, 6.0] * 5,
            "x": [1.0, 2.0, None, 4.0, 5.0, 6.0, 7.0, 8.0] * 5,
            "g": ["a"] * 20 + ["b"] * 20,
        }
    )
    decisions = [
        Decision("s", DecisionKind.SUBSET, "s", (Option("a", "a", {"column": "g", "value": "a"}),)),
        Decision("m", DecisionKind.MISSING, "m", (Option("mean", "mean", {"method": "mean"}),)),
        Decision(
            "o",
            DecisionKind.OUTLIERS,
            "o",
            (Option("iqr", "iqr", {"rule": "iqr", "k": 1.5, "columns": ["y"]}),),
        ),
        Decision(
            "t", DecisionKind.TRANSFORM, "t", (Option("log", "log", {"column": "x", "fn": "log"}),)
        ),
    ]
    data, controls = prepare_data(
        df, "y", "x", decisions, Spec(0, {"s": "a", "m": "mean", "o": "iqr", "t": "log"})
    )
    assert controls == []
    assert len(data) < 20  # subset to 20 rows, y missing dropped, outlier y=100 dropped
    assert data["y"].max() < 100
    assert data["x"].min() >= 0  # log of values >= 1


def test_errors_are_returned_not_raised():
    df = _data(n=8)
    r = fit_one(df, "y", "x", "linear", [], Spec(0, {}))
    assert not r.ok and "too few" in r.error
    df2 = _data()
    df2["x"] = 1.0
    assert "only one value" in fit_one(df2, "y", "x", "linear", [], Spec(0, {})).error
    bad_log = Decision(
        "t", DecisionKind.TRANSFORM, "t", (Option("log", "log", {"column": "x", "fn": "log"}),)
    )
    r3 = fit_one(_data(), "y", "x", "linear", [bad_log], Spec(0, {"t": "log"}))
    assert "log" in r3.error
    missing_col = Decision(
        "c", DecisionKind.CONTROLS, "c", (Option("q", "q", {"columns": ["nope"]}),)
    )
    assert (
        "not found"
        in fit_one(_data(), "y", "x", "linear", [missing_col], Spec(0, {"c": "q"})).error
    )


# ------------------------------------------------ models with no finite estimate


def _one(df, family, controls=()):
    option = Option("c", "c", {"columns": list(controls)})
    decisions = [Decision("controls", DecisionKind.CONTROLS, "c", (option,))] if controls else []
    return fit_one(df, "y", "x", family, decisions, Spec(0, {"controls": "c"} if controls else {}))


def _numbers(seed=1, n=80):
    return np.random.default_rng(seed).normal(0, 1, n)


@pytest.mark.parametrize(
    "data, controls",
    [
        # the factor splits yes from no exactly
        (pd.DataFrame({"x": _numbers(), "y": (_numbers() > 0).astype(int)}), ()),
        # one group of the factor always answers yes
        (pd.DataFrame({"x": [0] * 40 + [1] * 40, "y": [0, 1] * 20 + [1] * 40}), ()),
        # a kept-equal column splits the answer, so the whole model does not converge
        (
            pd.DataFrame({"x": _numbers(2), "c": _numbers(), "y": (_numbers() > 0.2).astype(int)}),
            ("c",),
        ),
    ],
)
def test_a_logistic_model_that_does_not_converge_is_not_counted(data, controls):
    r = _one(data, "logistic", controls)
    assert not r.ok and r.estimate is None and "did not converge" in r.error


@pytest.mark.parametrize("tiny", ["control", "factor"])
def test_very_small_values_do_not_make_a_healthy_model_unfittable(tiny):
    rng = np.random.default_rng(17)
    x, c = rng.normal(0, 1, 500), rng.normal(0, 1, 500)
    y = (rng.random(500) < 1 / (1 + np.exp(-0.7 * x - 0.3 * c))).astype(int)
    plain = sm.Logit(y, sm.add_constant(np.column_stack([x, c]))).fit(disp=0)
    small = 1e-6 if tiny == "factor" else 1.0
    shrink = 1e-6 if tiny == "control" else 1.0
    df = pd.DataFrame({"x": 3 * small + x * small, "c": 3 * shrink + c * shrink, "y": y})
    r = _one(df, "logistic", ("c",))
    assert r.ok, r.error
    assert r.estimate * small == pytest.approx(plain.params[1], rel=1e-5)
    assert r.std_error * small == pytest.approx(plain.bse[1], rel=1e-4)
    assert r.p_value == pytest.approx(plain.pvalues[1], rel=1e-3)
    assert r.ci_low < r.estimate < r.ci_high


def test_a_strong_logistic_effect_still_counts():
    x = _numbers(n=200)
    p = 1 / (1 + np.exp(-3 * x))
    df = pd.DataFrame({"x": x, "y": (np.random.default_rng(5).random(200) < p).astype(int)})
    r = _one(df, "logistic")
    assert r.ok and 1.5 < r.estimate < 6


@pytest.mark.parametrize(
    "data, controls, column",
    [
        (pd.DataFrame({"x": [0] * 20 + [1] * 20, "y": [1, 2, 3, 4] * 5 + [0] * 20}), (), "x"),
        (
            pd.DataFrame({"x": _numbers(n=60), "town": ["a", "b", "c"] * 20, "y": [1, 2, 0] * 20}),
            ("town",),
            "town",
        ),
    ],
)
def test_a_count_model_with_an_all_zero_group_is_not_counted(data, controls, column):
    r = _one(data, "poisson", controls)
    assert not r.ok and f"'{column}'" in r.error and "count of 0" in r.error


def test_rare_counts_without_an_empty_group_still_count():
    df = pd.DataFrame({"x": [0, 1] * 40, "y": [0] * 77 + [1, 1, 1]})
    r = _one(df, "poisson")
    assert r.ok and abs(r.estimate) < 5
