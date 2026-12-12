"""Luck check by bootstrap under the null (D-17) and repeated analyses (D-18)."""

from __future__ import annotations

import threading
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from multiverse_studio.core import api, inference
from multiverse_studio.core.runner import Cancelled
from multiverse_studio.core.serialize import result_from_dict, result_to_dict
from multiverse_studio.core.types import (
    Decision,
    DecisionKind,
    GuardrailAnswers,
    Option,
    Spec,
)

Y, X = "grade", "sleep_hours"


def _few(real_run, k=12):
    df, decisions, specs, results = real_run
    few = specs[:k]
    return df, decisions, few, [r for r in results if r.spec_id in {s.id for s in few}]


# ------------------------------------------------------------------ null bootstrap
def test_ols_shortcut_matches_statsmodels():
    rng = np.random.default_rng(0)
    exog = sm.add_constant(rng.normal(size=(80, 3)))
    endog = exog @ np.array([1.0, 0.4, -0.2, 0.0]) + rng.normal(size=80)
    fit = sm.OLS(endog, exog).fit()
    est, p = inference._ols_x(endog, exog, 1)
    assert est == pytest.approx(fit.params[1]) and p == pytest.approx(fit.pvalues[1])
    assert np.isnan(inference._ols_x(endog[:3], exog[:3], 1)[1])  # no residual degrees left


def test_bootstrap_finds_real_effect_and_is_seeded(real_run):
    df, decisions, few, obs = _few(real_run)
    kw = {"n_permutations": 40, "seed": 3}
    p1 = api.permutation_test(df, Y, X, "linear", decisions, few, obs, **kw)
    p2 = api.permutation_test(df, Y, X, "linear", decisions, few, obs, **kw)
    assert p1 == p2 == pytest.approx(1 / 41)
    assert (
        api.null_bootstrap_test(df, Y, X, "linear", decisions, few, obs, n_draws=40, seed=3) == p1
    )


def test_bootstrap_no_effect_is_not_significant():
    df = api.simulate("no_effect", n=300, seed=5)
    decisions = api.suggest_decisions(api.profile_data(df), Y, X, df)
    specs = api.build_specs(decisions, max_specs=12, seed=5)
    results = api.run_multiverse(df, Y, X, "linear", decisions, specs)
    p = api.null_bootstrap_test(df, Y, X, "linear", decisions, specs, results, n_draws=60, seed=2)
    assert p > 0.05


def test_bootstrap_holds_the_level_when_x_and_a_control_are_correlated():
    """Seif's point: with a control correlated with X, the null must keep that link.

    Here Y depends only on Z, and X is strongly correlated with Z. Every analysis
    adjusts for Z, so there is no effect of X; the bootstrap must not call it real.
    """
    rng = np.random.default_rng(11)
    n = 250
    z = rng.normal(size=n)
    x = 0.9 * z + 0.45 * rng.normal(size=n)
    df = pd.DataFrame({"y": 2.0 * z + rng.normal(size=n), "x": x, "z": z, "w": rng.normal(size=n)})
    decisions = [
        Decision(
            "controls",
            DecisionKind.CONTROLS,
            "Things to keep equal",
            (Option("z", "z", {"columns": ["z"]}), Option("zw", "z + w", {"columns": ["z", "w"]})),
        )
    ]
    specs = [Spec(0, {"controls": "z"}), Spec(1, {"controls": "zw"})]
    results = api.run_multiverse(df, "y", "x", "linear", decisions, specs)
    p = api.null_bootstrap_test(
        df, "y", "x", "linear", decisions, specs, results, n_draws=80, seed=1
    )
    assert p > 0.05


def test_bootstrap_logistic_and_poisson_run():
    df = api.simulate("real_effect", n=300, seed=7)
    df["passed"] = (df[Y] > df[Y].median()).astype(int)
    lam = np.exp(0.2 * df[X].fillna(df[X].mean()) - 1)
    df["coffee"] = np.random.default_rng(1).poisson(lam).astype(int)
    for fam, y in (("logistic", "passed"), ("poisson", "coffee")):
        decisions = api.suggest_decisions(api.profile_data(df), y, X, df)
        specs = api.build_specs(decisions, max_specs=6, seed=1)
        results = api.run_multiverse(df, y, X, fam, decisions, specs)
        p = api.permutation_test(df, y, X, fam, decisions, specs, results, n_permutations=8, seed=1)
        assert 0 < p <= 1


