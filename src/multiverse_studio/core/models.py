"""Apply one universe's choices to the data and fit the model. Owner: A (Core).

Processing order inside a universe is fixed (docs/decisions.md, D-4):
subset -> missing values -> outliers -> transforms -> fit. A column the effect may
depend on (D-20) is coded right after the subset, so rows it leaves out count as missing.
"""

from __future__ import annotations

import hashlib
import warnings
from collections.abc import Sequence

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .types import Decision, DecisionKind, ModelFamily, Option, Spec, SpecResult

MIN_ROWS = 10


class DataPrepError(ValueError):
    """A universe cannot be analysed (plain-language message)."""


def _picked(decisions: Sequence[Decision], spec: Spec) -> list[tuple[Decision, Option]]:
    return [(d, d.option(spec.choices[d.id])) for d in decisions if d.id in spec.choices]


def _as_numeric(series: pd.Series) -> pd.Series:
    """Numbers stay numbers; two-valued labels (yes/no) become 0/1 (sorted order)."""
    if pd.api.types.is_bool_dtype(series):
        return series.astype(float)
    if pd.api.types.is_numeric_dtype(series):
        return series.astype(float)
    levels = sorted(series.dropna().astype(str).unique())
    if len(levels) == 2:
        return series.map(lambda v: np.nan if pd.isna(v) else float(str(v) == levels[1]))
    raise DataPrepError(f"'{series.name}' is not numeric and has {len(levels)} levels.")


def moderator_of(decisions: Sequence[Decision], spec: Spec) -> Option | None:
    """The chosen "does the effect depend on ..." option of a universe, if any (D-20)."""
    return next(
        (o for d, o in _picked(decisions, spec) if d.kind is DecisionKind.INTERACTION), None
    )


def tested_column(x: str, decisions: Sequence[Decision], spec: Spec) -> str:
    """The design column whose coefficient is the result: X, or X times the moderator."""
    m = moderator_of(decisions, spec)
    return f"{x}:{m.params['column']}" if m else x


def as_words(series: pd.Series) -> pd.Series:
    """Values as the words a level choice compares; a whole number loses its ".0"."""
    words = series.astype(str)
    return words.str.removesuffix(".0") if pd.api.types.is_float_dtype(series) else words


def prepare_data(
    df: pd.DataFrame, y: str, x: str, decisions: Sequence[Decision], spec: Spec
) -> tuple[pd.DataFrame, list[str]]:
    """Apply subset -> missing -> outliers -> transforms and return (data, controls)."""
    picked = _picked(decisions, spec)
    controls: list[str] = []
    for d, o in picked:
        if d.kind is DecisionKind.CONTROLS:
            controls = list(o.params.get("columns", []))
    moderator = moderator_of(decisions, spec)
    z = moderator.params["column"] if moderator else None
    used = list(dict.fromkeys([y, x, *controls, *([z] if z else [])]))
    missing_cols = [c for c in used if c not in df.columns]
    if missing_cols:
        raise DataPrepError(f"Column(s) not found: {', '.join(missing_cols)}.")
    data = df.loc[:, list(dict.fromkeys([*used, *df.columns]))]

    # 1. subset
    for d, o in picked:
        if d.kind is DecisionKind.SUBSET and o.params.get("column") is not None:
            col = o.params["column"]
            data = data[data[col].astype(str) == str(o.params["value"])]
    data = data.loc[:, used].copy()
    if moderator is not None:
        p = moderator.params
        if "value" in p:  # 1 for the chosen word, 0 for the other, left out otherwise
            words = as_words(data[z])
            data[z] = np.where(words == p["value"], 1.0, np.where(words == p["other"], 0.0, np.nan))
        else:
            data[z] = _as_numeric(data[z])

    # 2. missing values
    method = "drop"
    for d, o in picked:
        if d.kind is DecisionKind.MISSING:
            method = o.params.get("method", "drop")
    if method == "mean":
        for col in [x, *controls]:
            if pd.api.types.is_numeric_dtype(data[col]):
                data[col] = data[col].fillna(data[col].mean())
    data = data.dropna(subset=used)

    # 3. outliers (thresholds computed on the subset, D-4)
    for d, o in picked:
        if d.kind is not DecisionKind.OUTLIERS or o.params.get("rule", "none") == "none":
            continue
        keep = pd.Series(True, index=data.index)
        k = float(o.params.get("k", 3.0))
        for col in o.params.get("columns", []):
            if col not in data or not pd.api.types.is_numeric_dtype(data[col]):
                continue
            v = data[col].astype(float)
            if o.params["rule"] == "sd":
                sd = v.std(ddof=1)
                if sd > 0:
                    keep &= ((v - v.mean()) / sd).abs() <= k
            elif o.params["rule"] == "iqr":
                q1, q3 = v.quantile(0.25), v.quantile(0.75)
                iqr = q3 - q1
                keep &= (v >= q1 - k * iqr) & (v <= q3 + k * iqr)
        data = data[keep]

    # 4. transforms
    for d, o in picked:
        if d.kind is not DecisionKind.TRANSFORM:
            continue
        col, fn = o.params.get("column"), o.params.get("fn", "raw")
        if fn == "log":
            if (data[col] <= 0).any():
                raise DataPrepError(f"Can't take the log of {col}: it has zero or negative values.")
            data[col] = np.log(data[col].astype(float))
        elif fn == "z":
            sd = data[col].std(ddof=1)
            data[col] = (data[col] - data[col].mean()) / sd if sd > 0 else 0.0
        elif fn == "is":
            words = as_words(data[col])
            unknown = sorted(set(words) - {o.params["value"], o.params["other"]})
            if unknown:
                raise DataPrepError(
                    f"{col} now holds '{unknown[0]}', which was not there when you chose what "
                    "counts as 1."
                )
            data[col] = (words == o.params["value"]).astype(float)

    if z is not None:
        if data[z].nunique() < 2:
            raise DataPrepError(
                f"'{z}' has only one value in these rows, so the effect cannot differ with it."
            )
        data[tested_column(x, decisions, spec)] = _as_numeric(data[x]) * data[z]
        controls = [*controls, z, tested_column(x, decisions, spec)]
    return data, controls


