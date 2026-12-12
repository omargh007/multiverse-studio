# Case study 2: does religiosity change with fertility?

An **adapted re-analysis**, not a reproduction, of a well-known multiverse analysis.

- Durante, Rae and Griskevicius (2013) reported that around ovulation single women were less religious, and women in relationships more religious.
- Steegen, Tuerlinckx, Gelman and Vanpaemel (2016) built the data set in 210 reasonable ways. The key test, an interaction between fertility and relationship status, was significant in 88 of them.

We ask the question two ways. `case.py` asks two separate questions: how does religiosity differ between high and low fertility **among single women**, and **among women in relationships**? `interaction.py` (since version 1.2, D-20) asks the original one: is the effect of fertility different for women in relationships than for single women?

## Run it
From the repository root (about a minute):

```bash
python examples/fertility/case.py
python examples/fertility/interaction.py    # after case.py, a few minutes
```

To look at a result in the app, start it from the repository root (`python -m multiverse_studio`), open **Your data > Reopen a saved analysis**, and choose `results/original_choices_single.msession` or `results/original_choices_partnered.msession`. Both also have a PDF report and a stand-alone script. `results/all_analyses.csv` lists every analysis and `results/runs.csv` every run.

## The plan
The choices follow Table 1 of Steegen et al. They were written into `case.py` before any model was run, and each run locks its plan with a SHA-256 fingerprint before fitting.

| Choice | Options |
|---|---|
| Cycle days counted as high / low fertility (other days are left out) | F1: 7 to 14 / 17 to 25. F2: 6 to 14 / 17 to 27. F3: 9 to 17 / 18 to 25. F4: 8 to 14 / 1 to 7 and 15 to 28. F5: 9 to 17 / 1 to 8 and 18 to 28 |
| How the next period is dated, which sets the cycle day | NMO1: last period plus the computed cycle length. NMO2: last period plus the reported cycle length. NMO3: the woman's own estimate |
| Relationship answers (1 to 4) counted as single / partnered | R1: 1 and 2 / 3 and 4. R2: 1 / 2, 3 and 4. R3: 1 / 3 and 4 |
| Cycle lengths kept | all, or only 25 to 35 days by the length that matches the dating (NMO3 allows either) |
| Women kept | all, or only those who rated 6 or more on how sure they were of both dates |

- **Outcome:** religiosity, the mean of three items (1 to 9), linear regression.
- That gives 210 analyses per group. The app asks about one factor column at a time, so each of the 15 pairs of fertility rule and dating is its own run: 30 runs of 12 or 18 analyses.
- Each run has 500 draws for the luck check (bootstrap under the null, D-17) and seed 20261207.

### Fairness answers
- Cycle length and sureness about dates come before the fertility group and are not caused by it or by religiosity. They are kept.
- Relationship status comes first and is not caused by fertility. Religiosity may well influence it, so we answered "not sure". The app keeps these analyses and marks the answer as uncertain.

## Results
The effect is religiosity at high fertility minus religiosity at low fertility.

| Group | Analyses | Median effect | Positive | Negative | Significant positive | Significant negative |
|---|---|---|---|---|---|---|
| Single, each analysis once | 140 | -0.751 | 9 | 131 | 0 | 14 |
| Partnered, each analysis once | 140 | +0.727 | 138 | 2 | 40 | 0 |
| Single, all 210 as planned | 210 | -0.764 | 17 | 193 | 0 | 19 |
| Partnered, all 210 as planned | 210 | +0.981 | 208 | 2 | 78 | 0 |

**Repeats.** Within one group, two of the three relationship rules pick the same women: R2 and R3 for singles, R1 and R3 for partnered women. In the original interaction test all three differ; split by group, a third of the 210 analyses repeat another one. Since version 1.1 the app finds such repeats itself (D-18): it counts each distinct analysis once in the verdict and the luck check, shows it once on the curve and says how many repeats it found. The first two rows are what the app reports; the last two count every planned analysis, as version 1.0 did. `results/all_analyses.csv` marks each repeat.

![Specification curve, single women](results/single_curve.png)

![Specification curve, partnered women](results/partnered_curve.png)

- **The direction is mostly stable.** Single women score lower at high fertility in most analyses, partnered women higher.
- **Significance depends heavily on the choices.** The fertility rule matters:

| Fertility rule | Single: significant, of 28 | Partnered: significant, of 28 |
|---|---|---|
| F1 | 5 | 9 |
| F2 | 6 | 13 |
| F3 | 0 | 11 |
| F4 | 3 | 2 |
| F5 | 0 | 5 |

- **The original choices on their own** (F1, NMO1, R1, everyone): single -0.88 (p = 0.058, 169 women), partnered +1.16 (p = 0.037, 134 women).

### The app's labels
Each run is labelled consistent, mixed or fragile. None was mixed.

| Group | Runs labelled consistent |
|---|---|
| Single | 1 of 15 (F2 NMO1) |
| Partnered | 6 of 15 |

Version 1.0 counted the repeats and labelled 2 and 8 runs consistent. Three runs then sat just under the 0.05 line and changed to fragile once each analysis was counted once, among them single F1 NMO1, the run with the original choices (luck check p = 0.052 now). Counting some analyses twice was enough to decide those labels, which is why the app now finds repeats itself.

### The interaction (`interaction.py`)
The relationship coding (R1, R2, R3) becomes the column the effect may depend on, so each of the 15 runs (fertility rule by next-period dating) holds 12 or 18 analyses, 210 in all, as in Steegen et al. No analysis repeats another. The estimate is how much higher the effect of high fertility is for partnered than for single women, in religiosity points. `results/interaction_summary.md` and `results/interaction_runs.csv` have the numbers; `results/original_choices_interaction.*` holds the run with the original choices.

| Analyses | Median | Positive | Significant | Runs labelled consistent / mixed / fragile |
|---|---|---|---|---|
| 210 | +1.694 | 210 | 91 | 10 / 0 / 5 |

- **The original choices** (F1, NMO1, R1, everyone, 303 women): +2.04, F(1, 299) = 8.21, p = 0.004, the published value, now from the app itself.
- Every analysis points the same way. The fragile runs are fertility rules F5 (all three), F4 with the women's own estimate and F3 with the reported cycle length: the result depends on how the fertile window is defined.

## Compared with the published results
- The directions agree with Durante et al.
- The app reproduces the original interaction test (above). A separate check with `statsmodels` alone gives the same numbers.
- Over all 210 data sets the interaction is significant in 91; Steegen et al. report 88. We read the rules from the paper's text and did not adjust them to close the gap.
- We agree with Steegen et al. that whether the result is significant depends on choices that are all defensible.

## Differences and limits
- `case.py` gives two simple effects. Each uses only part of the sample, and a simple effect that is not significant says nothing about the interaction; `interaction.py` tests the interaction itself.
- **No single test covers all 210 analyses.** Each luck check judges only its own run. With 30 (or 15) checks and no correction, do not rely on one "consistent" run.
- The R package that supplies the data words some exclusion rules differently in its code. We follow the paper's text.
- Cycle days below 1 or above 28 are set to 1 or 28. Two women with missing period dates keep the cycle day from the original processed data, as Steegen et al. did.
- Only study 2 and only religiosity.

## Check
All 420 estimates, p-values and row counts were recomputed from `fertility.csv` with `pandas` and `scipy` (a two-sample t test), sharing no code with the app or `case.py`. They matched to within 1e-10.
