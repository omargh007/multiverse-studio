# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).


## [1.2.0] - 2026-12-13
Adds a field and a value to `core/types.py` (`GuardrailAnswers.could_affect_y`, default "not sure"; `DecisionKind.INTERACTION`). Includes everything in 1.1.0 below, which was never published on its own.

### Added
- **Does the effect depend on something else?** (interaction terms, D-20, from Dr. Seif's review). An optional question at the top of *Analysis choices*: pick a column (a number or two values) and every analysis estimates how much the effect of X grows with it, the X-by-column interaction. The verdict, the curve, the luck check (which removes only the interaction), the methods text, the PDF report and the script all follow. The column is asked about in the fairness step, so an interaction with a bad variable is unfair. Through the app, the fertility case study now reproduces the published interaction test (F(1, 299) = 8.21, p = 0.004; 91 of 210 data sets significant) (`examples/fertility/interaction.py`), and the hurricane study tests Jung et al.'s femininity-by-damage claim: no run is robust, and with damage in dollars the only significant analyses drop the two deadliest storms (`examples/hurricanes/interaction.py`). `DecisionKind.INTERACTION`, `api.moderator_decision`, `api.moderator_candidates`.
- **Common causes must be kept equal** (D-6, from Dr. Seif's review). The fairness step asks a fourth question, "Could it affect the outcome?". A variable that comes before the factor, could affect the outcome and is caused by neither is a common cause: analyses that do not keep it equal (or look at one of its groups) are left out as unfair, like those that keep a mediator or collider equal. Over 200 simulated data sets with a hidden common cause and no real effect, the share of significant analyses fell from 27% to 6%. Fewer analyses stay fair: with a mediator, 11 of 47 distinct analyses on average (25 before). "Not sure" requires nothing, so analyses saved with 1.1.0 open with the same results and the same plan fingerprint. `api.is_fair` checks one analysis.

### Changed
- A common cause is labelled "Must be kept equal". A variable that comes before the factor but has no answer to the fourth question is "Kept, but flagged" instead of "Fair to keep equal".
- The verdict's note, the plan summary, the methods text and the PDF report name the common causes that analyses were left out for.
- The paper's simulation figure and its paragraph were run again with the rule; the two case studies keep their results.

## [1.1.0] - 2026-12-12
Changes after the review of 9 December 2026.

### Changed
- **Luck check:** now the bootstrap under the null of Simonsohn, Simmons and Nelson (2020) instead of shuffling the factor (D-17). The effect is removed from each analysis's own data, the rows are resampled, and every analysis is run again. Shuffling also breaks the link between the factor and the controls, so it does not test the null model the method defines. In a simulation with a correlated control both checks gave the same answers (`examples/simulations/luck_check.py`). Logistic and Poisson outcomes are drawn from the model without the factor. The old check is still available as `permutation_test(..., method="shuffle")`. The settings say "draws" instead of "shuffles". A linear run is also much faster: the fertility case study now takes about a minute instead of 30.
- The two case studies were run again. Their results now count each distinct analysis once (see below).

### Added
- **Negative binomial regression** for counts that vary more than Poisson allows (D-19). It is offered next to Poisson and linear for whole-number outcomes. Maximum likelihood with the overdispersion estimated; the luck check draws outcomes from the fitted negative binomial without the factor. In the hurricane case study Poisson called all 28 analyses significant, the negative binomial model 8 and 4.
- **Repeated analyses** are found and counted once (D-18). Two analyses repeat each other when different choices lead to the same rows and the same model. Each result carries a fingerprint (`SpecResult.analysis_key`); repeats point at the first fair copy (`repeat_of`) and stay out of the verdict, the luck check, the importance and cherry-pick checks and the curve. The app, the PDF report and the methods text say how many were found (`Verdict.n_repeats`). In the fertility case study a third of the planned analyses were repeats, in the hurricane study 20 of 48.
- `examples/simulations/seed_stability.py`: how stable the verdict is across 20 sampling seeds when only a random sample of the analyses is run.
- `examples/fertility/threshold_sensitivity.py`: re-labels the 30 fertility runs with 80%, 90% and 95% same-direction cut-offs (no label changes).
- CI: a macOS job (Python 3.12); it passes.
- `examples/simulations/luck_check.py`: compares how often the shuffle and the bootstrap luck checks call an effect when there is none and when there is a small one.

### Removed
- `examples/fertility/without_repeats.py`: the app now removes the repeats itself.

## [1.0.0] - 2026-12-08
First release.

### Changed
- "Which choice matters most?" no longer says a choice "changes the answer most" when every analysis agrees; it says every choice leads to the same conclusion, even if some move the size of the effect. In the app and in the PDF report.
- Dark mode: the text on the specification curve is now readable at once when the theme is switched, not only after the next click.
- A 0/1 factor without words is described as "for X = 1 compared with 0", and a linear outcome as a "change in" it, instead of "points of".

### Added
- **Windows app:** `Multiverse Studio.exe` runs without Python. Build it with `packaging/multiverse-studio.spec`.
- **Before and after the fairness check**: when unfair comparisons are left out, the results show the verdict with every analysis next to the verdict with fair analyses only, and say whether leaving them out changed the answer.
- **What each choice does** (explainability): for every option of every choice, the fair analyses that used it, their typical effect and how many are significant, with one plain sentence such as: With "weight" the effect almost disappears (`api.option_effects`). In the app and in the PDF report.
- A short user guide with screenshots (`docs/user-guide.md`).
- Case study 2 (`examples/fertility/`): an adapted re-analysis of the fertility and religiosity multiverse, with its data (GPL-3, kept out of the published package), locked plans, results and two saved analyses.
- Case study 1 (`examples/hurricanes/`): an adapted re-analysis of the hurricane names question, with its data (GPL-3, kept out of the published package), locked plans, results and saved analyses.
- PDF report under **Save & share**: verdict with every number explained, specification curve, decision importance, fairness answers, cherry-pick check, methods and results text, plan fingerprint and software versions.
- `gui/state.py`: a `Workbench` controller with no Streamlit import, so the whole interface workflow is unit-tested; `tests/gui/test_app.py` drives the real page with Streamlit's `AppTest`.
- Project skeleton: package layout, core API contract, CI on Windows and Linux (coverage gate 70%), MIT license, CITATION.cff.
- Core engine:
  - column profiling and model choice (linear, logistic, Poisson);
  - rule-based suggested choices (outliers, controls, subsets, transforms, missing values);
  - specification grid with a cap and seeded sampling;
  - runner with progress and cancel;
  - verdict (Simonsohn et al., 2020) with a permutation test;
  - decision importance.
- Causal guardrails: three plain questions per variable. Bad controls *and* subsets on bad variables are excluded.
- Blind mode: no result is shown until the plan is locked with a SHA-256 hash that includes a fingerprint of the data file (`blind_view` also offers an outcome-shuffled copy for previews).
- Cherry-pick check: where a reported estimate sits among the valid analyses.
- Teaching simulator with five scenarios that have a known true effect.
- Auto-written methods and results paragraphs.
- Session (de)serialisation, and export of a runnable reproduction script.
- Design tokens (light and dark) and a chart palette validated for colour-blind safety and contrast.
- Desktop GUI (CustomTkinter), a 7-step sidebar wizard:
  - load data, a saved analysis or an example with a known answer;
  - question and blind mode;
  - analysis choices with a live count and a limit;
  - fair comparisons (guardrail questions);
  - run in a background thread with a live preview, cancel and a luck check;
  - results: verdict, cherry-pick check, clickable specification curve, decision importance, ready-to-use text;
  - save and share: script, JSON report, analysis file, plan-integrity check.
- Light/dark mode, text-size setting for projectors, keyboard shortcuts.
- JSON report with environment capture; save and reopen analyses (.msession).
- Specification-curve and decision-importance figures (Matplotlib, embedded with FigureCanvasTkAgg).
- End-to-end GUI smoke test.
### Changed
- **The app opens in its own window**, like any desktop program, instead of a browser tab. It needs `pip install multiverse-studio[desktop]`; without it the browser is used as before. Closing the window stops the app.
- The luck check now starts at 500 shuffles, the number decision D-2 defines, instead of 100. With 100, a clear real effect was sometimes labelled fragile (4 of 22 simulated cases; none with 500). A run takes about five times longer; choose fewer shuffles under **Run settings** while exploring.
- **The interface is now a Streamlit app** served on localhost only, replacing the CustomTkinter desktop window (decision D-8). Start it the same way: `multiverse-studio` or `python -m multiverse_studio`; it opens in the browser.
- New layout, "plan beside evidence": the plan (data, question, choices, fair comparisons) sits in a left column and folds into one-line summaries; the evidence (progress, verdict, specification curve, what matters most, cherry-pick check, ready-to-use text, Save & share) sits on the right, so a changed choice and its effect are one glance apart.
- The specification curve is interactive (Altair): hover for details, click a dot to see that analysis and copy its code.
- Exports are browser downloads (script, JSON report, analysis file).
### Fixed
- Dark mode: a selected Yes / No / Not sure answer (and a selected analysis choice) was blue text on a blue tint and hard to read. It is now a solid blue button with white text in both modes.
- Row-name columns written by other tools (`rownames` from R and Rdatasets, `row.names`, `Unnamed: 0` from pandas or Excel, `...1` from readr) are no longer offered as things to keep equal. In the birth-weight data the rows are sorted by the outcome, so keeping that column equal hid the smoking effect (bug 25).
- Things to keep equal: choose which columns go into the list and in what order, instead of always the first four usable columns of the file (bug 26). Changing the columns keeps your ticks on every other choice. `suggest_decisions` takes `controls=[...]`, and `api.control_candidates` lists the columns that may be used.
- A yes/no outcome stored as 1 and 2 (or any two numbers other than 0 and 1) no longer stops the run: the question step asks which number is being explained.
- A yes/no model that does not converge, and a count model with an all-zero group, are listed as "could not be fitted" instead of adding an absurd effect to the typical value.
- Fairness answers no longer carry over to a different question. A new outcome or factor starts blank, and an earlier question gets its answers back.
- Reopening a saved analysis checks that its data file is unchanged. If it changed, the old results are not shown, a note records it and the plan must be run again. Loading a different file with the same name no longer overwrites the stored copy of the earlier one.
- Analyses are no longer called "fair" while a fairness question is unanswered. The fairness step, verdict, report and methods text name what was not checked.
- The **Display** button (text size) can be clicked again; Streamlit's invisible header was covering it.
- With a log-scale option for the factor or the outcome, the typical effect and the cherry-pick check use only the analyses on the original scale, and say so; signs and significance still count from every analysis (decision D-14).
- A whole-number outcome can use linear regression instead of Poisson: the question step offers **Model** with both (decision D-15).
- Keeping a variable equal while also grouping by it no longer breaks yes/no (logistic) analyses with "Singular matrix".
- **Cancel** during the luck check answers at once instead of freezing the page for up to 10 seconds.
- An old Excel file (.xls) gets a plain message saying how to save it as .xlsx or CSV, instead of a technical error.
- Interval labels follow the significance level (a 99% interval for α 0.01), in the app, the chart tooltips and the PDF.
- Loading a file or reopening an analysis shows a spinner while it is read.
- The rows under the specification curve no longer overlap when there are only two or three.
- A subgroup choice that mixes columns names the right column on each row under the curve.
- The saved script and the per-analysis code name the data file, not its full path on this computer, and look for it next to the script. **Save & share** offers the data file itself. The JSON report keeps only the file name. A change made after results were seen is noted at the top of the script.
- ID columns (a row number, or a column named like `id` or `StudentID` whose values are all different) are no longer offered as things to keep equal.
- A cherry-pick check entered before **Run again** is checked again against the new results instead of disappearing.
- A variable answered only as "caused by the factor" (or only "caused by the outcome") is no longer called a mediator (or outcome proxy) outright: the app says it may also be a collider. It is still left out.
- The blind-mode note no longer says nobody can change the analysis; it says a change after seeing results shows up as a fingerprint mismatch.
- The analysis detail under the curve names its position on the curve next to its analysis number, so position 1 no longer reads as "Analysis #197".
- The estimated-time note no longer says "Locking saves a fingerprint" after the plan is already locked.
- Switching between Light and Dark in Settings no longer leaves headings and other text in the old mode's colour (unreadable) until the next click. The app's own colours now follow the theme the browser shows.
- The cherry-pick check now looks at direction. When most fair analyses point the other way from the reported number it is flagged and the counts are stated, instead of calling the number "stronger than all" or "within the typical range".
- Text files from spreadsheet programs now load: Excel's "CSV UTF-8" (the first column name no longer starts with a hidden mark), older Windows-1252 and UTF-16 files, and semicolon or tab files that write 6,5 for six and a half.
- A two-word column (such as drug / placebo) no longer has its direction decided silently: the question step asks which word the effect is about, and the results, report, methods text, script and plan fingerprint name it. The default is unchanged (the alphabetically last word).
- Blind mode no longer says a plan was locked before results were viewed when results had already been seen: after a run without a lock, after a cancelled run that showed a preview, or after a change and a new lock. The session notes and every export record it.
- The environment record in exports now lists the Streamlit and Altair versions (it still listed CustomTkinter).
### Removed
- CustomTkinter, the Tk worker and the seven wizard pages. Tcl/Tk is no longer needed.
