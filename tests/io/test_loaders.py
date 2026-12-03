from __future__ import annotations

import pandas as pd
import pytest

from multiverse_studio.io.loaders import DataLoadError, load_table


def test_load_csv_semicolon(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text(" a ;b\n1;2\n3;4\n", encoding="utf-8")
    df = load_table(f)
    assert list(df.columns) == ["a", "b"]
    assert len(df) == 2


def test_load_excel(tmp_path):
    f = tmp_path / "d.xlsx"
    pd.DataFrame({"x": [1, 2], "y": [3, 4]}).to_excel(f, index=False)
    assert load_table(f).shape == (2, 2)


def test_drops_empty_rows_and_columns(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text("a,b,c\n1,2,\n,,\n3,4,\n", encoding="utf-8")
    df = load_table(f)
    assert list(df.columns) == ["a", "b"] and len(df) == 2


@pytest.mark.parametrize(
    "name,content,msg",
    [
        ("d.json", "{}", "not a supported"),
        ("e.csv", "a,b\n", "no data rows"),
    ],
)
def test_bad_files(tmp_path, name, content, msg):
    f = tmp_path / name
    f.write_text(content, encoding="utf-8")
    with pytest.raises(DataLoadError, match=msg):
        load_table(f)


def test_missing_file(tmp_path):
    with pytest.raises(DataLoadError, match="not found"):
        load_table(tmp_path / "nope.csv")


def test_old_excel_file_says_how_to_convert(tmp_path, monkeypatch):
    """Bug 12: .xls needs the optional xlrd reader; without it, say what to do."""
    import importlib.util

    real = importlib.util.find_spec
    monkeypatch.setattr(
        importlib.util, "find_spec", lambda name, *a: None if name == "xlrd" else real(name, *a)
    )
    old = tmp_path / "survey.xls"
    old.write_bytes(b"\xd0\xcf\x11\xe0 not really excel")
    with pytest.raises(DataLoadError, match=r"old Excel file \(\.xls\).*Save As"):
        load_table(old)


def test_interval_label_follows_alpha():
    """Bug 12: intervals are computed at the chosen alpha, so the label must say so."""
    from multiverse_studio.io.wording import interval_words

    assert interval_words(0.05) == "95% interval"
    assert interval_words(0.01) == "99% interval"
    assert interval_words(0.10) == "90% interval"
