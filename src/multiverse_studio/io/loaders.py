"""Load tabular data from CSV or Excel."""

from __future__ import annotations

import codecs
import csv
import importlib.util
import re
from pathlib import Path

import pandas as pd

SUPPORTED = {".csv", ".tsv", ".txt", ".xlsx", ".xls"}
DELIMITERS = ("\t", ";", ",", "|")  # in order of preference when a header could be either
# a number written with a decimal comma, with or without dots between thousands
COMMA_NUMBER = re.compile(r"\s*[+-]?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?\s*")


class DataLoadError(ValueError):
    """Raised with a plain-language message the GUI can show as-is."""


def _delimiter(header: str) -> str:
    """The delimiter that splits the header line into the most names."""
    return max(DELIMITERS, key=lambda d: len(next(csv.reader([header], delimiter=d), [])))


def _decimal_commas(df: pd.DataFrame) -> pd.DataFrame:
    """Turn text columns that hold only comma-decimal numbers into numbers."""
    for col in df.columns:
        values = df[col]
        if pd.api.types.is_numeric_dtype(values) or pd.api.types.is_bool_dtype(values):
            continue
        words = values.dropna().astype(str)
        if not words.str.contains(",", regex=False).any():
            continue
        if all(COMMA_NUMBER.fullmatch(w) for w in words):
            plain = words.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
            df[col] = pd.to_numeric(plain.str.strip()).reindex(values.index)
    return df


def _read_text(path: Path) -> pd.DataFrame:
    """Read a delimited text file in the encodings spreadsheet programs commonly save."""
    with path.open("rb") as f:
        start = f.read(2)
    utf16 = start in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
    # utf-8-sig also removes the mark Excel puts at the start of "CSV UTF-8" files
    encodings = ("utf-16",) if utf16 else ("utf-8-sig", "cp1252")
    for encoding in encodings:
        try:
            with path.open(encoding=encoding, newline="") as f:
                header = next((line for line in f if line.strip()), "")
            delimiter = _delimiter(header.rstrip("\r\n"))
            df = pd.read_csv(path, sep=delimiter, encoding=encoding)
        except UnicodeError:
            continue
        # in a comma-separated file a comma can't also be the decimal mark
        return df if delimiter == "," else _decimal_commas(df)
    raise DataLoadError(
        f"Could not read the letters in '{path.name}'. Save it again as \"CSV UTF-8\" and "
        "load that file."
    )


def load_table(path: str | Path, sheet: str | int = 0) -> pd.DataFrame:
    """Read a CSV/TSV/Excel file into a DataFrame.

    * The delimiter (comma, semicolon, tab or |) is taken from the header line.
    * Text files may be UTF-8 (with or without a byte-order mark), UTF-16 with one, or
      Windows-1252.
    * Outside comma-separated files, columns of numbers such as ``6,5`` or ``1.234,5``
      are read as numbers.
    * Column names are stripped of surrounding whitespace.
    * Fully empty rows and columns are dropped.
    """
    path = Path(path)
    if not path.exists():
        raise DataLoadError(f"File not found: {path}")
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED:
        raise DataLoadError(
            f"'{path.name}' is not a supported file. Please use CSV or Excel (.xlsx)."
        )
    if suffix == ".xls" and importlib.util.find_spec("xlrd") is None:
        # old Excel files need the optional xlrd reader, which is not installed (bug 12)
        raise DataLoadError(
            f"'{path.name}' is an old Excel file (.xls). In Excel, choose File, Save As, "
            "and pick Excel Workbook (.xlsx) or CSV UTF-8, then load that file."
        )
    try:
        if suffix in {".xlsx", ".xls"}:
            df = pd.read_excel(path, sheet_name=sheet)
        else:
            df = _read_text(path)
    except DataLoadError:
        raise
    except pd.errors.EmptyDataError:
        raise DataLoadError(f"'{path.name}' has no data rows.") from None
    except Exception as exc:  # pragma: no cover - message depends on pandas internals
        raise DataLoadError(f"Could not read '{path.name}': {exc}") from exc

    df = df.dropna(how="all").dropna(axis=1, how="all")
    df.columns = [str(c).strip() for c in df.columns]
    if df.empty:
        raise DataLoadError(f"'{path.name}' has no data rows.")
    if len(set(df.columns)) != len(df.columns):
        raise DataLoadError(f"'{path.name}' has duplicate column names.")
    return df
