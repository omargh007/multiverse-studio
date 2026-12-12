"""Plain-language wording shared by the app and the PDF report."""

from __future__ import annotations

from ..core import api
from ..core.types import DecisionKind, Session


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
    "linear": "change in {y}",
    "logistic": "change in the log-odds of {y}",
    "poisson": "change in the log count of {y}",
    "negbin": "change in the log count of {y}",
}


def interval_words(alpha: float) -> str:
    """ "95% interval" for alpha 0.05: intervals are computed at the chosen alpha (bug 12)."""
    return f"{(1 - alpha) * 100:g}% interval"


def depends_on(session: Session) -> str | None:
    """With a moderator (D-20): "when g = b rather than a", "for each one-unit increase in w"."""
    d = next((d for d in session.decisions if d.kind is DecisionKind.INTERACTION), None)
    if d is None:
        return None
    if len(d.options) > 1:  # several codings of the same column, as in a case study
        return f"with {d.label}"
    p = d.options[0].params
    if "value" in p:
        return f"when {p['column']} = {p['value']} rather than {p['other']}"
    return f"for each one-unit increase in {p['column']}"


def unit_words(session: Session) -> str:
    """What one effect number means, naming the compared words when there are any."""
    if how := depends_on(session):
        return f"how much the effect grows {how}; the effect is the {_effect_unit(session)}"
    return _effect_unit(session)


def _effect_unit(session: Session) -> str:
    levels = {d.id: d.options[0].params for d in session.decisions if d.id.startswith("level_")}
    y = session.y
    if p := levels.get("level_y"):
        y = f"{y} = {p['value']}"
    outcome = _UNIT_WORDS[session.family].format(y=y)
    if p := levels.get("level_x"):
        return f"{outcome}, {session.x} = {p['value']} compared with {p['other']}"
    col = None
    if session.profile is not None and session.x in session.profile.names:
        col = session.profile.column(session.x)
    if col is not None and col.n_unique == 2:
        return f"{outcome} for {session.x} = 1 compared with 0"
    return f"{outcome} for each one-unit increase in {session.x}"


def importance_sentence(label: str, share: float, verdict_label: str | None) -> str:
    """One sentence under "Which choice matters most?", honest when all analyses agree."""
    if verdict_label == "consistent":
        return (
            "Every choice leads to the same conclusion. Some choices move the size of the "
            "effect, but none turns it around."
        )
    if share >= 0.05:
        return f"{label} changes the answer most ({share:.0%} of the variation)."
    return "No single choice changes the answer much."


ROLE_WORDS = {
    "confounder": "Must be kept equal",
    "neutral": "Fair to keep equal",
    "unknown": "Kept, but flagged",
    "mediator": "Unfair: left out",
    "collider": "Unfair: left out",
    "outcome_proxy": "Unfair: left out",
}


def listed(items: list[str]) -> str:
    """ "a", "a and b", "a, b and c"."""
    return " and ".join([", ".join(items[:-1]), items[-1]] if len(items) > 1 else items)
