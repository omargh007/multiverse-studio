"""Nothing is called "fair" while a fairness question is still unanswered."""

from __future__ import annotations

import pytest

from multiverse_studio.core import api
from multiverse_studio.core.types import GuardrailAnswers, Session
from multiverse_studio.io.export_pdf import render_pdf
from multiverse_studio.io.wording import fair_word, honest, unchecked, unchecked_sentence
from tests.io.test_export_pdf import _flat, _session, pages  # noqa: F401  (fixture)


def _answered(s: Session) -> Session:
    s.guardrails = {
        v: GuardrailAnswers(True, False, False) for v in api.variables_to_assess(s.decisions)
    }
    s.assessments = api.assess_controls(s.guardrails)
    return s


def test_unanswered_variables_are_named():
    s = _session()
    names = api.variables_to_assess(s.decisions)
    assert unchecked(s) == names and fair_word(s) == ""
    assert all(n in unchecked_sentence(s) for n in names)
    s.guardrails = {names[0]: GuardrailAnswers(None, None, None)}  # "Not sure" is an answer
    assert unchecked(s) == names[1:]
    assert honest("3 of the 9 fair analyses agree.", s) == "3 of the 9 analyses agree."


def test_all_answered_keeps_the_word_fair():
    s = _answered(_session())
    assert unchecked(s) == [] and fair_word(s) == "fair "
    assert unchecked_sentence(s) == ""
    assert honest("3 of the 9 fair analyses agree.", s) == "3 of the 9 fair analyses agree."


def test_methods_text_says_what_was_not_checked():
    s = _session()
    first = api.variables_to_assess(s.decisions)[0]
    text = api.methods_paragraph(s)
    assert "No fairness answers were given for" in text and first in text
    assert "No fairness answers" not in api.methods_paragraph(_answered(s))


@pytest.mark.parametrize("answered", [False, True])
def test_pdf_wording(pages, answered):  # noqa: F811
    s = _session()
    if answered:
        _answered(s)
    s.cherry_pick = api.cherry_pick_check(s.results, 99.0)
    render_pdf(s)
    text = _flat(pages)
    assert ("Fairness not checked for" in text) is (not answered)
    assert ("fair analyses" in text.lower()) is answered
