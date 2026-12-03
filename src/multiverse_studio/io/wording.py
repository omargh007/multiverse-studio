"""Plain-language wording shared by the app and the PDF report."""

from __future__ import annotations

from ..core import api
from ..core.types import Session


def unchecked(session: Session) -> list[str]:
    """Variables the plan uses whose fairness questions nobody answered."""
    return [v for v in api.variables_to_assess(session.decisions) if v not in session.guardrails]


def fair_word(session: Session) -> str:
    """ "fair " only once every variable has been checked."""
    return "" if unchecked(session) else "fair "


def honest(text: str, session: Session) -> str:
    """Drop "fair" from a sentence about analyses that were not all checked."""
    return text if fair_word(session) else text.replace("fair analyses", "analyses")


def unchecked_sentence(session: Session) -> str:
    names = unchecked(session)
    if not names:
        return ""
    return (
        f"Fairness not checked for {', '.join(names)}. Analyses using them are counted, even "
        "if one of them would distort the effect."
    )


VERDICT_WORDS = {
    # label: (callout kind, headline, one-line meaning)
    "consistent": ("good", "Consistent", "it holds up across reasonable analyses"),
    "mixed": ("warning", "Depends on choices", "the answer changes with the analysis"),
    "fragile": ("critical", "Fragile", "it does not hold up across reasonable analyses"),
}

_UNIT_WORDS = {
    "linear": "points of {y}",
    "logistic": "change in the log-odds of {y}",
    "poisson": "change in the log count of {y}",
}


def interval_words(alpha: float) -> str:
    """ "95% interval" for alpha 0.05: intervals are computed at the chosen alpha (bug 12)."""
    return f"{(1 - alpha) * 100:g}% interval"


def unit_words(session: Session) -> str:
    """What one effect number means, naming the compared words when there are any."""
    levels = {d.id: d.options[0].params for d in session.decisions if d.id.startswith("level_")}
    y = session.y
    if p := levels.get("level_y"):
        y = f"{y} = {p['value']}"
    outcome = _UNIT_WORDS[session.family].format(y=y)
    if p := levels.get("level_x"):
        return f"{outcome}, {session.x} = {p['value']} compared with {p['other']}"
    return f"{outcome} for each one-unit increase in {session.x}"


ROLE_WORDS = {
    "confounder": "Fair to keep equal",
    "neutral": "Fair to keep equal",
    "unknown": "Kept, but flagged",
    "mediator": "Unfair: left out",
    "collider": "Unfair: left out",
    "outcome_proxy": "Unfair: left out",
}
