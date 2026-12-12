# Design Decisions

Short records of choices that affect results. Cite these in the report.

## D-1: Models
Linear (OLS), logistic (Logit) and Poisson (GLM) via statsmodels, picked from the outcome's column type. Mixed models, panel models and Bayesian models are out of scope for v1.

## D-2: Verdict rule
Computed over **valid, successfully fitted** universes. These definitions follow Simonsohn, Simmons & Nelson (2020).

- `median_estimate`: the median of the estimates.
- `share_same_sign`: the share of universes whose estimate has the same sign as the median.
- `share_significant`: the share of universes that are significant (p < α, default 0.05) **in the median's direction**.
- `permutation_p`: the share of permuted multiverses (X shuffled, default 500 times) whose count of significant same-direction universes is ≥ the observed count.

Label:
| Label | Rule |
|---|---|
| **consistent** | `permutation_p < 0.05` **and** `share_same_sign ≥ 0.90` |
| **fragile** | `permutation_p ≥ 0.05` |
| **mixed** | anything else |

If the permutation test was skipped, the label uses `share_significant ≥ 0.50` in place of the permutation condition, and the GUI says so. The app always shows the **numbers**. The label is only a summary.

## D-3: Random seed
There is one global seed (`Session.seed`). It only affects random steps: specification sampling, the permutation test, blind-mode shuffling and the simulator. Each step uses `rng_for(seed, purpose)`, so adding a new random step never changes existing results. Plain regressions are deterministic.

## D-4: Order of data processing in one universe
1. **Subset** (which rows)
2. **Missing values** (drop, or mean-impute predictors)
3. **Outliers** (computed on the subset, applied to X and Y)
4. **Transforms** (log or z-score)
5. **Fit**

Outlier thresholds are computed *after* subsetting, because a first-year-only analysis should use first-year statistics.

A column the effect may depend on (D-20) is coded to numbers right after the subset, so rows holding neither of its two chosen words count as missing in step 2. Its product with X is formed after the transforms, so a log scale for X carries into it.

## D-5: Size limit
The default maximum is 1,000 universes. The GUI shows the count before Run. When the grid is larger, the user can either reduce choices or take a seeded random sample of 1,000 (D-3).

## D-6: Causal guardrails
Rule table in `core/guardrails.py`, following Cinelli, Forney & Pearl (2022). Mediators, colliders and outcome proxies are excluded from the valid set. "Not sure" answers are kept but flagged. Free-form causal-graph drawing is out of scope.

A universe is invalid if it **controls for** a bad variable **or restricts the data to one level of it** (a subset choice). Restricting to one level conditions on the variable just like adjusting for it, so subsetting on a collider creates selection bias. The GUI therefore asks the questions for every control and subset variable (`variables_to_assess`).

The simulator checks this end to end (seed 1, n = 300, collider scenario, true effect 0):

| | Median estimate | Share significant | Label |
|---|---|---|---|
| Without guardrails | −1.66 | 65% | mixed (a false effect) |
| With guardrails | +0.19 | 0% | fragile (correct) |

