# Blanks to fill in

Every blank in `multiverse-studio.tex` is written `\ph{NAME}` and prints as **[NAME]**. Replace the whole `\ph{NAME}` with your text, then delete its row here. Nobody should submit while a row remains. A test checks that this list and the paper name the same blanks.

## In the paper

| Blank | Where | What to write |
|---|---|---|
| `ZENODO-DOI` | Reference `zenodo` | `\url{https://doi.org/10.5281/zenodo.NNN}` of the v1.2.0 release. Zenodo makes it when the release is published; v1.0.0 has 10.5281/zenodo.24984745. Put the same DOI in `CITATION.cff`. |

## Before submitting

- [ ] Authors are listed alphabetically by family name (no order was agreed). Change the order if you agree on another. Imad Mahmoud is the corresponding author (8 December).
- [ ] The CRediT roles were drafted from the Git history on 8 December. Each author checks theirs, and adds *Writing - review and editing* after rewriting part of the paper. Nour Ghannam's were updated on 9 December for the revision after Seif's review (luck check, repeated analyses, re-run case studies and simulations, paper revision); commit that work under Nour's name so the history matches.
- [ ] Each author has read, rewritten where needed and approved the text. The course expects every member to write part of the paper.
- [ ] Check every reference against its source, and every cell of the related-tools table against that tool's current documentation. A dash only means no such function was found.
- [ ] Check again whether the Scatterize "Scatterverse" view has been released, and update the date in section 1.
- [ ] If the app's number of luck-check draws or any behaviour described in section 2.2 or the limitations has changed, update the text.
- [ ] Update the test count and coverage in section 2.3 from the CI run of the release (302 tests, 97.5% on 13 December).
- [ ] Release v1.2.0 before submitting: the metadata links point to its tag.
- [ ] Retake the interface screenshot (`docs/screenshots/guide/results.png`) with v1.2.0, cropped to the verdict and curve, at 300 dpi or more, then run `python paper/make_figures.py`.
- [ ] If a case study or figure changed, run `python paper/make_figures.py` from the repository root and update the numbers.
- [ ] Count the words: at most 4000, including abstract and captions. At most six figures.
- [ ] Build the PDF and look at every page.

## Also needed outside the paper
- The journal asks for 3 to 5 highlights (at most 85 characters each) in a separate file. Suggested:
  - Runs every combination of the chosen analysis options without any code
  - Leaves out analyses that adjust or select on unsuitable variables
  - Locks the plan, with a data fingerprint, before results are shown
  - Compares a reported estimate with all admissible analyses
  - Exports a Python script that repeats each run
- The code metadata follow the journal's fixed order C1 to C9 (capsule C3, licence C4). The archive DOI is in section 2.3 and the references instead of a C10 row (review of 9 December).

## Building the PDF
The draft builds with [Tectonic](https://tectonic-typesetting.github.io/): run `tectonic multiverse-studio.tex` inside `paper`. Otherwise upload the `paper` folder to Overleaf and compile `multiverse-studio.tex`, or with a LaTeX installation run `latexmk -pdf multiverse-studio.tex` inside `paper`. The class `elsarticle` is included in both.
