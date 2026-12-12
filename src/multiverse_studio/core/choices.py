"""Suggest defensible analytic choices from the data. Owner: A (Core).

Suggestions are rule-based (no AI), so they are explainable and testable.
The GUI shows them as ticked options; the user has the final say and can
untick options or remove whole decisions.
"""

from __future__ import annotations

import re

import pandas as pd

from .models import as_words
from .types import ColumnInfo, ColumnKind, DataProfile, Decision, DecisionKind, Option

MAX_CONTROLS = 4
MAX_SUBSET_DECISIONS = 2
MIN_SUBSET_ROWS = 30
SKEW_THRESHOLD = 1.0

PREDICTOR_KINDS = (ColumnKind.NUMERIC, ColumnKind.COUNT, ColumnKind.BINARY)
CONTROL_KINDS = (ColumnKind.NUMERIC, ColumnKind.COUNT, ColumnKind.BINARY, ColumnKind.CATEGORICAL)
CONTINUOUS = (ColumnKind.NUMERIC, ColumnKind.COUNT)


def validate_question(profile: DataProfile, y: str, x: str) -> None:
    """Raise ValueError (plain language) if X -> Y is not a question we can model."""
    if y == x:
        raise ValueError("The outcome and the factor must be different columns.")
    for col in (y, x):
        if col not in profile.names:
            raise ValueError(f"Column '{col}' is not in the data.")
    if profile.column(x).kind not in PREDICTOR_KINDS:
        raise ValueError(
            f"'{x}' must be a number or a yes/no column to be used as the factor "
            f"(it looks like {profile.column(x).kind.value})."
        )


def _outliers(profile: DataProfile, y: str, x: str) -> Decision | None:
    cols = [
        c
        for c in (x, y)
        if profile.column(c).kind in CONTINUOUS and profile.column(c).n_outliers_3sd > 0
    ]
    if not cols:
        return None
    names = " and ".join(cols)
    return Decision(
        id="outliers",
        kind=DecisionKind.OUTLIERS,
        label="Extreme values",
        explanation=f"A few unusual values in {names} can pull the result up or down.",
        options=(
            Option("none", "Keep all", {"rule": "none"}),
            Option("sd3", "Drop beyond 3 SD", {"rule": "sd", "k": 3.0, "columns": cols}),
            Option("iqr", "Drop beyond 1.5 IQR", {"rule": "iqr", "k": 1.5, "columns": cols}),
        ),
    )


# "id", "student_id", "StudentID", "row number", "case_no", "index" ...
# Also the row-name columns that other tools write: "rownames" (R datasets, Rdatasets),
# "row.names", "Unnamed: 0" (a pandas or Excel export with its index), "...1" (readr).
_ID_NAME = re.compile(
    r"(?i:^(id|ids|index|row|rownum|case|respondent)$)"
    r"|(?i:^(row[._ ]?names?|unnamed:?\s*\d+|\.\.\.\d+)$)"
    r"|(?i:[_\s.\-](id|no|nr|number|num|code|index)$)"
    r"|[a-z]ID$"  # StudentID (case-sensitive, so "paid" and "valid" don't match)
)


def looks_like_id(col: ColumnInfo, n_rows: int, df: pd.DataFrame | None = None) -> bool:
    """A label for each row (an ID), not a measurement: never a thing to keep equal.

    Every value must be different, and either the name says ID or the values are
    whole numbers counting up without gaps (a row number). A measured number such as
    income can also be all different, so uniqueness alone is not enough.
    """
    if n_rows < 3 or col.n_unique < n_rows - col.n_missing:
        return False
    if _ID_NAME.search(col.name.strip()):
        return True
    if df is None or col.name not in df or col.kind not in CONTINUOUS:
        return False
    values = pd.to_numeric(df[col.name], errors="coerce").dropna()
    if values.empty or not (values == values.round()).all():
        return False
    return bool(values.max() - values.min() + 1 == len(values))


def control_candidates(
    profile: DataProfile, y: str, x: str, df: pd.DataFrame | None = None
) -> list[str]:
    """Every column that could be kept equal, in file order (no cap).

    Numbers, yes/no and categories with at most 10 groups; never Y, X or a row label.
    The suggestion uses the first ``MAX_CONTROLS``; the user may pick others (bug 26).
    """
    return [
        c.name
        for c in profile.columns
        if c.name not in (x, y)
        and c.kind in CONTROL_KINDS
        and not (c.kind is ColumnKind.CATEGORICAL and c.n_unique > 10)
        and not looks_like_id(c, profile.n_rows, df)
    ]


