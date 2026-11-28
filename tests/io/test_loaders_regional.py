"""Files as spreadsheet programs save them outside the plain UTF-8, comma-separated case."""

from __future__ import annotations

import pytest

from multiverse_studio.io.loaders import DataLoadError, load_table


def _load(tmp_path, text, encoding="utf-8", name="d.csv"):
    path = tmp_path / name
    path.write_bytes(text.encode(encoding))
    return load_table(path)


def test_semicolon_with_comma_decimals_gives_numbers(tmp_path):
    df = _load(tmp_path, "sleep;grade;city\n6,5;70,1;Beirut, Lebanon\n7;-80;Tyre\n;90,25;Saida\n")
    assert df.sleep.tolist()[:2] == [6.5, 7.0] and df.sleep.isna().tolist() == [False, False, True]
    assert df.grade.tolist() == [70.1, -80.0, 90.25]
    assert df.city.tolist()[0] == "Beirut, Lebanon"


def test_dot_thousands_with_comma_decimals(tmp_path):
    df = _load(tmp_path, "income;n\n1.234,5;1\n12.000;2\n980,25;3\n")
    assert df.income.tolist() == [1234.5, 12000.0, 980.25]


def test_semicolon_with_dot_decimals_is_unchanged(tmp_path):
    df = _load(tmp_path, "a;b\n1.234;2\n5.6;3\n")
    assert df.a.tolist() == [1.234, 5.6]


def test_text_with_several_commas_stays_text(tmp_path):
    df = _load(tmp_path, "picks;n\n1,2,3;1\n4;2\n")
    assert df.picks.tolist() == ["1,2,3", "4"]


def test_comma_file_never_treats_commas_as_decimals(tmp_path):
    df = _load(tmp_path, 'a,b\n"1,5",2\n"2,5",3\n')
    assert df.a.tolist() == ["1,5", "2,5"] and df.b.tolist() == [2, 3]


@pytest.mark.parametrize(
    "encoding, sep",
    [("utf-8-sig", ","), ("cp1252", ","), ("cp1252", ";"), ("utf-16", "\t"), ("utf-8", "|")],
)
def test_common_encodings(tmp_path, encoding, sep):
    df = _load(
        tmp_path, sep.join(["name", "âge"]) + "\n" + sep.join(["Zoë", "21"]) + "\n", encoding
    )
    assert list(df.columns) == ["name", "âge"] and df.name.tolist() == ["Zoë"]


def test_comma_inside_a_quoted_header_of_a_semicolon_file(tmp_path):
    df = _load(tmp_path, '"income, net";age\n5;21\n')
    assert list(df.columns) == ["income, net", "age"]


def test_one_column_file_is_not_split(tmp_path):
    df = _load(tmp_path, "\nscore\n1\n2\n")
    assert list(df.columns) == ["score"] and df.score.tolist() == [1, 2]


def test_unreadable_encoding_says_what_to_do(tmp_path):
    path = tmp_path / "d.csv"
    path.write_bytes(b"a,b\n\x81\x8d,1\n")
    with pytest.raises(DataLoadError, match="CSV UTF-8"):
        load_table(path)
