"""Does the effect of X depend on another column? Interaction terms (D-20)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import statsmodels.formula.api as smf

from multiverse_studio.core import api
from multiverse_studio.core.serialize import session_from_dict, session_to_dict
from multiverse_studio.core.types import GuardrailAnswers, Session


def data(n: int = 400, interaction: float = 1.5, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame(
        {
            "x": rng.normal(size=n),
            "g": rng.choice(["a", "b", "c"], n, p=[0.45, 0.45, 0.1]),
            "w": rng.normal(size=n),
        }
    )
    df["y"] = 1 + 0.5 * df.x + interaction * df.x * (df.g == "b") + 0.3 * df.w
    df["y"] += rng.normal(size=n)
    df["count"] = rng.poisson(np.exp(0.2 + 0.3 * df.x * (df.g == "b")))
    df["yes"] = (rng.random(n) < 1 / (1 + np.exp(-(df.x * (df.g == "b"))))).astype(int)
    return df


def run(df, decisions, family="linear", y="y"):
    return api.run_multiverse(df, y, "x", family, decisions, api.build_specs(decisions))


def test_estimate_is_the_interaction_coefficient():
    df = data()
    decisions = [api.moderator_decision("g", "b", "a"), api.controls_decision(["w"])]
    plain, with_w = run(df, decisions)
    two = df[df.g.isin(["a", "b"])].assign(gb=lambda d: (d.g == "b") * 1.0)  # "c" left out
    for result, formula in ((plain, "y ~ x * gb"), (with_w, "y ~ x * gb + w")):
        fit = smf.ols(formula, two).fit()
        assert result.estimate == pytest.approx(fit.params["x:gb"])
        assert result.p_value == pytest.approx(fit.pvalues["x:gb"])
        assert result.n_obs == len(two)


def test_numeric_moderator_and_other_families():
    df = data()
    (numeric,) = run(df, [api.moderator_decision("w")])
    assert numeric.estimate == pytest.approx(smf.ols("y ~ x * w", df).fit().params["x:w"])
    two = df[df.g.isin(["a", "b"])].assign(gb=lambda d: (d.g == "b") * 1.0)
    moderator = [api.moderator_decision("g", "b", "a")]
    (poisson,) = run(df, moderator, "poisson", "count")
    fit = smf.poisson("count ~ x * gb", two).fit(disp=0)
    assert poisson.estimate == pytest.approx(fit.params["x:gb"], rel=1e-4)
    (logistic,) = run(df, moderator, "logistic", "yes")
    fit = smf.logit("yes ~ x * gb", two).fit(disp=0)
    assert logistic.estimate == pytest.approx(fit.params["x:gb"], rel=1e-4)


def test_one_group_left_cannot_be_fitted():
    only_b = data()[lambda d: d.g == "b"]
    (result,) = run(only_b, [api.moderator_decision("g", "b", "a")])
    assert not result.ok and "only one value" in result.error


def test_moderator_is_asked_about_and_can_be_unfair():
    df = data()
    decisions = [api.moderator_decision("g", "b", "a")]
    assert api.variables_to_assess(decisions) == ["g"]
    results = run(df, decisions)
    assert api.conditioned_on(results[0], decisions) == {"g"}
    collider = api.assess_controls({"g": GuardrailAnswers(False, True, True)})
    assert not api.mark_validity(results, decisions, collider)[0].valid


def test_luck_check_tests_the_interaction_not_the_main_effect():
    """A strong main effect with no interaction must not pass the luck check."""
    decisions = [api.moderator_decision("g", "b", "a"), api.controls_decision(["w"])]
    p = {}
    for name, size in (("none", 0.0), ("real", 1.5)):
        df = data(n=300, interaction=size, seed=4)
        specs = api.build_specs(decisions)
        results = api.run_multiverse(df, "y", "x", "linear", decisions, specs)
        p[name] = api.permutation_test(
            df, "y", "x", "linear", decisions, specs, results, n_permutations=60, seed=1
        )
    assert p["real"] < 0.05 < p["none"]


def test_saved_plan_keeps_the_moderator(tmp_path):
    df = data()
    s = Session(y="y", x="x", family="linear", decisions=[api.moderator_decision("w")])
    back = session_from_dict(session_to_dict(s))
    assert back.decisions == s.decisions
    assert api.lock_plan(back).sha256 == api.lock_plan(s).sha256
    assert "product with x" in api.methods_paragraph(s)
    assert api.moderator_candidates(api.profile_data(df), "y", "x", df) == ["w", "count", "yes"]
