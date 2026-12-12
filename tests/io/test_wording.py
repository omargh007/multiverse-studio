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