def test_bootstrap_cancel_stops_within_a_draw(real_run, monkeypatch):
    df, decisions, few, obs = _few(real_run)
    cancel = threading.Event()
    calls = []
    real_draw = inference._NullAnalysis.draw

    def counting(self, *args, **kwargs):
        calls.append(1)
        if len(calls) == 3:
            cancel.set()
        return real_draw(self, *args, **kwargs)

    monkeypatch.setattr(inference._NullAnalysis, "draw", counting)
    with pytest.raises(Cancelled):
        api.null_bootstrap_test(df, Y, X, "linear", decisions, few, obs, n_draws=5, cancel=cancel)
    assert len(calls) == 3


def test_bad_arguments(real_run):
    df, decisions, few, obs = _few(real_run)
    with pytest.raises(ValueError):
        api.permutation_test(df, Y, X, "linear", decisions, few, obs, method="coin")
    with pytest.raises(ValueError):
        api.null_bootstrap_test(df, Y, X, "linear", decisions, few, obs, n_draws=0)


# ------------------------------------------------------------------- repeated analyses
def _repeat_setup():
    """Two orders of the same controls, and a subset that keeps everyone."""
    df = api.simulate("real_effect", n=200, seed=4)
    df["cohort"] = "2026"  # one value: 'only 2026' keeps every row
    decisions = [
        Decision(
            "controls",
            DecisionKind.CONTROLS,
            "Things to keep equal",
            (
                Option("ab", "study_hours + has_job", {"columns": ["study_hours", "has_job"]}),
                Option("ba", "has_job + study_hours", {"columns": ["has_job", "study_hours"]}),
                Option("a", "study_hours", {"columns": ["study_hours"]}),
            ),
        ),
        Decision(
            "who",
            DecisionKind.SUBSET,
            "Who to include",
            (
                Option("all", "Everyone", {}),
                Option("c", "Only 2026", {"column": "cohort", "value": "2026"}),
            ),
        ),
    ]
    specs = api.build_specs(decisions, seed=1)
    return df, decisions, specs


def test_runner_marks_repeats_and_counts_them_once():
    df, decisions, specs = _repeat_setup()
    results = api.run_multiverse(df, Y, X, "linear", decisions, specs)
    assert len(results) == 6
    keys = {r.analysis_key for r in results}
    assert len(keys) == 2  # {ab, ba} x {all, c} are one analysis; {a} x {all, c} another
    firsts = [r for r in results if r.repeat_of is None]
    assert len(firsts) == 2 and all(r.counted for r in firsts)
    repeats = [r for r in results if r.repeat_of is not None]
    for r in repeats:
        twin = next(f for f in firsts if f.spec_id == r.repeat_of)
        assert r.analysis_key == twin.analysis_key and r.estimate == pytest.approx(twin.estimate)
    v = api.summarize(results)
    assert v.n_valid == 2 and v.n_repeats == 4
    assert "counted once" in v.explanation


def test_repeat_points_at_the_fair_copy():
    df, decisions, specs = _repeat_setup()
    results = api.run_multiverse(df, Y, X, "linear", decisions, specs)
    unfair = api.assess_controls({"cohort": GuardrailAnswers(False, True, True)})  # collider
    marked = api.mark_validity(results, decisions, unfair)
    for r in marked:
        if r.repeat_of is not None:
            kept = next(k for k in marked if k.spec_id == r.repeat_of)
            assert kept.valid  # the subset-on-collider copies are not the kept ones
    assert all(r.counted == (r.valid and r.repeat_of is None) for r in marked)


def test_repeats_are_left_out_of_checks_and_saved():
    df, decisions, specs = _repeat_setup()
    results = api.run_multiverse(df, Y, X, "linear", decisions, specs)
    imp = api.decision_importance(results, decisions)
    assert set(imp) <= {d.id for d in decisions}
    p = api.null_bootstrap_test(df, Y, X, "linear", decisions, specs, results, n_draws=5, seed=1)
    assert 0 < p <= 1
    r = next(r for r in results if r.repeat_of is not None)
    assert result_from_dict(result_to_dict(r)) == r
    old = result_to_dict(r)
    del old["analysis_key"], old["repeat_of"]  # saved by v1.0
    assert result_from_dict(old).repeat_of is None
    assert api.mark_repeats([replace(x, repeat_of=None) for x in results]) == results


def test_different_rows_are_different_analyses(real_run):
    _, _, _, results = real_run
    ok = [r for r in results if r.ok]
    assert all(r.analysis_key for r in ok)
    by_n = {}
    for r in ok:
        by_n.setdefault(r.analysis_key, set()).add(r.n_obs)
    assert all(len(ns) == 1 for ns in by_n.values())
