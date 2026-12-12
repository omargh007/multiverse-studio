"""Robustness verdict and the luck check. Owner: A (Core).

Implements the descriptive and inferential steps of specification curve
analysis (Simonsohn, Simmons & Nelson, 2020, Nature Human Behaviour 4:1208).
The label rule is fixed in docs/decisions.md, D-2.

The luck check asks how often data in which the factor has no effect would give
at least as many significant analyses as the real data. Since v1.1 it uses the
bootstrap under the null that Simonsohn et al. propose for observational data
(docs/decisions.md, D-17): for each analysis the estimated effect is removed from
the outcome, rows are resampled, and every analysis is fitted again. Shuffling
the factor (the v1.0 method) is still available as ``method="shuffle"``; it is
only exact when the factor was randomly assigned, because shuffling also breaks
the factor's link with the variables kept equal.
"""

from __future__ import annotations

import threading
import warnings
from collections.abc import Sequence
from dataclasses import replace

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from .models import DataPrepError, _design, fit_negbin, fit_one, prepare_data, tested_column
from .runner import Cancelled, ProgressFn
from .scale import comparable, mixes_scales
from .seed import rng_for
from .types import Decision, ModelFamily, Spec, SpecResult, Verdict

SAME_SIGN_THRESHOLD = 0.90
PERMUTATION_ALPHA = 0.05
FALLBACK_SIGNIFICANT_SHARE = 0.50


def _usable(results: Sequence[SpecResult]) -> list[SpecResult]:
    """Fitted, fair analyses, each distinct analysis once (D-18)."""
    return [r for r in results if r.counted]


def _direction(estimates: np.ndarray) -> float:
    med = float(np.median(estimates))
    return 1.0 if med >= 0 else -1.0


def count_significant(results: Sequence[SpecResult], alpha: float) -> tuple[int, float]:
    """(number of usable universes significant in the median's direction, direction)."""
    usable = _usable(results)
    if not usable:
        return 0, 1.0
    est = np.array([r.estimate for r in usable], dtype=float)
    p = np.array([r.p_value for r in usable], dtype=float)
    direction = _direction(est)
    return int(np.sum((p < alpha) & (np.sign(est) == direction))), direction


def summarize(
    results: Sequence[SpecResult], alpha: float = 0.05, permutation_p: float | None = None
) -> Verdict:
    """Descriptive summary over valid, fitted universes plus the D-2 label."""
    usable = _usable(results)
    if not usable:
        raise ValueError(
            "None of the analyses could be used. Check the error column of the results "
            "(for example, too few rows after filtering)."
        )
    est = np.array([r.estimate for r in usable], dtype=float)
    p = np.array([r.p_value for r in usable], dtype=float)
    direction = _direction(est)
    n_valid = len(usable)
    same = float(np.mean(np.sign(est) == direction))
    sig = float(np.mean((p < alpha) & (np.sign(est) == direction)))
    # sizes only compare within one scale (D-14): the median uses the original scale
    median = float(np.median([r.estimate for r in comparable(usable)]))

    if permutation_p is not None:
        passes = permutation_p < PERMUTATION_ALPHA
    else:
        passes = sig >= FALLBACK_SIGNIFICANT_SHARE
    if not passes:
        label = "fragile"
    elif same >= SAME_SIGN_THRESHOLD:
        label = "consistent"
    else:
        label = "mixed"

    word = "positive" if direction > 0 else "negative"
    n_sig = int(round(sig * n_valid))
    parts = [
        f"{n_sig} of {n_valid} analyses ({sig:.0%}) find a significant {word} effect "
        f"(median {median:+.3g}); {same:.0%} point in the same direction."
    ]
    n_repeats = sum(r.ok and r.valid and r.repeat_of is not None for r in results)
    if n_repeats:
        parts.append(
            f"{n_repeats} further {'analysis' if n_repeats == 1 else 'analyses'} reached the "
            "same rows and model through other choices and "
            f"{'was' if n_repeats == 1 else 'were'} counted once."
        )
    if mixes_scales(usable):
        parts.append(
            f"The median uses the {len(comparable(usable))} analyses on the original scale; "
            "log-scale effects are in other units."
        )
    if permutation_p is not None:
        luck = (
            "is unlikely to arise by chance"
            if permutation_p < PERMUTATION_ALPHA
            else "could arise by chance"
        )
        parts.append(f"A pattern this strong {luck} (p = {permutation_p:.3f}).")
    else:
        parts.append("The luck check was not run.")
    parts.append(
        {
            "consistent": "The result is consistent across reasonable analyses.",
            "mixed": "The result depends on the analysis choices.",
            "fragile": "The result is fragile: it does not hold up across reasonable analyses.",
        }[label]
    )
    return Verdict(
        n_specs=len(results),
        n_ok=sum(r.ok for r in results),
        n_valid=n_valid,
        median_estimate=median,
        share_same_sign=same,
        share_significant=sig,
        alpha=alpha,
        permutation_p=permutation_p,
        label=label,
        explanation=" ".join(parts),
        n_repeats=n_repeats,
    )