**Common causes must be kept equal (December 2026, version 1.2.0, from Dr. Seif's review).** A fourth question asks whether the variable could affect the outcome. A variable that happens before the factor, could affect the outcome and is caused by neither is a common cause: analyses that neither keep it equal nor restrict the data to one of its groups are unfair too (`is_fair`). "Not sure" on the fourth question requires nothing and flags the variable, so a file saved before the question existed keeps its results, its roles (recomputed from the answers on opening) and its plan fingerprint ("not sure" is not written into the plan).

We first tried the rule with the three existing questions, treating every "before the factor, caused by neither" variable as a common cause. Over 200 seeds of each simulated scenario it removed the false finding of the hidden common cause, but it also required variables that affect nothing (`year` in the simulator), left about a quarter of the analyses fair, and left none at all in the mediator scenario (the only control sets holding `year` also hold the mediator) and in the fertility runs dated by the women's own estimate (two cycle-length filters can never both apply). So the rule asks about the outcome as well.

Suggested choices, 300 rows, 200 seeds, true answers to all four questions (study time and the job affect the grade, the year does not), each distinct analysis counted once:

| Scenario (true effect) | Guardrails before 1.2.0: median, share significant, fair analyses | With the common-cause rule |
|---|---|---|
| Real effect (3) | 3.06, 93%, 52 | 2.98, 93%, 36 |
| No effect (0) | 0.11, 7%, 61 | 0.00, 5%, 42 |
| Hidden common cause (0) | 0.29, 27%, 48 | 0.00, 6%, 33 |
| Mediator (3.4) | 3.60, 95%, 25 | 3.33, 95%, 11 |
| Collider (0) | 0.14, 8%, 47 | 0.00, 5%, 28 |

Fair analyses are the average number of distinct fair analyses per data set. Without any guardrails the hidden common cause gives the same 0.29 and 27%, the collider −1.48 and 51%. Source: `paper/make_figures.py` (`paper/figures/simulation_summary.csv`). The two case studies keep their results: no hurricane variable comes before the name, and the fertility filters (cycle length, sure of the dates) do not affect religiosity.

Because the suggested control sets are nested, a common cause listed after a bad control can leave no fair analysis; the fairness step then says "0 analyses are fair" and the user reorders the columns to keep equal.

## D-7: Datasets for case studies (to confirm licenses)
- Hurricane names (Jung et al., 2014; re-analysed by Simonsohn et al., 2020)
- Fertility and religiosity (Durante et al., 2013; re-analysed by Steegen et al., 2016)

Check redistribution rights before adding the files to `examples/data/`. If redistribution isn't allowed, download the data at runtime instead.

## D-8: Interface framework (Streamlit)
The interface was rebuilt with **Streamlit** instead of CustomTkinter (November 2026).

- **Why:** a browser page gives an interactive chart (hover, click a dot), easier layout of plan and evidence side by side, and no Tcl/Tk install problems on Windows.
- **Privacy kept:** the launcher binds the server to `localhost` only and turns off usage statistics, so the app stays offline and data never leaves the computer.
- **Structure kept:** `core/`, `io/` and `plots/` are unchanged. The GUI still only calls `core.api`, and long runs still go to a worker thread (`gui/jobs.py`), polled by the page on a timer.
- **Brief:** the course brief asks for Tkinter / ttk / CustomTkinter with `FigureCanvasTkAgg`. The instructor approved Streamlit instead on 25 November 2026. The CustomTkinter interface remains in the Git history before this change.
- **Own window (8 December 2026):** the app now opens in a desktop window (pywebview, Windows' built-in WebView2) instead of a browser tab, and ships as a Windows `.exe` (PyInstaller). The page is still the same Streamlit app on `localhost`; the window only shows it. Without pywebview it falls back to the browser.

## D-9: Two-word columns
When X or Y holds exactly two words, one is counted as 1 and the effect describes it against the other. The choice is stored as a decision with a **single** option (`level_x` / `level_y`, transform `is`): the two codings are mirror images, so running both in one multiverse would be meaningless. It is therefore part of the plan fingerprint, the script and the saved analysis. The default is the alphabetically last word, which keeps earlier saved analyses unchanged. An outcome holding two numbers other than 0 and 1 (such as 1 and 2) is handled the same way, starting on the larger number; as a factor, numbers are used as they are.

## D-10: Cherry-pick check and direction
When more than half of the valid universes have the opposite sign to the reported effect, the check is flagged and says how many agree and how many disagree. "Stronger" and "weaker" are not used there. An exact half does not count as most. Otherwise the check flags a reported effect in the most favourable 5%.

## D-11: Reopening when the data changed
A saved analysis records a SHA-256 of its data file (a locked plan's fingerprint is used first). If the file differs on reopening, the saved results are not shown: a new run is needed, and the session notes record the change. The plan is kept when its columns, the kind of outcome and any chosen words still match, and otherwise the question is asked again. A file saved without a fingerprint opens with a warning that it could not be checked. The app never overwrites a stored data copy with different contents; the new one goes in its own subfolder.

## D-12: Fairness answers belong to a question
The three answers describe a variable relative to one outcome and one factor. When either changes, the questions start blank; returning to an earlier pair brings its answers back. This memory lasts while the same data are loaded and is not saved in the analysis file, which holds the answers of its own question only.

## D-13: Models with no finite estimate
A logistic universe whose optimiser does not converge, even after a second try on standardised columns (very large or small values can stall it), and a Poisson universe in which one group of a yes/no or word column has only zero counts, count as "could not be fitted": they stay out of the median, the shares and the luck check. The logistic rule also drops universes where only a kept-equal variable causes the problem, which is the safer choice. The count rule looks at one column at a time.

## D-14: One scale for sizes
A "Log scale" choice for the factor or the outcome changes what one unit of the effect means. The sign and the significance of every analysis still count towards the shares, but the typical effect (the median) and the cherry-pick check use only the analyses with both variables on their original scale, and the app, the results text and the verdict say so. If every analysis uses a log scale, they share one scale and all are used. The curve still shows every analysis. Confirmed by the team.

## D-15: Choosing the model for whole numbers
A column of whole numbers is read as a count and gets Poisson regression, but a score (a rating from 1 to 10, say) is better treated as a measurement. For such an outcome the question step offers Poisson or linear regression; Poisson stays the default. Other outcomes have one fitting model. The scope of D-1 (linear, logistic, Poisson) is unchanged. Confirmed by the team.

## D-16: The user picks the columns to keep equal
The "things to keep equal" list is no longer the first four usable columns in file order. The user chooses which columns go into it and in what order, up to six; the sets are still nested in that order. Choosing the order lets a key confounder further right in the file be offered, and lets an unfair column be left out of the chain, so fewer analyses are lost to one early unfair column. Rebuilding the sets after the fairness answers (bug 26, option b) is not done. Confirmed by the team.

## D-17: Luck check by bootstrap under the null (version 1.1)
The luck check now follows Simonsohn, Simmons and Nelson (2020) instead of shuffling the factor.

- **How:** in each analysis's own rows, the effect of X is taken out of the outcome (y* = y − b·x for a linear model, with b that analysis's estimate). Each draw resamples the rows of the data with replacement, the same rows for every analysis, and fits every analysis again to y*. For logistic and Poisson outcomes, y* is drawn from the model fitted without X. The p-value is (1 + draws with at least as many significant analyses in the typical direction) / (1 + draws).
- **Why:** shuffling X also breaks its link with the controls, so the shuffled data are not data without an effect, which is the null the method defines. The bootstrap keeps every link except the one under test (raised in the review of 9 December 2026).
- **Check:** `examples/simulations/luck_check.py` (200 data sets of 200 rows, a control that causes Y with correlation 0.9 to X, 9 analyses, 100 draws): without an effect both checks gave p < 0.05 in 4 data sets (2%); with a small effect (0.15) the shuffle did in 20 and the bootstrap in 19. In this setting the shuffle was not misleading; the change is for fidelity to the published method. Results in `examples/simulations/results/luck_check.csv`. Unit tests cover a real effect, no effect, a correlated control, cancelling and the logistic and Poisson models.
- The shuffle check stays available as `permutation_test(..., method="shuffle")` for comparison. The seed purpose is `null_bootstrap`, so a seed gives the same draws on every computer.

## D-18: Repeated analyses count once (version 1.1)
Different choices can lead to exactly the same analysis: two rules that pick the same people, an outlier rule that removes no row, or a column kept equal that is constant in the chosen group.

- **Rule:** an analysis is identified by a SHA-256 fingerprint of the model family, the rows used, the outcome values and the predictor columns (sorted by name). Among analyses with the same fingerprint, the first fair one counts and the others are marked as repeats of it. If none is fair, nothing counts.
- **Effect:** repeats are left out of the verdict, the luck check, the importance and cherry-pick checks and the curve; the app, the PDF and the methods text say how many there were. Planned analyses are not removed from the plan, so the fingerprint of the plan and the saved files keep every one.
- **Why:** counting the same analysis twice gives it double weight. In the fertility case study it changed three of 30 labels, including the run with the original choices.

## D-19: Negative binomial regression (version 1.1)
A fourth model family, `negbin`, for counts whose variance is far larger than their mean.

- **Why:** Poisson regression assumes the variance equals the mean. Death counts per storm do not follow that, so Poisson gives standard errors that are too small: in the hurricane case study it found every one of the 28 analyses significant, where the negative binomial model finds 8 (rating) and 4 (female or male name). The original hurricane study used a negative binomial model, and one of Dr Seif's review comments asked for it.
- **How:** `core.models.fit_negbin` fits `statsmodels.NegativeBinomial` by maximum likelihood (the overdispersion is estimated). The other columns are standardised and the Poisson fit gives the start values, because raw columns on very different scales (dollars next to millibars) stop the optimiser; three optimisers are tried before an analysis is called unfittable. The coefficient of X is unaffected by the scaling.
- **Luck check:** the same bootstrap under the null as for the other count models (D-17): the model without X is fitted, new outcomes are drawn from it, rows are resampled, every analysis is fitted again. The overdispersion estimated once from the model without X is kept fixed in the draws so that each refit stays fast.
- **Checks:** simulated overdispersed counts (`tests/core/test_negbin.py`): the interval is wider than Poisson's, Poisson is significant far more often than negative binomial when there is no effect, and the luck check rejected 9% of 80 data sets without an effect and 74% with a small one (design as in `examples/simulations/luck_check.py`).
- **Limit:** the luck check for count models (logistic, Poisson, negative binomial) assumes the model without X describes the outcome well. On the hurricane data the negative binomial luck check (p = 0.007) and shuffling the factor (p = 0.43) disagree, so the label for count models should be read together with the share of significant analyses. The interface suggests Poisson for counts as before; the reader picks negative binomial.
- **Scope:** no change to the signatures in `core/api.py`; `ModelFamily` gains one value.

## D-20: Does the effect depend on another column? Interaction terms (version 1.2)
From Dr. Seif's review: the original fertility and hurricane claims rest on interactions, so the app should be able to test them.

- **What it is:** an optional question in *Analysis choices*, "Does the effect depend on something else?". The user picks one column: a number, or a column of two values (the alphabetically last counts as 1, as in D-9). Each model then holds X, that column and their product, and **the estimate is the product's coefficient**: how much the effect of X grows per unit of the column, or for one value rather than the other. Every number on the page, the curve, the verdict, the luck check and the exports is about that change; the wording says so ("how much the effect grows when has_job = yes rather than no").
- **Stored as a decision** (`DecisionKind.INTERACTION`, id `moderator`) with one option, like the level choices: a multiverse that mixed an effect with a change in an effect would be meaningless. Being a decision, it is part of the plan fingerprint, the script, the saved analysis and the JSON report with no new field; plans without it keep their fingerprint. A case study may give it several options that code the same column in different ways (the fertility relationship rules), which keeps the estimates on one scale. Two different columns are separate runs, because their estimates are in different units (the hurricane damage in dollars or its logarithm).
- **Fairness:** the model adjusts for the column, so the fairness questions are asked about it and an interaction with a bad variable is unfair, like keeping it equal. Subset choices on the same column are dropped from the suggestions, since one group alone has nothing to compare.
- **Luck check:** the null removes only the interaction (linear: y* = y - b (X times Z); count and yes/no models: outcomes drawn from the model without the product). A strong main effect of X with no interaction does not pass it (`tests/core/test_interaction.py`).
- **Checks:** the estimates equal `statsmodels` formula fits (linear, logistic, Poisson; numeric and two-value columns, with controls). The fertility case study reproduces the published test through the app: F(1, 299) = 8.21, p = 0.004 for the original choices, and 91 of 210 data sets significant (Steegen et al.: 88).
- **Kept simple on purpose:** one column, one product term. No three-way terms, no two moderators, no column of more than two words (pick two groups first). The question is folded away and answered "No" until opened.
- **Scope:** `DecisionKind` gains one value (`core/types.py`); `api` gains `moderator_decision` and `moderator_candidates`. No existing signature changes.

