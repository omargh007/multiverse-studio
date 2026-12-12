"""Causal guardrails: flag bad controls. Owner: A (Core).  [NOVEL FEATURE]

Based on Cinelli, Forney & Pearl, "A Crash Course in Good and Bad Controls"
(Sociological Methods & Research, 2022). The user answers four plain questions
per candidate control (GuardrailAnswers); these rules map answers to a role:

  caused_by_x  caused_by_y  before_x    affects_y   ->  role            keep?
  -----------  -----------  ----------  ----------      -------------   -----
  True         True         any         any             COLLIDER        no
  True         False/None   any         any             MEDIATOR        no  (None: names both)
  False/None   True         any         any             OUTCOME_PROXY   no
  False        False        True        True            CONFOUNDER      yes, and required
  False        False        True        None            UNKNOWN         yes (flagged)
  False        False        other answers               NEUTRAL         yes
  anything else (some None) ->                          UNKNOWN         yes (flagged)

A universe is fair (``valid=True``) when it conditions on no "keep=False"
variable and on every CONFOUNDER, a common cause of the factor and the outcome
(D-6). The verdict uses fair universes only; the others are drawn hollow.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import replace

from .runner import mark_repeats
from .types import (
    CausalRole,
    ControlAssessment,
    Decision,
    DecisionKind,
    GuardrailAnswers,
    Spec,
    SpecResult,
)


def assess_control(variable: str, answers: GuardrailAnswers) -> ControlAssessment:
    """Apply the rule table above to one variable, with a plain-language reason."""
    by_x = answers.could_be_caused_by_x
    by_y = answers.could_be_caused_by_y
    before = answers.happens_before_x
    affects_y = answers.could_affect_y

    if by_x is True and by_y is True:
        return ControlAssessment(
            variable,
            CausalRole.COLLIDER,
            False,
            f"{variable} is caused by both the factor and the outcome (a collider). "
            "Keeping it equal creates a fake link.",
        )
    if by_x is True:
        if by_y is False:
            reason = (
                f"{variable} is caused by the factor and lies on its path to the outcome "
                "(a mediator). Keeping it equal hides part of the real effect."
            )
        else:  # outcome question unanswered or "Not sure": don't claim which role
            reason = (
                f"{variable} is caused by the factor, so it lies on the path to the outcome "
                "(a mediator) or is also caused by the outcome (a collider). "
                "Either way, keeping it equal distorts the effect."
            )
        return ControlAssessment(variable, CausalRole.MEDIATOR, False, reason)
    if by_y is True:
        if by_x is False:
            reason = f"{variable} is caused by the outcome. Keeping it equal distorts the effect."
        else:  # factor question unanswered or "Not sure"
            reason = (
                f"{variable} is caused by the outcome, and perhaps by the factor too "
                "(a collider). Either way, keeping it equal distorts the effect."
            )
        return ControlAssessment(variable, CausalRole.OUTCOME_PROXY, False, reason)
    if by_x is False and by_y is False:
        if before is True and affects_y is True:
            return ControlAssessment(
                variable,
                CausalRole.CONFOUNDER,
                True,
                f"{variable} comes first and could affect the outcome (a common cause). "
                "Analyses that do not keep it equal can fake an effect, so they are left out.",
            )
        if before is True and affects_y is None:
            return ControlAssessment(
                variable,
                CausalRole.UNKNOWN,
                True,
                f"{variable} comes first. If it could affect the outcome, it is a common cause "
                "and should be kept equal; answer the last question to decide. "
                "For now every analysis counts.",
            )
        return ControlAssessment(
            variable,
            CausalRole.NEUTRAL,
            True,
            f"{variable} is not caused by the factor or the outcome, so it is safe to keep equal.",
        )
    return ControlAssessment(
        variable,
        CausalRole.UNKNOWN,
        True,
        f"Not sure about {variable}: it is kept, but the result should be read with care.",
    )


def role_label(assessment: ControlAssessment, answers: GuardrailAnswers | None = None) -> str:
    """The role in words, without claiming more than the answers say.

    "Caused by the factor" with the outcome question unanswered (or "Not sure") is
    stored as MEDIATOR, but it may just as well be a collider; the label says so.
    """
    role = assessment.role
    if answers is not None:
        if role is CausalRole.MEDIATOR and answers.could_be_caused_by_y is not False:
            return "mediator or collider"
        if role is CausalRole.OUTCOME_PROXY and answers.could_be_caused_by_x is not False:
            return "outcome proxy or collider"
    return role.value.replace("_", " ")


def assess_controls(answers: Mapping[str, GuardrailAnswers]) -> list[ControlAssessment]:
    """Classify every variable from its three answers, in the order given."""
    return [assess_control(v, a) for v, a in answers.items()]


def controls_of(result: SpecResult, decisions: Sequence[Decision]) -> list[str]:
    """Control variables used by one universe."""
    for d in decisions:
        if d.kind is DecisionKind.CONTROLS and d.id in result.choices:
            return list(d.option(result.choices[d.id]).params.get("columns", []))
    return []


def subsets_of(result: SpecResult, decisions: Sequence[Decision]) -> list[str]:
    """Columns that one universe restricts to a single level (subset choices), or lets
    the effect depend on (the model then adjusts for them too, D-20)."""
    cols = []
    for d in decisions:
        if d.kind in (DecisionKind.SUBSET, DecisionKind.INTERACTION) and d.id in result.choices:
            col = d.option(result.choices[d.id]).params.get("column")
            if col is not None:
                cols.append(col)
    return cols


def conditioned_on(result: SpecResult, decisions: Sequence[Decision]) -> set[str]:
    """Everything a universe conditions on: its controls and its subset columns.

    Restricting the data to one level of a variable conditions on it just like
    controlling for it, so a bad control is also a bad subset (selection bias).
    """
    return set(controls_of(result, decisions)) | set(subsets_of(result, decisions))


def mark_validity(
    results: Sequence[SpecResult],
    decisions: Sequence[Decision],
    assessments: Sequence[ControlAssessment],
) -> list[SpecResult]:
    """Return copies of ``results`` with ``valid`` set according to the assessments."""
    marked = [replace(r, valid=is_fair(r, decisions, assessments)) for r in results]
    return mark_repeats(marked)  # a repeat should point at a fair copy (D-18)


def is_fair(
    spec: SpecResult | Spec,
    decisions: Sequence[Decision],
    assessments: Sequence[ControlAssessment],
) -> bool:
    """A universe is fair when it conditions on no bad variable and on every
    common cause (D-6): leaving a common cause out can fake an effect.
    """
    used = conditioned_on(spec, decisions)  # type: ignore[arg-type]
    bad = {a.variable for a in assessments if not a.keep}
    common = {a.variable for a in assessments if a.role is CausalRole.CONFOUNDER}
    return not (used & bad) and common <= used


def variables_to_assess(decisions: Sequence[Decision]) -> list[str]:
    """Variables the GUI should ask the three guardrail questions about."""
    out: list[str] = []
    for d in decisions:
        if d.kind is DecisionKind.CONTROLS:
            for o in d.options:
                out += o.params.get("columns", [])
        elif d.kind in (DecisionKind.SUBSET, DecisionKind.INTERACTION):
            out += [o.params["column"] for o in d.options if o.params.get("column")]
    return list(dict.fromkeys(out))