def controls_decision(columns: list[str]) -> Decision | None:
    """Nested sets in the given order: nothing, +c1, +c1+c2, ... (None for no columns)."""
    if not columns:
        return None
    options = [Option("none", "Nothing", {"columns": []})]
    for i in range(1, len(columns) + 1):
        cols = list(columns[:i])
        options.append(Option(f"c{i}", " + ".join(cols), {"columns": cols}))
    return Decision(
        id="controls",
        kind=DecisionKind.CONTROLS,
        label="Things to keep equal",
        explanation=(
            "Compare cases that are alike in these ways, so another factor doesn't fake the effect."
        ),
        options=tuple(options),
    )


def _controls(
    profile: DataProfile,
    y: str,
    x: str,
    df: pd.DataFrame | None = None,
    columns: list[str] | None = None,
) -> tuple[Decision | None, list[str]]:
    allowed = control_candidates(profile, y, x, df)
    if columns is None:
        candidates = allowed[:MAX_CONTROLS]
    else:
        unknown = [c for c in columns if c not in allowed]
        if unknown:
            raise ValueError(
                f"{', '.join(unknown)} can't be kept equal: it is the outcome, the factor, a row "
                "label, text, a date or a category with more than 10 groups."
            )
        candidates = list(dict.fromkeys(columns))
    return controls_decision(candidates), candidates


def _subsets(profile: DataProfile, y: str, x: str, df: pd.DataFrame | None) -> list[Decision]:
    out: list[Decision] = []
    for col in profile.columns:
        if len(out) >= MAX_SUBSET_DECISIONS:
            break
        if col.name in (x, y) or col.kind not in (ColumnKind.CATEGORICAL, ColumnKind.BINARY):
            continue
        if not 2 <= col.n_unique <= 6:
            continue
        if df is not None:
            counts = df[col.name].dropna().astype(str).value_counts()
            levels = [str(v) for v, n in counts.items() if n >= MIN_SUBSET_ROWS]
            levels.sort()
        else:
            levels = []
        if not levels:
            continue
        options = [Option("all", "Everyone", {"column": None})]
        options += [
            Option(f"{col.name}={v}", f"Only {col.name} = {v}", {"column": col.name, "value": v})
            for v in levels
        ]
        out.append(
            Decision(
                id=f"subset_{col.name}",
                kind=DecisionKind.SUBSET,
                label=f"Who to include ({col.name})",
                explanation=f"Does the result hold for everyone, or only some {col.name} groups?",
                options=tuple(options),
            )
        )
    return out


def _transforms(
    profile: DataProfile, y: str, x: str, df: pd.DataFrame | None, linear: bool
) -> list[Decision]:
    out: list[Decision] = []
    targets = [("x", x)] + ([("y", y)] if linear else [])
    for role, col in targets:
        info = profile.column(col)
        if info.kind not in CONTINUOUS or info.skewness is None:
            continue
        if abs(info.skewness) <= SKEW_THRESHOLD:
            continue
        if df is None or not bool((df[col].dropna() > 0).all()):
            continue
        out.append(
            Decision(
                id=f"transform_{role}",
                kind=DecisionKind.TRANSFORM,
                label=f"How to measure {col}",
                explanation=f"{col} is skewed; a log scale is a common, defensible alternative.",
                options=(
                    Option("raw", "As is", {"column": col, "fn": "raw"}),
                    Option("log", "Log scale", {"column": col, "fn": "log"}),
                ),
            )
        )
    return out


def _missing(profile: DataProfile, used: list[str]) -> Decision | None:
    missing_cols = [c for c in used if profile.column(c).n_missing > 0]
    if not missing_cols:
        return None
    total = sum(profile.column(c).n_missing for c in missing_cols)
    return Decision(
        id="missing",
        kind=DecisionKind.MISSING,
        label="Missing answers",
        explanation=f"{total} values are missing in {', '.join(missing_cols)}.",
        options=(
            Option("drop", "Leave those rows out", {"method": "drop"}),
            Option("mean", "Fill numbers with the average", {"method": "mean"}),
        ),
    )


def level_decision(role: str, column: str, one: str, zero: str) -> Decision:
    """Which of two values counts as 1 in ``column`` (``role`` is "x" or "y").

    It has a single option on purpose: the two codings are mirror images, so running
    both in one multiverse would be meaningless. To switch, replace the decision.
    """
    try:
        float(one), float(zero)
        kind = "numbers"
    except ValueError:
        kind = "words"
    return Decision(
        id=f"level_{role}",
        kind=DecisionKind.TRANSFORM,
        label=f"Which {column} counts",
        explanation=f"{column} holds two {kind}. The effect describes {one} compared with {zero}.",
        options=(
            Option(
                f"{column}={one}",
                f"{one} compared with {zero}",
                {"column": column, "fn": "is", "value": one, "other": zero},
            ),
        ),
    )


