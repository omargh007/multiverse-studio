# Project status

**Last updated:** 2026-12-12 (evening)
**Presentation:** about 7 December 2026

New to the work? Read **Pick up here** first. Update this file when you finish a task: tick it off and move it to Done.

## Pick up here
**13 December.** Decided: release **1.2.0** directly (it contains everything in 1.1.0, which is not published on its own). `main` is at 1.2.0 with the paper, links and test count updated (302 tests, 97.5%). The `v1.1.0` tag that Imad pushed is not used: do not publish a release from it.

**13 December, later (Dr. Sk's last two comments).** Done in the paper only: the *Usability study* subsection, its ethics sentence and the Brooke SUS reference were removed (the study stays a course-only task, item 4 below), and the Figure 2 caption now says the verdict counts analyses significant in the typical direction (none) and that the orange points are significant in the opposite direction. **Queued for 1.2.1 (Imad, optional):** make the app and PDF report say "N significant in the typical direction, M in the opposite direction" instead of "0 are significant" (`gui/app.py` near the verdict line, `io/export_pdf.py`, `core/inference.summarize`). Not done in 1.2.0 because the release is out and the paper screenshot shows the current wording.

**What's next, in order:**
1. **Omar:** release v1.2.0 (steps below) and get the DOI.
2. **Team: confirmed 13 December (Omar, for the team)** the two additions to `core/types.py` (CLAUDE.md rule 6): `GuardrailAnswers.could_affect_y` (common-cause rule) and `DecisionKind.INTERACTION` (interaction terms). Both were tested and improved the results (see the tasks below).
3. **Omar, after the release:** DOI into the paper, `CITATION.cff` and the README; rebuild the paper PDF, the slides and the zip; submit.
4. **Usability study (task 1):** on the 1.1.0 app (the key and the Excel comparison are written for it), with real participants, after the instructor confirms in writing that it needs no ethics review. Course report and slides only.
5. **Slides:** `presentation/source/build.js` lines 137, 138, 194, 208, plus the interaction results; the user-guide screenshots.

### Omar: release v1.2.0 (nothing else needs doing first)
1. Push everything and wait for CI (Windows, Linux, macOS) to go green.
2. Check zenodo.org: *GitHub* page, the switch for `omargh007/multiverse-studio` is **On**.
3. GitHub > *Releases* > *Draft a new release*: create a **new tag `v1.2.0` on `main`**, title `v1.2.0`, notes from the 1.2.0 section of `CHANGELOG.md`, *Publish*. Ignore the old `v1.1.0` tag.
4. Wait for the `release.yml` run to go green and check pypi.org/project/multiverse-studio shows 1.2.0.
5. Open the v1.2.0 entry on Zenodo, copy its DOI (not the old 10.5281/zenodo.24984745) and send it to Imad.

### Omar: after the release (needs the new DOI), then submit
1. Put the DOI in the paper (the `ZENODO-DOI` blank, reference 22; see `paper/placeholder.md`), the `doi:` line of `CITATION.cff` and the README line about the archived release.
2. Rebuild the paper PDF from `paper/multiverse-studio.tex` (`tectonic multiverse-studio.tex` in a copy of `paper/`). Check that no `[ZENODO-DOI]` is left and that `pytest tests/docs` passes. The text is close to the 4,000-word limit, so cut something before adding anything.
3. Rebuild the submission zip and the slides. Both still show 1.0.0 and the old numbers. The numbers now are: 302 tests, 97.5% coverage; collider 51% against 5% significant (8% before the common-cause rule); hurricanes 28 distinct of 48; fertility 140 distinct of 210 per group.
4. Retake the user guide screenshots in `docs/screenshots/guide/` if the app looks different (they show the 1.0 numbers). The paper's Figure 2 screenshot is already new (`docs/screenshots/paper-results.png`).
5. Submit the paper. Update this file and tick things off.

### Imad: three tasks to do and report on (start as soon as Omar has pushed)
From Dr. Seif's review. These are tasks, not options: the team does all three and checks the results together when Imad is done. Do them one at a time. The rule for each: **run the experiment, look at the results, and keep the change only if it helps and breaks nothing.** If it makes the app, the case studies or the paper worse, go back to the released v1.1.0 (`git checkout v1.1.0` or delete the branch) and say in this file what you tried and what happened.

How to work: make a branch per experiment (for example `common-cause-rule`) from `main` at the release commit (the `v1.1.0` tag will point to the same commit). Do not touch `main` until you have decided. Before keeping a change, run the checks in `CLAUDE.md` (ruff, pytest with coverage), re-run both case studies and the simulations, and compare the numbers with the ones in the paper and the README. A kept change means a new version (1.2.0), a new release and a new DOI, and the paper, slides and zip must be updated with the new numbers. `CLAUDE.md` rules 6 and 7 apply: the team agrees before the shared types or the model families change.

1. **Timed usability study (app against Excel).** Run it with the materials in `docs/usability/` (protocol, task sheets, scoring script). Use codes only, never names; the repository is public. For the course report and the slides only: the paper cannot use human data without a written LAU IRB exemption obtained before the sessions (see the ethics statement). Ask the instructor to confirm in writing that this course study needs no ethics review. If the results are bad (the app is slower or scores lower than Excel), report them anyway in the course report and say why.
   - **Run it on version 1.1.0** (12 December). From 1.2 the fairness step asks a fourth question; answered correctly for set A, it marks study hours as a common cause, leaves out ways 1 and 3 and shows 0% instead of the key's 2 of 4. The leader guide and README now say to use 1.1.0, so the key and the Excel comparison stay valid.
2. **Interaction terms** (for example `y ~ x * z`). Doctor's reason: the original fertility and hurricane claims rest on interactions, so with them the app could test those claims directly. It touches `core/types.py`, `core/models.py`, the luck check (`core/inference.py`), the guardrails (an interaction with a bad control is a bad control), the choices step in the app and the exports. Judge it by: can the fertility study reproduce the original interaction result, and does the interface stay simple for a non-programmer. If it makes the plain-language screens harder, drop it.
   - **Done 12 December, kept (Imad).** An optional "Does the effect depend on something else?" at the top of *Analysis choices* (folded away, answered "No" by default; first tried in the question step, but that block folds away before most users see it). One column, one product term; the estimate is the interaction (D-20), merged (#34). Judged by the two tests set: **the fertility study reproduces the original interaction through the app** (F(1, 299) = 8.21, p = 0.004; 91 of 210 significant, all positive; 10 of 15 runs consistent, the fragile ones are fertility rules F5, F4 NMO3 and F3 NMO2), and **the interface stays simple** (one folded question; the verdict says "change in the effect of X on Y when Z = a rather than b"). Hurricanes, Jung et al.'s femininity-by-damage claim: all 8 runs fragile; with damage in dollars only 4 of 112 distinct analyses are significant and all drop the two deadliest storms (unfair: selection on the outcome). Checked in the app, light and dark. `core/types.py` gained `DecisionKind.INTERACTION`: **teammates, please confirm (CLAUDE.md rule 6).** The paper is at exactly 4,000 words after this change (an aside about the repeats was cut).
   - Still to do when 1.2.0 is released: slides (the method slide and the case-study slides could show the interaction results), user-guide screenshots.
3. **Common-cause rule.** Doctor's reason: if a variable is a common cause of the factor and the outcome (answers "before the factor" and "could cause the outcome"), analyses that do not adjust for it should also be marked unfair. The hidden-common-cause simulation shows the cost of leaving it out (24% significant where the truth is zero). Change `core/guardrails.py` and its decision record (D-6). Judge it by: the simulations (all five scenarios, 200 seeds), both case studies and the hidden-common-cause example. Keep it only if it removes false findings without leaving too few analyses to judge; if the verdicts in the case studies become unreadable or most analyses are marked unfair, go back.
   - **Done 12 December, kept and merged (Imad).** With the three existing questions the rule failed the test: every "before the factor" variable became a required common cause, so the mediator simulation and the fertility NMO3 runs had **no** fair analysis left and about three quarters were unfair elsewhere. Kept instead: a fourth question, "Could it affect the outcome?"; only before-the-factor + affects-the-outcome + caused-by-neither variables are required. 200 seeds: hidden common cause 27% significant becomes 6% (typical 0.29 becomes 0.00), collider 0.00 and 5%, mediator 3.33 (truth 3.4), real effect unchanged; fewer analyses stay fair (hidden common cause 33 of 48 distinct, mediator 11 of 47). Both case studies keep every number and label (only the fertility plan fingerprints changed). Files saved with 1.1.0 open unchanged. Details and table: D-6. Paper, user guide and CHANGELOG updated. `core/types.py` gained `GuardrailAnswers.could_affect_y` (default "not sure"): **teammates, please confirm (CLAUDE.md rule 6).**
   - Done 12 December: `CLAUDE.md` quick-try, `presentation/demo-script.md` and `presentation/source/rehearse.py` give four answers (rehearsed against 1.2: 48 of 270 fair, 222 left out, none of the fair ones significant; the script keeps the 1.1.0 numbers too).
   - Still to do for this change when 1.2.0 is released: the slides (`presentation/source/build.js` lines 137 and 138 say "three questions", lines 194 and 208 say the guardrails change nothing for a common cause; new numbers above), the user-guide screenshots of the fairness step, the paper's test count line (section 2.3, "For version 1.1.0, 280 automated tests").

### Done on 11 and 12 December
- Luck check by bootstrap under the null (D-17); repeated analyses counted once (D-18); negative binomial regression (D-19). Both case studies re-run.
- Paper follows the doctor's review: Tk choice explained (section 2.1, with the instructor's approval of 25 November), metadata C1 to C9, ethics statement (no data from people are reported), AI tool named, Nour's roles, test count and coverage, macOS now in CI and passing, a readable results screenshot (Figure 2), the 90% cut-off checked (`examples/fertility/threshold_sensitivity.py`), verdict stability across 20 seeds (`examples/simulations/seed_stability.py`).

### Things that do not help us (read before answering questions about them)
- **Negative binomial on the hurricane data:** linear on log(deaths + 1) finds no significant analysis (the main result). Negative binomial finds 8 of 28 (rating) and 4 of 28 (female or male name); Poisson finds all 28. So the answer depends on the model, which the app cannot vary inside one multiverse. The app's luck check calls the negative binomial runs "consistent" (p = 0.002, 0.026), but shuffling the factor gives p = 0.43, so that label should not be trusted on these data. The paper reports only the shares significant; `examples/hurricanes/README.md` has the full table and the caveat.
- **The luck check for count and yes/no models** assumes the model without the factor describes the data (D-19). It was checked on simulated data (9% false alarms at a nominal 5%, 80 data sets), not on real data.
- **Sampling:** when the app runs only a sample of the analyses the verdict can change. With no real effect, 1 of 20 seeds gave "mixed" instead of "fragile" (paper, section 2).
- **Fertility case study:** counting repeats once changed the labels; the paper reports the corrected table.
- **Not done from the doctor's review:** the timed usability study (no participants, no IRB exemption), the macOS app window itself (CI runs the tests, not the window).
- **Usability evidence is thin:** three informal sessions (two SUS scores, 72.5 and 30; the third had none), kept in `docs/usability/` but not in the paper. The simulated sessions are labelled as not user data.
- **The course brief asked for Tkinter;** we use Streamlit in a pywebview window (D-8). Explain it in the course report as well as the paper.
- **Small open items:** the LICENSE copyright line says "Multiverse Studio Team"; the SoftwareX template was checked against the journal's published article, not the template file.

Last work (8 December): version 1.0.0 prepared with automatic PyPI publishing; the paper's required parts filled (authors, affiliation, draft CRediT, contact email, declarations, usability, acknowledgements); usability study cut to app versus Excel; slides 1, 10 and 13 and the demo script updated; the `.exe` rebuilt at v1.0.0 (pull requests #29 and #30). Earlier the same day: the app in its own window plus the `.exe` (#28), a session leader guide (#26), two walkthroughs with real users (#27). Later: a third walkthrough (P3, computer science student, set B, no SUS). Check `git log origin/main` and `gh pr list` for anything newer.

**What is left.** Decided 8 December: finish only what the brief requires. Everything below needs a person; the code, tests and docs are done.

1. **Release v1.0.0: done 8 December.** Published on GitHub, PyPI (pypi.org/project/multiverse-studio) and Zenodo (DOI 10.5281/zenodo.24984745); the DOI is in the paper, `CITATION.cff` and the README. Left over: change the release line on slide 10 and move the `[1.0.0]` date in `CHANGELOG.md` only if the release day differs. The steps used, for the record:
   1. **PyPI** (any member, about 3 minutes): on pypi.org, *Your account > Publishing > Add a new pending publisher*, GitHub tab: project `multiverse-studio`, owner `omargh007`, repository `multiverse-studio`, workflow `release.yml`, environment empty.
   2. **Zenodo** (Omar, the repository owner, about 2 minutes): zenodo.org, *Log in with GitHub*, account menu *GitHub*, switch `omargh007/multiverse-studio` **On**. It must be on before the release, or no DOI is made.
   3. **GitHub release**: *Releases > Draft a new release*, tag `v1.0.0`, title `v1.0.0`, notes from `CHANGELOG.md`, *Publish*. `.github/workflows/release.yml` then uploads to PyPI; check the Actions tab and pypi.org/project/multiverse-studio.

   Afterwards: put the DOI in the paper (`ZENODO-DOI`), the `doi:` line of `CITATION.cff` and the README; fill `PYPI-RELEASE` in the paper; change the release line on slide 10 (`presentation/source/build.js`, then rebuild as its first lines say); move the `[1.0.0]` date in `CHANGELOG.md` to the release day. Optionally attach `dist/Multiverse Studio.zip` (build it with `packaging/multiverse-studio.spec`) to the release.
2. **Paper, team checks** (`paper/placeholder.md`):
   - Authors are alphabetical by family name; change the order if you agree on another. Omar AlGhadban is the corresponding author (omar.alghadban@lau.edu, also the support address; changed on 13 December from Imad's Gmail: the review asked for a university address, and Omar's LAU address is the one used to log in to Zenodo).
   - Each author checks their CRediT roles (drafted from Git) and adds *Writing - review and editing* after rewriting part of the paper. Git history is graded per person.
   - Read the declaration before the references, make it true, and delete its blank.
   - Rebuild the PDF (`paper/placeholder.md`, *Building the PDF*) and copy it to `multiverse-studio-paper-draft.pdf` beside the repository.
3. **Presentation**: agree who is Speaker 1, 2 and 3 in `presentation/demo-script.md`, then rehearse the demo once with a stopwatch on the presenting laptop (setup steps are at the top of the script). Slide 1 already lists the three names.
4. **Usability**: nothing to do unless you want timed sessions. Decided 8 December to report the informal sessions (three people; SUS 72.5 and 30 from the first two); on 10 December they were removed from the paper for lack of IRB review, but slide 10 and the demo script still mention them. For timed sessions, follow `docs/usability/README.md` (app versus Excel only) and `leader-guide.md`.
5. *Optional, skip if short of time:* the wording the real users stumbled on (P1 read "Consistent" as "it worked"; P2 asked which verdict to trust); new screenshots for the guide, slides and paper; the real-data table in the paper; research features R1 to R5.

**How the work is done**
- One task at a time. Test it, summarise it, then ask before pushing or merging. Merge only when all 12 checks pass (6 jobs, run for the push and for the pull request).
- Ask when something is unclear or a choice changes how the app behaves. Decisions already taken are in `docs/decisions.md`.
- Every change updates this file and `CHANGELOG.md`. A change to the workflow, a feature, on-screen wording, a number or a limitation also updates `docs/user-guide.md`, `paper/multiverse-studio.tex` and the presentation (below).
- Look at interface changes in the running app, light and dark.
- Follow the hard rules in `CLAUDE.md`. The statements before the paper's references are required by the journal: keep them.

**Kept outside the repository**, on one team laptop in the folder that holds the repository. They are not on GitHub, so ask for them if you do not have them.

| File | What it is |
|---|---|
| `presentation/multiverse-studio-slides.pptx`, `demo-script.md`, `backup/` | slides (15 minutes, three speakers), the timed demo and fallback pictures |
| `presentation/source/` | `build.js` rebuilds the slides and `rehearse.py` walks the demo. If the slides no longer match `last-build.sha256`, someone edited them by hand: edit that file and do not rebuild over it |
| `multiverse-studio-paper-draft.pdf` | built copy of the paper; rebuild it after changing `paper/` |
| `verdict-rule-note.md` | note to the teammates about item A (merged 7 December) |
| two course documents | the project brief and the extra information |

**Waiting on people**
- **Now:** three people took part informally on 8 December (app SUS from two, in `walkthroughs.md`); `docs/usability/results.csv` is still empty (no task times).
- **Teammates:** read and rewrite the paper (each member writes part). The team has confirmed the additions to `core/api.py` (`level_decision`, `control_candidates`, `controls_decision`, `option_effects`, the `controls=` argument of `suggest_decisions`, `summarize_without_guardrails`) and decisions D-14, D-15 and D-16.
- **Instructor:** whether metadata items C9 and C10 are still wanted; whether the 15 minutes include questions.
- **Team, before the study:** switch on Excel's Analysis ToolPak, fill names and dates in `consent.md`.
- **Team, before submitting or presenting:** speaker names on slide 1, the blanks in `paper/placeholder.md`.
- **Repository owner:** connecting Zenodo probably needs the owner's account.

**Small stale text**: fixed on 8 December (README note, novelty paragraph, D-16, CLAUDE.md).

## Where we are
The software works end to end and is tested. CI is green on Windows and Linux with Python 3.10 and 3.12. Coverage is about 98% across 271 tests. On seven real public datasets the verdicts match the published answers (table **Real-data test**).

What is left is mostly **evidence and release work**: the usability study, the PyPI and Zenodo release, finishing the paper, and rehearsing the presentation. Of the known bugs only 27 (small wording) is open.

## Done
- [x] Repo, packaging (`pyproject.toml`), MIT license, CITATION.cff, CHANGELOG, CI on Windows and Linux with a 70% coverage gate
- [x] Core engine:
  - column profiling and model choice
  - suggested choices
  - specification grid with a cap and seeded sampling
  - runner with progress and cancel
  - verdict plus permutation test
  - decision importance
- [x] Novel features:
  - causal guardrails, covering controls and subsets
  - blind mode with a SHA-256 plan lock that includes a fingerprint of the data file
  - cherry-pick check
- [x] Teaching simulator with 5 scenarios that have a known true effect (used as the GUI examples and as ground-truth tests)
- [x] Exports: runnable reproduction script, JSON report with environment capture, save and reopen an analysis (`.msession`)
- [x] Auto-written methods and results paragraphs
- [x] Streamlit interface (plan beside evidence), light and dark mode, text size for projectors
- [x] Charts: specification curve (clickable) and decision importance, with a palette checked for colour-blind safety
- [x] Docs: architecture, decisions D-1 to D-15, PRODUCT.md, DESIGN.md, README with screenshots, short user guide (`docs/user-guide.md`)
- [x] Novelty search: SoftwareX, JOSS, PyPI, GitHub, jamovi/JASP (`docs/planning/novelty-search.md`)

## Done since 24 November
- [x] Item A (7 December): the app starts the luck check at 500 shuffles, the number D-2 defines (`gui/state.py`), with the guide, paper and changelog. A full run of the demo example takes about 273 s at 500, so the demo script now sets **Luck check** to 100 under **Run settings** and says why; the backup slide's note was rebuilt to match.
- [x] Interface rebuilt with Streamlit (plan beside evidence), approved by the instructor on 25 November 2026 (D-8). Tests: 113, coverage about 98%.
- [x] PDF report (`io/export_pdf.py`) behind the **Save .pdf** button, checked by running the app in light and dark mode.
- [x] Usability study kit (`docs/usability/`): protocol, consent, task and help sheets, SUS, two checked datasets with an answer key, and a scoring script. The Excel steps were run in Excel and give the key's numbers.
- [x] PSPP added as a second comparison tool: help sheet, data-file script and separate scoring. PSPP 2.1.3 gives the key's numbers; the help sheet's clicks still need one practice run.
- [x] Bug fixed: blind mode claimed a plan was locked before results were viewed when they had already been seen (bug 3 below).
- [x] Bug fixed: a two-word column's direction was decided silently; the app now asks and names it (bug 1 below, decision D-9). Adds `api.level_decision`; `core/types.py` unchanged.
- [x] Bug fixed: Excel, semicolon, decimal-comma, Windows-1252 and UTF-16 text files now load (bug 8 below), checked with files saved by Excel.
- [x] Bug fixed: the cherry-pick check ignored direction (bug 14 below, decision D-10).
- [x] Bug fixed: the Display (text size) button could not be clicked (bug 15 below), checked with a real mouse click at three window widths.
- [x] Bug fixed: analyses were called fair before any fairness question was answered (bug 16 below).
- [x] Case study 1, hurricane names (`examples/hurricanes/`): adapted re-analysis of Jung et al. (2014) after Simonsohn et al. (2020). None of 96 analyses is significant. No negative binomial or interaction terms, so the original interaction claim is not tested. Data from the R package `multiverse` (GPL-3).
- [x] Case study 2, fertility and religiosity (`examples/fertility/`): adapted re-analysis of Durante et al. (2013) after Steegen et al. (2016), as separate effects for single and partnered women (no interaction terms). Directions mostly stable; 19 of 210 (single) and 78 of 210 (partnered) significant, 14 and 40 of 140 once repeated analyses are removed. Three of 30 run labels change from consistent to fragile without the repeats.
- [x] Bug fixed: a reopened analysis showed old results over changed data (bug 4 below, decision D-11). A changed file with the same name now gets its own copy. Checked in the app in light and dark mode.
- [x] Short user guide (`docs/user-guide.md`), required by the course brief. Its example was followed step by step in the app, and a test checks its pictures and on-screen labels.
- [x] First draft of the paper (`paper/`): journal template, five figures made by `paper/make_figures.py`, a related-tools table and a check on simulated data with known answers over 200 seeds. A test checks its limits, blanks, references and numbers. Builds to PDF; not yet reviewed by the authors.
- [x] Bug fixed: fairness answers carried over to a different question (bug 24 below, decision D-12). Checked in the app.
- [x] Bug fixed: models with no finite estimate counted as results (bug 5 below, decision D-13).
- [x] Bug fixed: a yes/no outcome stored as 1 and 2 (or other numbers) stopped every analysis (bug 7 below, decision D-9). Checked in the app in light and dark mode.
- [x] All remaining bugs fixed on 3 December (2, 6, 9 to 13, 17 to 23), each reproduced first and given a regression test. Bugs 2 and 11 needed decisions: D-14 and D-15, confirmed by the team. Checked in the running app.
- [x] **Before and after the fairness check** (8 December): when unfair analyses are left out, a card under the verdict shows the result with every analysis next to the result with fair ones only, and says whether leaving them out changed the answer. On the Collider trap example: Consistent (67% significant) before, Fragile (0%) after. Adds `api.summarize_without_guardrails`. Checked in the running app; still to look at in light and dark mode.

Four **simulated** walkthroughs were run on 28 November. They are not user tests. Walkthroughs with real users started on 8 December (`docs/usability/walkthroughs.md`), with app SUS scores but no timed sessions yet.

## Found while preparing the study (do these before the first session)

| # | Task | Notes |
|---|---|---|
| A | ~~False "fragile" verdicts~~ **Done 7 December**: the app starts at 500 shuffles; the demo uses 100 for time | With 100 shuffles a clear real effect was labelled fragile in 4 of 22 simulated cases (0 of 22 with 500), and a very strong yes/no effect with 3 analyses gave p = 0.069 at 100 and 0.032 at 500. Using the median effect instead was tested and rejected: it called 20 of 24 vanishing effects consistent. |
| B | ~~"Which choice matters most?" wording~~ **Done 8 December** | It says a choice "changes the answer most" even when every analysis agrees. Affects the app and the PDF report. |
| D | ~~Ethics answer~~ **Done 8 December** | The instructor said this small course project needs no ethics approval. Recorded in `docs/usability/README.md`. |

## Bugs found on 28 November and 4 December (fix order, one pull request each)

Every listed bug is fixed. D-14 and D-15 were decided while fixing bugs 2 and 11 and are confirmed by the team.

| # | Bug | Effect | State |
|---|---|---|---|
| 3 | Blind-mode claim after results were seen | False statement in exports | Fixed |
| 1 | Text yes/no factors are coded alphabetically, with no hint which level counts as 1 | Effect can come out reversed | Fixed |
| 8 | Semicolon, comma-decimal, cp1252 and BOM CSV files | Columns unusable or file refused | Fixed |
| 4 | A reopened analysis does not check that the data file is unchanged | Old results shown for new data | Fixed |
| 5 | Perfect separation in logistic counts as a valid analysis | Absurd estimate enters the median | Fixed |
| 7 | A yes/no outcome stored as 1/2 | Every analysis fails | Fixed |
| 6 | An ID column is offered as a thing to keep equal | Wrong suggestion | Fixed |
| 2 | Log and raw versions of the factor are pooled in one median | Mixes two scales; needs a design decision | Fixed (D-14, confirmed) |
| 9 | Same column used as subgroup and control | Some analyses fail | Fixed |
| 10 | Cancel during the luck check | Page freezes about 10 s | Fixed |
| 11 | Whole-number scores always get Poisson, with no override | Wrong model, needs a decision | Fixed (D-15, confirmed) |
| 12 | `.xls` accepted without its reader; "95% interval" ignores alpha; large files load on the main thread | Minor | Fixed |
| 13 | Choice rows under the chart overlap when there are only two or three | Labels unreadable | Fixed |
| 14 | Cherry-pick check ignores direction | Wrong verdict on a reported result | Fixed |
| 15 | The Display (text size) button cannot be clicked | Projector text size unusable | Fixed |
| 16 | "N of N analyses are fair" before any fairness question is answered | False reassurance | Fixed |
| 17 | Cherry-pick result disappears after Run again | Looks broken | Fixed |
| 18 | Saved script: no record of a post-result change; absolute data path; no data | False claim; hard to share | Fixed |
| 19 | Switching light or dark leaves headings invisible until a click | Unreadable for a moment | Fixed |
| 20 | Partial fairness answers name the wrong role | Misleading label | Fixed |
| 21 | "Nobody, not even you, can change the analysis" is not true | False claim | Fixed |
| 22 | Curve position and "Analysis #" numbers differ | Wrong analysis read | Fixed |
| 23 | On screen, a subgroup choice whose options use different columns labels every row with the first column ("Group status_R1: Rule R2") | Misleading label | Fixed |
| 24 | Changing the question keeps the fairness answers given for the old one, and they can be confirmed unchanged | Wrong analyses left out or kept | Fixed |
| 25 | A row-name column (`rownames`, `Unnamed: 0`, `...1`) is offered as a thing to keep equal | Effect hidden: birth weight, smoking -284 g became -2 g | Fixed |
| 26 | "Things to keep equal" is the first four usable columns in file order, nested. An unfair column early in the chain makes every richer set unfair, and key confounders further right are never offered | Too few fair analyses, or the important control missing | Fixed with option (a): the user picks the columns and their order (up to six). Option (b) not done |
| 27 | A 0/1 factor without words is described as "for each one-unit increase in smoke", and a linear outcome as "points of bwt" (grams) | Awkward wording | Fixed |

Numbers 1 and 3 to 8 were reproduced a second time. Number 2 and 9 to 10 were reproduced by the reviewer only. Numbers 14 to 22 came from the simulated walkthroughs (`docs/usability/simulated-walkthroughs.md`) and were reproduced. Number 23 was seen while reopening case study 2. Number 24 was found while fixing bug 4 and reproduced. Numbers 25 to 27 came from the real-data test on 4 December (below).

## Real-data test (4 December)
Seven hypotheses on public datasets with a known answer, run with the app's suggested choices, all ticked, a 100-shuffle luck check and the fairness answers a careful researcher would give. H1 was also run in the app itself by uploading the CSV.

| # | Data | Question | Known answer | App verdict | Right? |
|---|---|---|---|---|---|
| H1 | Birth weight (Hosmer & Lemeshow, n = 189) | Does smoking lower birth weight? | about -280 g (unadjusted), -350 g adjusted | Before fix: mixed, median -59 (bug 25). After fix: mixed, median -255. With age, weight, race, hypertension, uterine irritability and premature labours kept equal, every analysis on everyone gives -270 to -400 | Size right after the fix; "mixed" comes from small race subgroups and from bug 26 |
| H2 | California schools (Stock & Watson, n = 420) | Do bigger classes lower test scores? | -2.28 raw, about -1 with English learners and lunch | Consistent, median -1.10, -2.45 raw down to -0.60 with income | Yes |
| H3 | Tips (n = 244) | Do smokers tip differently? | No effect | Fragile, 0% significant | Yes |
| H4 | Tips | Do bigger bills get bigger tips? | Strong positive | Consistent, 100% significant | Yes |
| H5 | mtcars (n = 32) | Does a manual gearbox raise mileage? | +7.2 raw, gone once weight is kept equal | Fragile, but weight was never offered (bug 26) | Verdict right, for an incomplete reason |
| H6 | Spector & Mazzeo (n = 32) | Does PSI teaching raise grades? (logistic) | +2.38, p = 0.03 (Greene) | Consistent, +2.379 with GPA and TUCE, exactly Greene's number | Yes |
| H7 | Affairs (Fair 1978, n = 6,366) | Do happier marriages have fewer affairs? | Strong negative | Consistent, 100% significant | Yes |

**Bug 26:** option (a) is done: the user chooses which columns go into the "keep equal" list and in what order. Option (b), rebuilding the sets without unfair columns after the fairness answers, is not done. The scripts are kept outside the repository.

**Explainability (added 4 December):** under "Which choice matters most?", **What each choice does** lists, for every option, the fair analyses that used it, their typical effect and how many are significant, with one plain sentence per choice (`api.option_effects`). On mtcars with weight kept equal it says the manual-gearbox effect almost disappears (+7.24 to -0.02). Also in the PDF report.

## To do (priority order)

| # | Task | Notes |
|---|---|---|
| 3 | **Case study 3 (optional): collider trap simulation** | The simulator shows a false effect without guardrails (−1.66, 65% significant) and none with them (+0.19). This is a strong demo. See D-6. |
| 4 | **Usability study** (kit ready, sessions not started) | Real participants decided 28 November (at least 3 to 5; the kit and plan ask for 5). **Invite them now.** Bugs 14 to 16 are fixed and no ethics approval is needed (8 December), so sessions can start once PSPP has had one practice run. Follow `docs/usability/README.md`; results go in `docs/usability/results.csv`. |
| 5 | **Release** (version 1.0.0 set, 8 December) | Publishing is automatic: `.github/workflows/release.yml` uploads to PyPI when a GitHub release is published. Once, before the first release: (1) on pypi.org, under *Your account > Publishing*, add a **pending publisher**: PyPI project `multiverse-studio`, owner `omargh007`, repository `multiverse-studio`, workflow `release.yml`, environment left empty. (2) The repository owner signs in to zenodo.org with GitHub and switches on `omargh007/multiverse-studio` under *GitHub*. Then make the release: GitHub > Releases > *Draft a new release*, tag `v1.0.0`, title `v1.0.0`, notes from CHANGELOG, *Publish*. Afterwards fill `PYPI-RELEASE` and `ZENODO-DOI` in the paper and the `doi:` line in `CITATION.cff`. |
| 6 | **Windows `.exe`** (built 8 December, rebuilt at v1.0.0) | `packaging/multiverse-studio.spec` builds `dist/Multiverse Studio/` (about 330 MB, zip it to share). The app opens in its own window. Tested on the build laptop: the study task (set A) gives the answer key's numbers. **Still to do:** try it on a laptop without Python, and attach the zip to the GitHub release. |
| 7 | **Paper: finish the draft** | Draft in `paper/` (journal template, LaTeX). Fill every blank listed in `paper/placeholder.md` (authors, release identifiers, usability results, declarations), and have all three authors rewrite and check it. It builds with Tectonic (14 pages); not tried in Overleaf. The current journal template has metadata items C1 to C8; the course brief lists C1 to C10, so ask the instructor. |
| 8 | **Slides and demo: rehearse** | First version made on 29 November: 13 slides (11 plus 2 backups) and a timed run sheet, kept outside the repository. Fill in the speaker names, rehearse on the presentation laptop and update the usability line if sessions happen. Update the slides and demo script with every change to the workflow or features. |
| 9 | ~~Final novelty re-check~~ **Done 8 December** | Scatterize "Scatterverse" (GitHub njvack/scatterize issue #65) is still open, with no release since February 2026. The paper's date is updated. |

## Features to build next (research extensions)
Ideas that would turn the software paper into a research contribution. Not started; the team chooses which to take on. Ranked by value for the paper.

| # | Feature | What it adds | Why it matters | Effort |
|---|---|---|---|---|
| R1 | **Choice fragility index** | The smallest number of analysis choices that must change for the result to lose significance (or flip direction), e.g. "your result holds unless you change 3 of your 4 choices". Computed on the grid the app already runs: distance from each significant analysis to the nearest non-significant one. Shown in the verdict, the PDF and the script. | New measure, after the Fragility Index used for clinical trials (Walsh et al., 2014), applied to analysis choices for the first time as far as we know. One number a non-statistician understands. | About 1 day |
| R2 | **Simulation study: do guardrails prevent false claims?** | Thousands of simulated datasets with a known truth (confounders, mediators, colliders, sample sizes from 50 to 2,000, effect sizes from 0). For each: the verdict with an ordinary multiverse and with guardrails. Report false "consistent" rates, missed real effects and error of the typical effect. | Turns "guardrails help" into a measured result for the paper's abstract, e.g. "false robustness claims fell from X% to Y%". The simulator (`core/simulate.py`) already exists; the work is running it at scale and making the figures. | 1 to 2 days |
| R3 | **Hidden-cause check (E-value)** | For each analysis, how strongly a cause that is not in the data would have to be linked to both factor and outcome to explain the effect away (VanderWeele & Ding, 2017). Typical value shown next to the verdict. | Answers the app's main stated limitation (unmeasured causes) with an established, widely cited method; new inside a multiverse tool. | About 1 day |
| R4 | **Re-check published claims (meta-science)** | Run the app on 20 to 30 published studies with open data and report how many findings are consistent, depend on choices or are fragile. | A stand-alone research paper of findings, beyond the software paper. | Weeks; after the presentation |
| R5 | **Rebuild the "keep equal" sets after the fairness answers** (bug 26, option b) | Drop unfair columns from the nested sets instead of marking every richer set unfair. | Keeps more fair analyses when an unfair column was picked early. | Half a day |

## Known limitations (say these honestly in the report)
- English only.
- Linear, logistic, Poisson and negative binomial models only (D-19). No mixed or panel models, no interaction terms.
- Data must be one row per case.
- Text files that are neither UTF-8, UTF-16 nor Windows-1252 (for example Arabic Windows-1256) load with garbled letters; save them as UTF-8.
- Guardrails depend on the user's answers about causal order.
- Blind mode proves the plan was locked before results were shown, but a determined user could start a new session. Any re-lock after seeing results is recorded in the session notes and shown in the exports.
- The data fingerprint is checked when the app reopens an analysis. The exported script does not check it.
- The luck check (bootstrap under the null, D-17) refits every analysis for every draw, so it is slow for very large logistic, Poisson or negative binomial multiverses. The GUI defaults to 500 draws; choosing fewer is faster but can label a real effect fragile.
- Repeated analyses are found only when they use exactly the same rows and columns. Two analyses that differ only in a column that carries the same information (a copy of another column, say) are counted twice.
