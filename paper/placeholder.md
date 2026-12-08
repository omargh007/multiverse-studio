# Blanks to fill in

Every blank in `multiverse-studio.tex` is written `\ph{NAME}` and prints as **[NAME]**. Replace the whole `\ph{NAME}` with your text, then delete its row here. Nobody should submit while a row remains. A test checks that this list and the paper name the same blanks.

## In the paper

| Blank | Where | What to write |
|---|---|---|
| `AUTHOR-1` | Title page | Full name of the first author (given name, family name). Decide the order together; the journal rarely allows changes after submission |
| `AUTHOR-2` | Title page | Full name of the second author |
| `AUTHOR-3` | Title page | Full name of the third author |
| `CORRESPONDING-EMAIL` | Title page | Email of the one corresponding author. It is published. Move `\corref{cor}` if the corresponding author is not the first |
| `AFFILIATION` | Title page | Department, university, postal address and country. If authors differ, add one `\address` per place and point each author to it |
| `VERSION` | Metadata C1 | The released version, for example v1.0.0. Must match `pyproject.toml` and `CITATION.cff` |
| `RELEASE-LINK` | Metadata C2 | Address of that version's tag or release on GitHub |
| `SUPPORT-EMAIL` | Metadata C8 | Address for questions. It is published |
| `PYPI-RELEASE` | Section 2.3 | After publishing on PyPI: "It is distributed on PyPI and installed with `pip install multiverse-studio`." If not published, delete the blank |
| `ZENODO-DOI` | Section 2.3 | The DOI that Zenodo gives the GitHub release. Without one, delete the sentence |
| `USABILITY-RESULTS` | Section 4.1 | After the sessions: how many people took part and who they were, then a small table with, for each tool, the median time, correct answers, completions and mean SUS score (from `docs/usability/score.py`), and two or three sentences on what it shows and does not show. Say that the planned PSPP comparison was dropped. If no sessions are held, delete the whole subsection and say in section 4 that usability has not been tested. Never use the simulated walkthroughs as results |
| `ETHICS-STATEMENT` | Section 4.1 | The ethics approval (committee, date, reference number) or why the study is exempt, and that participants gave written consent. Required for any study with people |
| `USABILITY-DATA` | Data availability | Where the anonymised results are (`docs/usability/results.csv`), or why they are not shared. Delete if there was no study |
| `CREDIT-STATEMENT` | CRediT section | For each author, their roles from: Conceptualization, Data curation, Formal analysis, Funding acquisition, Investigation, Methodology, Project administration, Resources, Software, Supervision, Validation, Visualization, Writing - original draft, Writing - review and editing. It should agree with the Git history |
| `COMPETING-INTERESTS` | Competing interest | If there are none: "The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper." The journal also asks for its declarations form |
| `FUNDING` | Funding | If there is none: "This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors." |
| `ACKNOWLEDGEMENTS` | Acknowledgements | People to thank, with their permission. Delete the section if none |
| `DECLARATION-CONFIRM` | Declaration before the references | Read the statement. It says all of you reviewed and edited the content and take responsibility for it. Make that true, correct the wording to match what happened, then delete the blank |

## Before submitting

- [ ] Each author has read, rewritten where needed and approved the text. The course expects every member to write part of the paper.
- [ ] Check every reference against its source, and every cell of the related-tools table against that tool's current documentation. A dash only means no such function was found.
- [ ] Check again whether the Scatterize "Scatterverse" view has been released, and update the date in section 1.
- [ ] If the app's number of shuffles or any behaviour described in section 2.2 or the limitations has changed, update the text.
- [ ] Update the test count and coverage in section 2.3.
- [ ] If a case study or figure changed, run `python paper/make_figures.py` from the repository root and update the numbers.
- [ ] Count the words: at most 4000, including abstract and captions. At most six figures.
- [ ] Build the PDF and look at every page.

## Also needed outside the paper
- `CITATION.cff` still holds placeholder author names.
- The journal asks for 3 to 5 highlights (at most 85 characters each) in a separate file. Suggested:
  - Runs every combination of the chosen analysis options without any code
  - Leaves out analyses that adjust or select on unsuitable variables
  - Locks the plan, with a data fingerprint, before results are shown
  - Compares a reported estimate with all admissible analyses
  - Exports a Python script that repeats each run
- The course brief lists metadata items C1 to C10. The journal's current template, used here, has C1 to C8. Ask the instructor if the extra items (reproducible capsule and archive DOI) are still wanted; both are described in section 2.3 and the examples.

## Building the PDF
The draft builds with [Tectonic](https://tectonic-typesetting.github.io/): run `tectonic multiverse-studio.tex` inside `paper`. Otherwise upload the `paper` folder to Overleaf and compile `multiverse-studio.tex`, or with a LaTeX installation run `latexmk -pdf multiverse-studio.tex` inside `paper`. The class `elsarticle` is included in both.