def _design(
    data: pd.DataFrame, y: str, x: str, controls: list[str]
) -> tuple[pd.Series, pd.DataFrame]:
    endog = _as_numeric(data[y])
    cols: dict[str, pd.Series] = {x: _as_numeric(data[x])}
    exog = pd.DataFrame(cols, index=data.index)
    for c in controls:
        s = data[c]
        if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s):
            exog[c] = s.astype(float)
        elif s.dropna().nunique() == 2:
            exog[c] = _as_numeric(s)
        else:
            dummies = pd.get_dummies(s.astype(str), prefix=c, drop_first=True, dtype=float)
            exog = pd.concat([exog, dummies], axis=1)
    # A control with one value in these rows (it is also the subgroup, say) is already
    # equal for everyone; as a column it only duplicates the intercept and makes
    # logistic fits fail with a singular matrix (bug 9).
    constant = [c for c in exog.columns if c != x and exog[c].nunique(dropna=True) < 2]
    exog = exog.drop(columns=constant)
    exog = sm.add_constant(exog, has_constant="add")
    return endog, exog


def analysis_key(family: str, endog: pd.Series, exog: pd.DataFrame) -> str:
    """Fingerprint of the analysis that is actually fitted (D-18).

    Covers the model, the rows used (their positions), the outcome values and the
    design columns (sorted by name, so the order of controls does not matter). Two
    universes reached by different choices but fitting the same model to the same
    numbers get the same key.
    """
    h = hashlib.sha256(family.encode())
    h.update(np.asarray(endog.index).astype(str).astype("U").tobytes())
    h.update(np.ascontiguousarray(endog.to_numpy(dtype=float)).tobytes())
    for col in sorted(exog.columns, key=str):
        h.update(str(col).encode())
        h.update(np.ascontiguousarray(exog[col].to_numpy(dtype=float)).tobytes())
    return h.hexdigest()[:16]


def fit_negbin(endog: pd.Series, exog: pd.DataFrame, x: str):
    """Negative binomial regression by maximum likelihood (the overdispersion is estimated).

    The other columns are standardised first and the Poisson fit supplies the start
    values: raw columns on very different scales (a damage in dollars next to a
    pressure in millibars) stall the optimiser. The coefficient of ``x`` is not
    affected, because ``x`` itself is left as it is. Raises ``ValueError`` when no
    optimiser converges.
    """
    scaled = exog.copy()
    for col in scaled.columns:
        if col not in ("const", x) and scaled[col].std() > 0:
            scaled[col] = (scaled[col] - scaled[col].mean()) / scaled[col].std()
    start = sm.GLM(endog, scaled, family=sm.families.Poisson()).fit().params.to_numpy()
    start = np.append(start, 1.0)
    for method in ("newton", "nm", "bfgs"):
        try:
            res = sm.NegativeBinomial(endog, scaled).fit(
                start_params=start, disp=0, maxiter=2000, method=method
            )
        except Exception:  # singular Hessian and the like: try the next optimiser
            continue
        if res.mle_retvals["converged"] and np.isfinite(res.bse[x]):
            return res
    raise ValueError("the negative binomial model did not converge")


