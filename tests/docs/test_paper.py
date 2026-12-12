"""The paper stays within the journal's limits and agrees with the repository."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"

if not PAPER.exists():  # the paper is left out of some distributions
    pytest.skip("paper not present", allow_module_level=True)

TEX = (PAPER / "multiverse-studio.tex").read_text(encoding="utf-8")
BODY = re.sub(r"(?m)(?<!\\)%.*$", "", TEX)  # without comments


def words(latex: str) -> int:
    latex = re.sub(r"\\(cite|ref|label|url|includegraphics)(\[[^\]]*\])?\{[^}]*\}", " ", latex)
    latex = re.sub(r"\\(begin|end)\{[^}]*\}(\{[^}]*\})?", " ", latex)
    latex = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", latex)
    return len(re.findall(r"[A-Za-z0-9][\w'.,-]*", latex))


def test_blanks_and_their_descriptions_match():
    used = set(re.findall(r"\\ph\{([A-Z0-9-]+)\}", BODY))
    table = (PAPER / "placeholder.md").read_text(encoding="utf-8")
    listed = set(re.findall(r"(?m)^\| `([A-Z0-9-]+)` \|", table))
    assert used == listed


def test_journal_limits():
    abstract = BODY.split(r"\begin{abstract}")[1].split(r"\end{abstract}")[0]
    assert words(abstract) <= 250
    # counted: abstract, running text and captions; not titles, metadata table or references
    text = BODY.split(r"\begin{abstract}")[1].split(r"\begin{thebibliography}")[0]
    metadata = text.split(r"\section*{Code metadata}")[1].split(r"\section{Motivation")[0]
    assert words(text) - words(metadata) <= 4000
    assert BODY.count(r"\begin{figure}") <= 6


def test_latex_is_well_formed():
    """Not a build, but catches the slips that stop one."""
    outside = re.sub(r"(?s)\\begin\{verbatim\}.*?\\end\{verbatim\}", "", BODY)
    plain = re.sub(r"\\[\\{}$&%_#]", "", outside)  # escaped characters
    assert plain.count("{") == plain.count("}")
    assert plain.count("$") % 2 == 0
    # "_" and "#" stop a build unless escaped or inside a command that takes a name
    text = re.sub(r"(?m)^\\(re)?newcommand.*$", "", plain)
    text = re.sub(r"\\(url|label|ref|cite|bibitem|includegraphics(\[[^\]]*\])?)\{[^}]*\}", "", text)
    assert "_" not in text and "#" not in text
    stack = []
    for kind, name in re.findall(r"\\(begin|end)\{([^}]+)\}", outside):
        if kind == "begin":
            stack.append(name)
        else:
            assert stack and stack.pop() == name, name
    assert not stack
    labels = set(re.findall(r"\\label\{([^}]+)\}", outside))
    assert set(re.findall(r"\\ref\{([^}]+)\}", outside)) <= labels


def test_figures_exist():
    names = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", BODY)
    assert names and all((PAPER / n).is_file() for n in names)


def test_references_are_all_cited_and_numbered_in_order_of_appearance():
    cited = [k for group in re.findall(r"\\cite\{([^}]+)\}", BODY) for k in group.split(",")]
    listed = re.findall(r"\\bibitem\{([^}]+)\}", BODY)
    assert list(dict.fromkeys(cited)) == listed


def test_simulation_numbers_match_the_table():
    summary = pd.read_csv(PAPER / "figures" / "simulation_summary.csv")
    row = summary.set_index(["scenario", "guardrails"])
    text = " ".join(BODY.split())
    for scenario in ("collider", "mediated", "confounded"):
        for state in ("off", "on"):
            median, share = row.loc[(scenario, state), ["median", "significant"]]
            assert f"{abs(median):.2f}" in text, (scenario, state, median)
            assert f"{share * 100:.0f}\\%" in text, (scenario, state, share)


def test_fertility_table_matches_the_case_study():
    every = pd.read_csv(ROOT / "examples" / "fertility" / "results" / "all_analyses.csv")
    for group, label in (("single", "Single"), ("partnered", "Partnered")):
        part = every[every.group == group]
        for name, rows in (
            (label, part[~part.repeat]),  # each distinct analysis once (D-18)
            (f"{label}, repeats counted", part),
        ):
            sign = 1 if rows.estimate.median() > 0 else -1
            same = (rows.estimate * sign > 0).sum()
            significant = ((rows.p_value < 0.05) & (rows.estimate * sign > 0)).sum()
            expected = (
                f"{name} & {len(rows)} & ${rows.estimate.median():+.2f}$ & {same} & {significant}"
            )
            assert expected in BODY, expected
