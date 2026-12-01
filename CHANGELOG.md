# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).


## [Unreleased]
### Changed
- **The interface is now a Streamlit app** served on localhost only, replacing the CustomTkinter desktop window (decision D-8). Start it the same way: `multiverse-studio` or `python -m multiverse_studio`; it opens in the browser.
- New layout, "plan beside evidence": the plan (data, question, choices, fair comparisons) sits in a left column and folds into one-line summaries; the evidence (progress, verdict, specification curve, what matters most, cherry-pick check, ready-to-use text, Save & share) sits on the right, so a changed choice and its effect are one glance apart.
- The specification curve is interactive (Altair): hover for details, click a dot to see that analysis and copy its code.
- Exports are browser downloads (script, JSON report, analysis file).
### Added
- A short user guide with screenshots (`docs/user-guide.md`).
- Case study 2 (`examples/fertility/`): an adapted re-analysis of the fertility and religiosity multiverse, with its data (GPL-3, kept out of the published package), locked plans, results and two saved analyses.
- Case study 1 (`examples/hurricanes/`): an adapted re-analysis of the hurricane names question, with its data (GPL-3, kept out of the published package), locked plans, results and saved analyses.
- PDF report under **Save & share**: verdict with every number explained, specification curve, decision importance, fairness answers, cherry-pick check, methods and results text, plan fingerprint and software versions.
- `gui/state.py`: a `Workbench` controller with no Streamlit import, so the whole interface workflow is unit-tested; `tests/gui/test_app.py` drives the real page with Streamlit's `AppTest`.
### Fixed
- A yes/no outcome stored as 1 and 2 (or any two numbers other than 0 and 1) no longer stops the run: the question step asks which number is being explained.
- A yes/no model that does not converge, and a count model with an all-zero group, are listed as "could not be fitted" instead of adding an absurd effect to the typical value.
- Fairness answers no longer carry over to a different question. A new outcome or factor starts blank, and an earlier question gets its answers back.
- Reopening a saved analysis checks that its data file is unchanged. If it changed, the old results are not shown, a note records it and the plan must be run again. Loading a different file with the same name no longer overwrites the stored copy of the earlier one.
- Analyses are no longer called "fair" while a fairness question is unanswered. The fairness step, verdict, report and methods text name what was not checked.
- The **Display** button (text size) can be clicked again; Streamlit's invisible header was covering it.
- The cherry-pick check now looks at direction. When most fair analyses point the other way from the reported number it is flagged and the counts are stated, instead of calling the number "stronger than all" or "within the typical range".
- Text files from spreadsheet programs now load: Excel's "CSV UTF-8" (the first column name no longer starts with a hidden mark), older Windows-1252 and UTF-16 files, and semicolon or tab files that write 6,5 for six and a half.
- A two-word column (such as drug / placebo) no longer has its direction decided silently: the question step asks which word the effect is about, and the results, report, methods text, script and plan fingerprint name it. The default is unchanged (the alphabetically last word).
- Blind mode no longer says a plan was locked before results were viewed when results had already been seen: after a run without a lock, after a cancelled run that showed a preview, or after a change and a new lock. The session notes and every export record it.
- The environment record in exports now lists the Streamlit and Altair versions (it still listed CustomTkinter).

### Removed
- CustomTkinter, the Tk worker and the seven wizard pages. Tcl/Tk is no longer needed.

## [Unreleased]
### Added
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
