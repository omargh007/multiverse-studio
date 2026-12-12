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

## Differences from the published analyses
- No negative binomial regression, the original model. We do not use the app's Poisson model instead, because the death counts vary far more than Poisson allows and it would overstate certainty.
- **No interaction terms.** Jung et al.'s claim rests on femininity interacting with damage. This study does not test that interaction, so it cannot refute it.
- No year or period terms, and no storm category.
- The costliest storms are ranked by the data's own damage column (Katrina, Andrew, Sandy). The package's example drops Sandy, Andrew and Donna.
- Two factor measures are two separate runs.

## Check
All 96 estimates and p-values were refitted from `hurricanes.csv` with `statsmodels` alone, outside the app's code, and matched to within 1e-10.