def moderator_decision(column: str, one: str | None = None, zero: str | None = None) -> Decision:
    """Ask whether the effect of X depends on ``column`` (an interaction, D-20).

    The model then holds X, ``column`` and their product, and the estimate becomes
    the product's coefficient: how much the effect of X changes. A column of two
    words compares ``one`` (counted as 1) with ``zero``; rows holding any other
    value are left out. A single option, like a level choice: a multiverse that
    mixed an effect with a change in that effect would be meaningless.
    """
    if one is None:
        option = Option(column, f"for each one-unit increase in {column}", {"column": column})
    else:
        option = Option(
            f"{column}={one}",
            f"{one} compared with {zero}",
            {"column": column, "value": one, "other": zero},
        )
    return Decision(
        id="moderator",
        kind=DecisionKind.INTERACTION,
        label=f"Does the effect depend on {column}?",
        explanation=f"The result is how much the effect changes with {column} (an interaction).",
        options=(option,),
    )


def moderator_candidates(
    profile: DataProfile, y: str, x: str, df: pd.DataFrame | None = None
) -> list[str]:
    """Columns the effect may depend on: numbers and columns of two values."""
    return [
        c
        for c in control_candidates(profile, y, x, df)
        if profile.column(c).kind is not ColumnKind.CATEGORICAL or profile.column(c).n_unique == 2
    ]


def _levels(y: str, x: str, df: pd.DataFrame | None) -> list[Decision]:
    """A level choice for X or Y holding two words, or a Y holding two numbers but 0 and 1."""
    out: list[Decision] = []
    if df is None:
        return out
    for role, column in (("x", x), ("y", y)):
        values = df[column].dropna()
        if pd.api.types.is_bool_dtype(values):
            continue
        numeric = pd.api.types.is_numeric_dtype(values)
        # a numeric factor is used as it is, and so is an outcome already coded 0 and 1
        if numeric and (role == "x" or set(values.unique()) <= {0, 1}):
            continue
        words = sorted(as_words(values).unique(), key=float if numeric else None)
        if len(words) == 2:
            # default: the larger number, or the alphabetically last word
            out.append(level_decision(role, column, words[1], words[0]))
    return out


def suggest_decisions(
    profile: DataProfile,
    y: str,
    x: str,
    df: pd.DataFrame | None = None,
    controls: list[str] | None = None,
) -> list[Decision]:
    """Return suggested decisions for an X -> Y question.

    Rules:
      * OUTLIERS ("outliers"): if X or Y (numeric) has values beyond 3 SD:
        keep all / drop beyond 3 SD / drop beyond 1.5 IQR.
      * CONTROLS ("controls"): up to 4 other numeric/binary/categorical columns
        (categorical with <= 10 levels), as nested sets: nothing, +c1, +c1+c2, ...
        Pass ``controls`` to choose the columns and their order yourself (any column
        from :func:`control_candidates`); an empty list means nothing to keep equal.
      * SUBSET ("subset_<col>"): up to 2 categorical/binary columns with 2-6
        levels; options "everyone" plus each level with >= 30 rows (needs ``df``).
      * TRANSFORM ("transform_x"/"transform_y"): if |skewness| > 1 and all
        values > 0 (needs ``df``): as is / log. Y only for linear models.
      * MISSING ("missing"): if X, Y or a candidate control has missing values:
        leave rows out / fill numbers with the average.
      * TRANSFORM ("level_x"/"level_y"): if X or Y holds exactly two words, or Y holds
        two numbers other than 0 and 1 (needs ``df``): a single option naming which
        value counts as 1 (see level_decision).

    Raises ValueError (plain language) when X -> Y cannot be modelled.
    """
    validate_question(profile, y, x)
    y_kind = profile.column(y).kind
    linear = y_kind is ColumnKind.NUMERIC

    decisions: list[Decision] = []
    outliers = _outliers(profile, y, x)
    if outliers:
        decisions.append(outliers)
    keep_equal, candidates = _controls(profile, y, x, df, controls)
    if keep_equal:
        decisions.append(keep_equal)
    decisions += _subsets(profile, y, x, df)
    decisions += _transforms(profile, y, x, df, linear)
    missing = _missing(profile, [y, x, *candidates])
    if missing:
        decisions.append(missing)
    return decisions + _levels(y, x, df)
