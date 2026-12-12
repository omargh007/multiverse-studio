"""Negative binomial regression for counts that vary more than Poisson allows."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from multiverse_studio.core import api
from multiverse_studio.core.models import fit_negbin, fit_one
from multiverse_studio.core.types import Spec


def _counts(effect: float, n: int = 400, seed: int = 0) -> pd.DataFrame:
    """Overdispersed counts: a gamma-mixed Poisson, so the variance is far above the mean."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    mean = np.exp(1.0 + effect * x) * rng.gamma(shape=1.0, scale=1.0, size=n)
    return pd.DataFrame({"y": rng.poisson(mean), "x": x})


def test_negbin_recovers_the_effect_and_is_more_cautious_than_poisson():
    df = _counts(0.4)
    nb = fit_one(df, "y", "x", "negbin", [], Spec(0, {}))
    po = fit_one(df, "y", "x", "poisson", [], Spec(0, {}))
    assert nb.ok and nb.estimate == pytest.approx(0.4, abs=0.2)
    # Poisson treats the extra variation as information: its interval is too narrow
    assert nb.std_error > po.std_error


def test_negbin_with_no_effect_is_rarely_significant_where_poisson_often_is():
    nb_hits = po_hits = 0
    for seed in range(40):
        df = _counts(0.0, n=200, seed=seed)
        nb_hits += fit_one(df, "y", "x", "negbin", [], Spec(0, {})).p_value < 0.05
        po_hits += fit_one(df, "y", "x", "poisson", [], Spec(0, {})).p_value < 0.05
    assert po_hits >= 3 * max(nb_hits, 1)
    assert nb_hits <= 8


def test_negbin_converges_when_controls_are_on_very_different_scales():
    df = _counts(0.2, seed=3)
    rng = np.random.default_rng(5)
    df["dollars"] = rng.lognormal(mean=12, sigma=1, size=len(df))
    df["millibars"] = rng.normal(950, 20, size=len(df))
    exog = pd.DataFrame(
        {"const": 1.0, "x": df["x"], "dollars": df["dollars"], "millibars": df["millibars"]}
    )
    res = fit_negbin(df["y"], exog, "x")
    assert np.isfinite(res.params["x"]) and np.isfinite(res.bse["x"])


def test_negbin_says_so_when_a_group_has_only_zeros():
    df = _counts(0.2)
    df["g"] = np.where(np.arange(len(df)) % 2 == 0, "a", "b")
    df.loc[df.g == "b", "y"] = 0
    r = fit_one(df, "y", "g", "negbin", [], Spec(0, {}))
    assert not r.ok and "count of 0" in r.error


def _luck(effect: float, seed: int, draws: int = 40) -> float:
    df = _counts(effect, n=300, seed=seed)
    decisions = api.suggest_decisions(api.profile_data(df), "y", "x", df)
    specs = api.build_specs(decisions, seed=1)
    results = api.run_multiverse(df, "y", "x", "negbin", decisions, specs)
    p = api.permutation_test(
        df, "y", "x", "negbin", decisions, specs, results, n_permutations=draws, seed=1
    )
    assert api.summarize(results, permutation_p=p).label in {"consistent", "mixed", "fragile"}
    return p


def test_luck_check_for_negbin_separates_a_real_effect_from_none():
    assert _luck(0.8, seed=11) < 0.05
    # a single data set without an effect can pass by chance about one time in twenty
    no_effect = [_luck(0.0, seed=s) for s in range(20, 25)]
    assert sum(p < 0.05 for p in no_effect) <= 2