def summarize_without_guardrails(results: Sequence[SpecResult], alpha: float = 0.05) -> Verdict:
    """The verdict as if no analysis had been left out as unfair.

    Used for the "before and after" view: it shows what the fairness check
    changed. The luck check is not repeated for it.
    """
    return summarize([replace(r, valid=True) for r in results], alpha=alpha)


def permutation_test(
    df: pd.DataFrame,
    y: str,
    x: str,
    family: ModelFamily,
    decisions: Sequence[Decision],
    specs: Sequence[Spec],
    observed: Sequence[SpecResult],
    *,
    n_permutations: int = 500,
    alpha: float = 0.05,
    seed: int = 0,
    progress: ProgressFn | None = None,
    cancel: threading.Event | None = None,
    method: str = "null_bootstrap",
) -> float:
    """The luck check: a p-value for the whole multiverse (Simonsohn et al., 2020).

    ``n_permutations`` is the number of draws (the name is kept for saved analyses).
    The p-value is the share of draws whose count of significant same-direction
    analyses is >= the observed count, as ``(1 + k) / (1 + n)`` in (0, 1].

    ``method="null_bootstrap"`` (default, D-17): the bootstrap under the null.
    ``method="shuffle"``: shuffle X, as in v1.0; exact only for randomised X.
    Raises :class:`Cancelled` if ``cancel`` is set.
    """
    if n_permutations < 1:
        raise ValueError("n_permutations must be at least 1.")
    if method == "null_bootstrap":
        return null_bootstrap_test(
            df,
            y,
            x,
            family,
            decisions,
            specs,
            observed,
            n_draws=n_permutations,
            alpha=alpha,
            seed=seed,
            progress=progress,
            cancel=cancel,
        )
    if method != "shuffle":
        raise ValueError(f"Unknown luck-check method '{method}'.")
    usable_ids = {r.spec_id for r in _usable(observed)}
    run_specs = [s for s in specs if s.id in usable_ids]
    observed_count, _ = count_significant(observed, alpha)
    rng = rng_for(seed, "permutation")
    x_values = df[x].to_numpy()
    exceed = 0
    for i in range(1, n_permutations + 1):
        if cancel is not None and cancel.is_set():
            raise Cancelled("Permutation test cancelled.")
        shuffled = df.copy()
        shuffled[x] = rng.permutation(x_values)
        perm = []
        for s in run_specs:
            # one shuffle refits every analysis (seconds), so Cancel is checked per fit (bug 10)
            if cancel is not None and cancel.is_set():
                raise Cancelled("Permutation test cancelled.")
            perm.append(fit_one(shuffled, y, x, family, decisions, s, alpha=alpha))
        count, _ = count_significant(perm, alpha)
        exceed += count >= observed_count
        if progress is not None:
            progress(i, n_permutations)
    return (1 + exceed) / (1 + n_permutations)


