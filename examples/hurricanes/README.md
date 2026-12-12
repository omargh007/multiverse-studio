# Case study 1: are hurricanes with female names deadlier?

An **adapted re-analysis**, not a reproduction, of a well-known dispute.

- Jung et al. (2014) reported that hurricanes with more feminine names killed more people.
- Simonsohn, Simmons and Nelson (2020) ran 1,728 reasonable versions of that analysis (a specification curve) and found the evidence not robust.

We ask the same question with the choices Multiverse Studio can express.

## Run it
From the repository root (about 5 minutes):

```bash
python examples/hurricanes/case.py
```

To look at a result in the app, start it from the repository root (`python -m multiverse_studio`), open **Your data > Reopen a saved analysis**, and choose `results/rating.msession`. Each run also has a PDF report, a JSON report, a stand-alone script and the curve as an image.

## The plan
The choices below come from Table 1 of Simonsohn et al. and the hurricane example of the R package `multiverse`. They were written into `case.py` before any model was run, and each saved analysis carries the SHA-256 fingerprint of its locked plan.

- **Outcome:** log(deaths + 1), linear regression (one of the papers' two model choices).
- **Factor:** run twice, as the coders' femininity rating (1 to 11) and as female against male name. The app cannot switch measures inside one multiverse.

| Choice | Options |
|---|---|
| Deadliest storms dropped | none, 1 (Katrina), 2 (and Audrey) |
| Costliest storms dropped | none, 1 (Katrina), 2 (and Andrew), 3 (and Sandy) |
| Storm strength kept equal | damage in dollars or its logarithm, each with minimum pressure or wind speed |

That gives 3 × 4 × 4 = 48 planned analyses per run, with 500 draws for the luck check (bootstrap under the null, D-17) and seed 20261207.

Only 28 of them are distinct. Katrina is both the deadliest and the costliest storm, so, for example, dropping the deadliest storm and dropping the costliest one remove the same row: 7 of the 12 ways to drop storms give different data. Since version 1.1 the app finds such repeats and counts each distinct analysis once (D-18).

### Fairness answers
- Names are given before a storm forms, so damage, pressure and wind come after the name and are not caused by it or by the deaths. They are kept.
- Which storms count as "deadliest" is decided by the outcome itself. Dropping them selects rows by the result, so the app's rule leaves those analyses out of its verdict. The papers do use them, so we report both counts.

## Results
The effect is the change in log(deaths + 1): per extra point of femininity (rating), or for a female against a male name.

| Factor | Analyses counted | Number | Median effect | Positive | Significant | Luck check p | App's label |
|---|---|---|---|---|---|---|---|
| Rating | fair only | 16 | +0.020 | 16 | 0 | 1.000 | Fragile |
| Rating | all, as the papers count | 28 | +0.014 | 28 | 0 | 1.000 | Fragile |
| Female or male | fair only | 16 | +0.111 | 16 | 0 | 1.000 | Fragile |
| Female or male | all, as the papers count | 28 | +0.081 | 24 | 0 | 1.000 | Fragile |

![Specification curve, rating](results/rating_curve.png)

- **None of the 96 planned analyses (56 distinct) is significant** at p < 0.05. The smallest p-value is 0.33.
- **Estimates lean positive but are small.** A median of +0.014 per point is about 1.4% more in (deaths + 1).
- **What moves the estimate most** among the fair analyses is how storm strength is measured: 49% of the variation for the rating and 85% for female or male.
- A luck-check p of 1.000 follows from there being no significant analysis: every draw does at least as well as zero.

## Compared with the published result
Simonsohn et al. report 37 of 1,728 analyses significant, a median of 1.56 additional deaths, and joint tests of p = 0.54, 0.85 and 0.51: not robust. Our smaller set agrees in direction of conclusion: no robust evidence for the effect. The numbers are not comparable, because the analyses differ.

## The same choices with a count model
`case.py` also runs the 48 choices with the death count itself (`rating_negbin`, `female_or_male_negbin`, and for comparison `rating_poisson`, `female_or_male_poisson`). The effect is then the change in the log of the expected number of deaths. The plans are locked before the runs, like the main ones.

| Factor | Model | Analyses counted | Number | Median effect | Significant | Luck check p |
|---|---|---|---|---|---|---|
| Rating | negative binomial | fair only | 16 | +0.086 | 8 | 0.002 |
| Rating | negative binomial | all, as the papers count | 28 | +0.065 | 8 | 0.002 |
| Female or male | negative binomial | fair only | 16 | +0.458 | 4 | 0.004 |
| Female or male | negative binomial | all, as the papers count | 28 | +0.370 | 4 | 0.026 |
| Rating | Poisson | all, as the papers count | 28 | +0.121 | 28 | 0.002 |
| Female or male | Poisson | all, as the papers count | 28 | +0.660 | 28 | 0.002 |

- **The model changes the answer.** Linear on log(deaths + 1) finds no significant analysis. The negative binomial model finds 8 of 28 (rating) and 4 of 28 (female or male); Poisson finds all 28, which is too sure of itself because the death counts vary far more than Poisson allows.
- With negative binomial the median effect is +0.065 per rating point, about 7% more deaths, and about 45% more deaths for a female name. These are small effects with wide intervals.
- **Read the luck check with care here.** For count models it draws new outcomes from the fitted model without the factor, so it assumes that model is right. For `rating_negbin` it gives p = 0.007 with 150 draws (0.002 with 500), while shuffling the factor gives p = 0.43. The two disagree, so we report the share of significant analyses and do not rest a conclusion on the label.
- The app cannot vary the model inside one multiverse, so the linear and count-model results are separate runs.

## Differences from the published analyses
- The main analysis is linear on log(deaths + 1). The original study used a negative binomial model; since version 1.1 the app has one, and we report it below as a second look, not as the main result.
- Jung et al.'s claim rests on femininity interacting with damage. `interaction.py` tests it (below).
- No year or period terms, and no storm category.
- The costliest storms are ranked by the data's own damage column (Katrina, Andrew, Sandy). The package's example drops Sandy, Andrew and Donna.
- Two factor measures are two separate runs.

## Check
All 96 estimates and p-values were refitted from `hurricanes.csv` with `statsmodels` alone, outside the app's code, and matched to within 1e-10.

## Does the effect grow with damage? (`interaction.py`, since version 1.2)
Jung et al. reported that feminine names were deadlier for storms with more damage. `interaction.py` adds "does the effect depend on damage?" (D-20) to the same 48 choices, with damage in millions of dollars (as in the original) or its logarithm, for the linear and the negative binomial model: 8 runs. The estimate is how much the effect of a name grows per unit of damage. `results/interaction_summary.md` has every run; `results/rating_by_damage_negbin.*` holds the run with the original model and damage measure.

```bash
python examples/hurricanes/interaction.py    # after case.py, about ten minutes
```

- **No run supports the claim.** All 8 are fragile. The direction is the claimed one (a feminine name deadlier with more damage) in almost every analysis, but few are significant.
- **Damage in dollars:** 4 of the 112 distinct analyses are significant (p = 0.027 to 0.041), all with the negative binomial model, and all 4 drop the two deadliest storms (Katrina and Audrey), as Jung et al. did. Choosing storms by their deaths selects on the outcome, so the app leaves those analyses out; none of the fair ones is significant.
- **log(damage):** 1 of 112 is significant (female or male name, negative binomial, every storm kept), a fair one. On its own it is what chance gives in a hundred analyses.

