"""Plain-language wording shared by the app and the PDF report."""

from __future__ import annotations

from ..core.types import Session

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