# ------------------------------------------------------------ bootstrap under the null
def _standardised(exog: np.ndarray, col: int) -> np.ndarray:
    """Columns other than the constant and column ``col`` rescaled to mean 0, SD 1."""
    out = exog.copy()
    for j in range(out.shape[1]):
        sd = out[:, j].std()
        if j != col and sd > 0:
            out[:, j] = (out[:, j] - out[:, j].mean()) / sd
    return out


def _count_in_direction(est: np.ndarray, p: np.ndarray, alpha: float) -> int:
    """Significant results in the direction of their median (as count_significant)."""
    ok = np.isfinite(est) & np.isfinite(p)
    if not ok.any():
        return 0
    direction = _direction(est[ok])
    return int(np.sum((p[ok] < alpha) & (np.sign(est[ok]) == direction)))


def _ols_x(endog: np.ndarray, exog: np.ndarray, col: int) -> tuple[float, float]:
    """(coefficient, two-sided p-value) of one column in an OLS fit.

    Same numbers as ``statsmodels.OLS`` (both use the pseudo-inverse), about ten
    times faster, which matters when every analysis is refitted hundreds of times.
    """
    n = len(endog)
    beta, _, rank, _ = np.linalg.lstsq(exog, endog, rcond=None)
    dof = n - rank
    if dof <= 0:
        return np.nan, np.nan
    resid = endog - exog @ beta
    sigma2 = float(resid @ resid) / dof
    cov = sigma2 * np.linalg.pinv(exog.T @ exog)
    se = float(np.sqrt(cov[col, col])) if cov[col, col] > 0 else np.nan
    if not np.isfinite(se) or se == 0:
        return float(beta[col]), np.nan
    t = float(beta[col]) / se
    return float(beta[col]), float(2 * stats.t.sf(abs(t), dof))


class _NullAnalysis:
    """One distinct analysis, prepared once, with the effect of X removed."""

    def __init__(
        self,
        df: pd.DataFrame,
        y: str,
        x: str,
        family: ModelFamily,
        decisions: Sequence[Decision],
        spec: Spec,
        estimate: float,
    ) -> None:
        data, controls = prepare_data(df, y, x, decisions, spec)
        endog, exog = _design(data, y, x, controls)
        self.family = family
        self.rows = data.index.to_numpy()  # positions in the reset data frame
        self.exog = exog.to_numpy(dtype=float)
        target = tested_column(x, decisions, spec)  # with a moderator, the null removes
        self.col = list(exog.columns).index(target)  # only the interaction (D-20)
        x_values = self.exog[:, self.col]
        if family == "linear":
            # Simonsohn et al. (2020): y* = y - b x has the same residual structure
            # as the real outcome but no effect of X in this analysis
            self.null_y = endog.to_numpy(dtype=float) - estimate * x_values
            self.null_mean = None
        else:
            # no y - b x for 0/1 or counts: fit the model without X and draw new
            # outcomes from it (a parametric bootstrap under the same null)
            without_x = np.delete(self.exog, self.col, axis=1)
            self.alpha = 0.0
            if family == "negbin":
                # overdispersed counts: the null model is a negative binomial without X.
                # Its overdispersion is estimated once and kept fixed in the draws, which
                # keeps each refit fast; columns other than X are standardised
                self.exog = _standardised(self.exog, self.col)
                without_x = np.delete(self.exog, self.col, axis=1)
                names = [c for c in exog.columns if c != target]
                frame = pd.DataFrame(without_x, columns=names)
                null = fit_negbin(pd.Series(endog.to_numpy(dtype=float)), frame, "const")
                self.alpha = float(null.params["alpha"])
                self.null_y = None
                self.null_mean = np.asarray(null.predict(), dtype=float)
            else:
                fam = sm.families.Binomial() if family == "logistic" else sm.families.Poisson()
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    fit = sm.GLM(endog.to_numpy(dtype=float), without_x, family=fam).fit()
                self.null_y = None
                self.null_mean = np.asarray(fit.fittedvalues, dtype=float)

    def draw(
        self, counts: np.ndarray, rng: np.random.Generator, alpha: float
    ) -> tuple[float, float]:
        """Fit this analysis on one bootstrap sample. ``counts[i]``: times row i was drawn."""
        take = np.repeat(np.arange(len(self.rows)), counts[self.rows])
        if len(take) < max(10, self.exog.shape[1] + 2):
            return np.nan, np.nan
        exog = self.exog[take]
        if np.ptp(exog[:, self.col]) == 0:
            return np.nan, np.nan
        if self.family == "linear":
            return _ols_x(self.null_y[take], exog, self.col)
        mean = self.null_mean[take]
        if self.family == "logistic":
            endog = (rng.random(len(take)) < mean).astype(float)
            if np.ptp(endog) == 0:
                return np.nan, np.nan
            fam = sm.families.Binomial()
        elif self.family == "negbin":
            endog = rng.negative_binomial(1 / self.alpha, 1 / (1 + self.alpha * mean)).astype(float)
            fam = sm.families.NegativeBinomial(alpha=self.alpha)
        else:
            endog = rng.poisson(mean).astype(float)
            fam = sm.families.Poisson()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                res = sm.GLM(endog, exog, family=fam).fit()
            est, p = float(res.params[self.col]), float(res.pvalues[self.col])
        except Exception:  # separation or a singular sample: counts as not significant
            return np.nan, np.nan
        return (est, p) if np.isfinite(est) and np.isfinite(p) else (np.nan, np.nan)


