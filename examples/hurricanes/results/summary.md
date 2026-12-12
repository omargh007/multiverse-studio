# Hurricane results

Written by `case.py`. The effect is the change in log(deaths + 1) (linear) or in the log of the expected number of deaths (negative binomial, Poisson) for one more point of femininity (rating), or for a female compared with a male name.

| Factor | Analyses counted | Number | Median effect | Same sign | Significant | Luck check p | Label |
|---|---|---|---|---|---|---|---|
| rating | fair only | 16 | +0.020 | 16 | 0 | 1.000 | fragile |
| rating | all, as in the papers | 28 | +0.014 | 28 | 0 | 1.000 | fragile |
| female_or_male | fair only | 16 | +0.111 | 16 | 0 | 1.000 | fragile |
| female_or_male | all, as in the papers | 28 | +0.081 | 24 | 0 | 1.000 | fragile |
| rating_negbin | fair only | 16 | +0.086 | 16 | 8 | 0.002 | consistent |
| rating_negbin | all, as in the papers | 28 | +0.065 | 27 | 8 | 0.002 | consistent |
| female_or_male_negbin | fair only | 16 | +0.458 | 16 | 4 | 0.004 | consistent |
| female_or_male_negbin | all, as in the papers | 28 | +0.370 | 28 | 4 | 0.026 | consistent |
| rating_poisson | fair only | 16 | +0.126 | 16 | 16 | 0.002 | consistent |
| rating_poisson | all, as in the papers | 28 | +0.121 | 28 | 28 | 0.002 | consistent |
| female_or_male_poisson | fair only | 16 | +0.721 | 16 | 16 | 0.002 | consistent |
| female_or_male_poisson | all, as in the papers | 28 | +0.660 | 28 | 28 | 0.002 | consistent |

<!-- rating plan sha256 55b6f27c9247a4788b29311a4c096be2369ffb409be2b59257697a4d7c6f73ec -->
<!-- female_or_male plan sha256 fa6208ed2c9187ffffdcdffc6bc046431997d7de118511591412a0bb4101b826 -->
<!-- rating_negbin plan sha256 564a034e18db6f00d4815b20d9880b70f934b825b89a4f4940125ac084c30fce -->
<!-- female_or_male_negbin plan sha256 4ae2dea8c76c15157c57fbd6407a5a7b758d41cb702ebac4172b06b377a9f479 -->
<!-- rating_poisson plan sha256 a331d94eb8331cfae55be053b4b3bec7d1dcd6c7050a4486134147158f20ac8e -->
<!-- female_or_male_poisson plan sha256 51771ab197a215676e4fca48ee478392051b4a88071ea7dc559f056122015211 -->
