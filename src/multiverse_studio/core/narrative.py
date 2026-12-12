"""Auto-written Methods and Results paragraphs (offline templates, no AI). Owner: A (Core)."""

from __future__ import annotations

from .cherry import against
from .guardrails import role_label, variables_to_assess
from .scale import comparable, mixes_scales
from .specs import count_specs
from .types import CausalRole, DecisionKind, Session

MODEL_NAMES = {
    "linear": "linear regression (OLS)",
    "logistic": "logistic regression",
    "poisson": "Poisson regression",
    "negbin": "negative binomial regression",
}


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def methods_paragraph(session: Session) -> str:
    """Methods text: method, model, decisions, guardrails, inference, seed, blind lock."""
    if not (session.x and session.y):
        raise ValueError("Pick an outcome and a factor first.")
    n_specs = len(session.specs) or count_specs(session.decisions)
    levels = {d.id: d.options[0].params for d in session.decisions if d.id.startswith("level_")}
    moderator = next((d for d in session.decisions if d.kind is DecisionKind.INTERACTION), None)
    forks = [
        f"{d.label.lower()} ({len(d.options)} options)"
        for d in session.decisions
        if d.id not in levels and not (d is moderator and len(d.options) == 1)
    ]
    text = [
        "We conducted a specification curve (multiverse) analysis (Simonsohn, Simmons & "
        f"Nelson, 2020) of the association between {session.x} and {session.y}, "
        f"using {MODEL_NAMES.get(session.family or '', 'regression')}."
    ]
    if p := levels.get("level_x"):
        text.append(f"The estimate compares {session.x} = {p['value']} with {p['other']}.")
    if p := levels.get("level_y"):
        text.append(f"The outcome {session.y} = {p['value']} was counted as 1, {p['other']} as 0.")
    if moderator is not None:
        p = moderator.options[0].params
        coded = (
            f" ({p['value']} = 1, {p['other']} = 0, other values excluded)" if "value" in p else ""
        )
        text.append(
            f"Each model included {p['column']}{coded} and its product with {session.x}; the "
            "reported estimate is the coefficient of that interaction, the change in the "
            f"effect of {session.x} with {p['column']}."
        )
    if forks:
        text.append(f"Specifications varied {_join(forks)}, giving {n_specs} specifications.")
    else:
        text.append("A single specification was estimated.")
    if total := count_specs(session.decisions):
        if session.specs and len(session.specs) < total:
            text.append(
                f"Because the full grid had {total} specifications, a random sample of "
                f"{len(session.specs)} was analysed."
            )
    bad = [a for a in session.assessments if not a.keep]
    if bad:
        roles = _join(
            [f"{a.variable} ({role_label(a, session.guardrails.get(a.variable))})" for a in bad]
        )
        text.append(
            "Following the good- and bad-control criteria of Cinelli, Forney and Pearl (2022), "
            f"specifications adjusting for {roles} were excluded from inference."
        )
    if common := [a.variable for a in session.assessments if a.role is CausalRole.CONFOUNDER]:
        text.append(
            f"Specifications that did not adjust for the common cause{'s' * (len(common) > 1)} "
            f"{_join(common)} were also excluded."
        )
    unanswered = [v for v in variables_to_assess(session.decisions) if v not in session.guardrails]
    if unanswered:
        text.append(
            f"No fairness answers were given for {_join(unanswered)}, so specifications using "
            "them were retained."
        )
    text.append(
        f"Significance was assessed at alpha = {session.alpha:g}. "
        + (
            "Joint inference used the bootstrap under the null of Simonsohn, Simmons and "
            f"Nelson (2020) with {session.n_permutations} draws: in each specification the "
            "estimated effect was removed from the outcome (for logistic, Poisson and negative "
            "binomial models, "
            "outcomes were drawn from the model without the predictor), rows were resampled "
            "with replacement and all specifications were estimated again."
            if session.n_permutations
            else ""
        )
    )
    text.append(f"All random steps used seed {session.seed}.")
    if session.blind:
        # notes record results seen before this lock (gui/state.py, invalidate_plan)
        when = (
            "after earlier results had already been viewed"
            if session.notes.strip()
            else "before results were viewed"
        )
        text.append(
            f"The analysis plan was locked {when} "
            f"(SHA-256 {session.blind.sha256[:12]}..., {session.blind.locked_at})."
        )
    text.append("Analyses were run with Multiverse Studio.")
    return " ".join(t.strip() for t in text if t.strip())


def results_paragraph(session: Session) -> str:
    """Results text from the verdict (and the cherry-pick check, when run)."""
    v = session.verdict
    if v is None:
        raise ValueError("Run the analysis first.")
    excluded = v.n_left_out
    text = [f"Of {v.n_specs} specifications, {v.n_ok} could be estimated"]
    if excluded and v.n_repeats:
        text[0] += (
            f"; after excluding bad controls and counting identical specifications once, "
            f"{v.n_valid} were retained."
        )
    elif excluded:
        text[0] += f" and {v.n_valid} were retained after excluding bad controls."
    elif v.n_repeats:
        text[0] += f"; counting identical specifications once, {v.n_valid} were retained."
    else:
        text[0] += "."
    text.append(
        f"The median estimate was {v.median_estimate:+.3g}; {v.share_same_sign:.0%} of "
        f"specifications had the same sign and {v.share_significant:.0%} were significant "
        f"in that direction (p < {v.alpha:g})."
    )
    usable = [r for r in session.results if r.counted]
    if mixes_scales(usable):
        text.append(
            f"The median is taken over the {len(comparable(usable))} specifications with the "
            "variables on their original scale, because log-scale estimates are in other units."
        )
    if v.permutation_p is not None:
        text.append(f"The bootstrap under the null gave p = {v.permutation_p:.3f}.")
    if v.n_repeats:
        text.append(
            f"{v.n_repeats} specification{'s' if v.n_repeats != 1 else ''} reached the same "
            "sample and model as another through different choices and "
            f"{'were' if v.n_repeats != 1 else 'was'} counted once."
        )
    text.append(
        {
            "consistent": "The association was consistent across specifications.",
            "mixed": "The association depended on analytic choices.",
            "fragile": "The association was not robust across specifications.",
        }[v.label]
    )
    if session.cherry_pick is not None:
        c = session.cherry_pick
        opposite, n = against(session.results, c.reported_estimate)
        if 2 * opposite > n:
            text.append(
                f"A reported estimate of {c.reported_estimate:+.3g} had the opposite sign to "
                f"{opposite} of {n} retained specifications."
            )
        else:
            tail = "; it lies in the extreme tail of the specification curve."
            text.append(
                f"A reported estimate of {c.reported_estimate:+.3g} exceeded "
                f"{c.share_weaker:.0%} of retained specifications" + (tail if c.flagged else ".")
            )
    return " ".join(text)
