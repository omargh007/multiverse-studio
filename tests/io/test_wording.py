from multiverse_studio.core.types import ColumnInfo, ColumnKind, DataProfile, Session
from multiverse_studio.io.wording import importance_sentence, unit_words


def test_importance_sentence_is_honest_when_everything_agrees():
    text = importance_sentence("Outliers", 0.6, "consistent")
    assert "changes the answer most" not in text and "same conclusion" in text


def test_importance_sentence_names_the_top_choice_otherwise():
    assert "Outliers changes the answer most (60%" in importance_sentence("Outliers", 0.6, "mixed")
    assert "No single choice" in importance_sentence("Outliers", 0.01, "mixed")


def _session(n_unique: int) -> Session:
    col = ColumnInfo(name="smoke", kind=ColumnKind.NUMERIC, n_missing=0, n_unique=n_unique)
    profile = DataProfile(n_rows=10, columns=(col,))
    return Session(profile=profile, y="bwt", x="smoke", family="linear")


def test_zero_one_factor_without_words_reads_as_a_comparison():
    text = unit_words(_session(2))
    assert text == "change in bwt for smoke = 1 compared with 0"


def test_number_factor_keeps_one_unit_wording():
    assert unit_words(_session(9)) == "change in bwt for each one-unit increase in smoke"


def test_listed():
    from multiverse_studio.io.wording import listed

    assert [listed(x) for x in ([], ["a"], ["a", "b"], ["a", "b", "c"])] == [
        "",
        "a",
        "a and b",
        "a, b and c",
    ]


def test_unit_words_for_an_interaction():
    from multiverse_studio.core import api
    from multiverse_studio.core.types import Decision, DecisionKind, Option, Session
    from multiverse_studio.io.wording import depends_on, unit_words

    s = Session(y="grade", x="sleep", family="linear")
    assert depends_on(s) is None
    s.decisions = [api.moderator_decision("job", "yes", "no")]
    assert unit_words(s) == (
        "how much the effect grows when job = yes rather than no; the effect is the change in "
        "grade for each one-unit increase in sleep"
    )
    s.decisions = [api.moderator_decision("hours")]
    assert depends_on(s) == "for each one-unit increase in hours"
    codings = tuple(Option(c, c, {"column": c, "value": "a", "other": "b"}) for c in "pq")
    s.decisions = [Decision("moderator", DecisionKind.INTERACTION, "group", codings)]
    assert depends_on(s) == "with group"