def _error(spec: Spec, n: int, msg: str) -> SpecResult:
    return SpecResult(spec.id, dict(spec.choices), None, None, None, None, None, n, error=msg)


def _zero_group(data: pd.DataFrame, counts: pd.Series, columns: list[str]) -> str | None:
    """A yes/no or word column with a group whose counts are all zero, if there is one.

    A count model has no finite estimate then, although the optimiser reports success.
    """
    # shortcut: looks at one column at a time, so zeros caused only by several columns
    # together or by a cut in a number go unnoticed; test the fitted values if that matters
    for col in columns:
        s = data[col]
        if s.nunique() == 2 or not pd.api.types.is_numeric_dtype(s):
            if (counts.groupby(s).sum() == 0).any():
                return col
    return None


def fit_one(
    df: pd.DataFrame,
    y: str,
    x: str,
    family: ModelFamily,
    decisions: Sequence[Decision],
    spec: Spec,
    alpha: float = 0.05,
) -> SpecResult:
    """Fit one universe with statsmodels and return the coefficient of X (or, with a
    moderator, of X times the moderator: how much the effect changes, D-20).

    linear -> OLS, logistic -> Logit, poisson -> Poisson GLM, negbin -> negative binomial
    (overdispersed counts). Categorical
    controls are dummy-coded. Never raises for data problems: returns a
    SpecResult with ``error`` set instead.
    """
    try:
        data, controls = prepare_data(df, y, x, decisions, spec)
        n = len(data)
        endog, exog = _design(data, y, x, controls)
    except DataPrepError as exc:
        return _error(spec, 0, str(exc))

    if n < max(MIN_ROWS, exog.shape[1] + 2):
        return _error(spec, n, f"Only {n} rows left after these choices - too few to fit.")
    if exog[x].nunique() < 2:
        return _error(spec, n, f"'{x}' has only one value in these rows.")
    if family == "logistic" and endog.nunique() < 2:
        return _error(spec, n, f"'{y}' has only one value in these rows.")
    if family in ("poisson", "negbin") and (col := _zero_group(data, endog, [x, *controls])):
        why = f"Every row in one group of '{col}' has a count of 0, "
        return _error(spec, n, why + "so no effect can be estimated.")

    target = tested_column(x, decisions, spec)
    unit = 1.0  # what one unit of the fitted factor column is, in units of X
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if family == "linear":
                res = sm.OLS(endog, exog).fit()
            elif family == "logistic":
                res = sm.Logit(endog, exog).fit(disp=0, maxiter=200)
                if not res.mle_retvals["converged"]:
                    # very large or small values can stall the optimiser, so try the same
                    # model on standardised columns before calling it unfittable
                    spread = exog.std()
                    centre = exog.mean().where(spread > 0, 0.0)
                    spread = spread.where(spread > 0, 1.0)
                    res = sm.Logit(endog, (exog - centre) / spread).fit(disp=0, maxiter=200)
                    unit = float(spread[target])
            elif family == "poisson":
                res = sm.GLM(endog, exog, family=sm.families.Poisson()).fit()
            elif family == "negbin":
                res = fit_negbin(endog, exog, target)
            else:
                return _error(spec, n, f"Unknown model family '{family}'.")
        if family == "logistic" and not res.mle_retvals["converged"]:
            return _error(
                spec,
                n,
                "The model did not converge. A group may always give the same answer, so "
                "no sensible effect exists.",
            )
        est = float(res.params[target]) / unit
        se = float(res.bse[target]) / unit
        p = float(res.pvalues[target])
        lo, hi = (float(v) / unit for v in res.conf_int(alpha=alpha).loc[target])
    except Exception as exc:  # statsmodels raises many types (separation, singular matrix...)
        return _error(spec, n, f"The model could not be fitted: {exc}")

    if not all(np.isfinite(v) for v in (est, se, p)):
        return _error(spec, n, "The model did not converge (non-finite estimate).")
    key = analysis_key(family, endog, exog)
    return SpecResult(spec.id, dict(spec.choices), est, se, p, lo, hi, n, analysis_key=key)