def null_bootstrap_test(
    df: pd.DataFrame,
    y: str,
    x: str,
    family: ModelFamily,
    decisions: Sequence[Decision],
    specs: Sequence[Spec],
    observed: Sequence[SpecResult],
    *,
    n_draws: int = 500,
    alpha: float = 0.05,
    seed: int = 0,
    progress: ProgressFn | None = None,
    cancel: threading.Event | None = None,
) -> float:
    """Bootstrap under the null (Simonsohn, Simmons & Nelson, 2020; D-17).

    For every fitted, fair, distinct analysis the null is imposed on its own data
    (linear: y* = y - b x; logistic and Poisson: outcomes drawn from the model
    without X). Each draw resamples the rows of the data set with replacement, the
    same rows for every analysis, refits all analyses and counts those significant
    in the direction of their median. Uses ``rng_for(seed, "null_bootstrap")``.

    The processing steps (outliers, transforms) are applied once to the real data,
    not again inside each bootstrap sample.
    """
    if n_draws < 1:
        raise ValueError("n_draws must be at least 1.")
    usable = _usable(observed)
    observed_count, _ = count_significant(observed, alpha)
    by_id = {s.id: s for s in specs}
    base = df.reset_index(drop=True)
    analyses = []
    for r in usable:
        try:
            analyses.append(
                _NullAnalysis(base, y, x, family, decisions, by_id[r.spec_id], r.estimate)
            )
        except (DataPrepError, KeyError, ValueError, np.linalg.LinAlgError):
            continue  # cannot be prepared again: leave it out of the draws
    rng = rng_for(seed, "null_bootstrap")
    n = len(base)
    exceed = 0
    for i in range(1, n_draws + 1):
        if cancel is not None and cancel.is_set():
            raise Cancelled("Luck check cancelled.")
        counts = np.bincount(rng.integers(0, n, n), minlength=n)
        est = np.empty(len(analyses))
        p = np.empty(len(analyses))
        for j, a in enumerate(analyses):
            if cancel is not None and cancel.is_set():
                raise Cancelled("Luck check cancelled.")
            est[j], p[j] = a.draw(counts, rng, alpha)
        exceed += _count_in_direction(est, p, alpha) >= observed_count
        if progress is not None:
            progress(i, n_draws)
    return (1 + exceed) / (1 + n_draws)
