# Hurricane results: does the effect grow with damage?

Written by `interaction.py`. The estimate is how much the effect of a name on log(deaths + 1) (linear) or on the log of the expected deaths (negative binomial) grows with damage, per million dollars (`by_damage`) or per unit of log(damage) (`by_log_damage`).

| Factor | Analyses counted | Number | Median | Same sign | Significant | Luck check p | Label |
|---|---|---|---|---|---|---|---|
| rating_by_damage | fair only | 16 | +1.69e-06 | 15 | 0 | 1.000 | fragile |
| rating_by_damage | all, as in the papers | 28 | +1.7e-06 | 27 | 0 | 1.000 | fragile |
| female_or_male_by_damage | fair only | 16 | +1.23e-05 | 16 | 0 | 1.000 | fragile |
| female_or_male_by_damage | all, as in the papers | 28 | +1.21e-05 | 28 | 0 | 1.000 | fragile |
| rating_by_damage_negbin | fair only | 16 | +2.36e-06 | 14 | 0 | 1.000 | fragile |
| rating_by_damage_negbin | all, as in the papers | 28 | +2.98e-06 | 26 | 2 | 0.343 | fragile |
| female_or_male_by_damage_negbin | fair only | 16 | +1.78e-05 | 15 | 0 | 1.000 | fragile |
| female_or_male_by_damage_negbin | all, as in the papers | 28 | +2.08e-05 | 27 | 2 | 0.341 | fragile |
| rating_by_log_damage | fair only | 16 | +0.0154 | 16 | 0 | 1.000 | fragile |
| rating_by_log_damage | all, as in the papers | 28 | +0.0142 | 28 | 0 | 1.000 | fragile |
| female_or_male_by_log_damage | fair only | 16 | +0.104 | 16 | 0 | 1.000 | fragile |
| female_or_male_by_log_damage | all, as in the papers | 28 | +0.0989 | 28 | 0 | 1.000 | fragile |
| rating_by_log_damage_negbin | fair only | 16 | +0.0194 | 16 | 0 | 1.000 | fragile |
| rating_by_log_damage_negbin | all, as in the papers | 28 | +0.0167 | 28 | 0 | 1.000 | fragile |
| female_or_male_by_log_damage_negbin | fair only | 16 | +0.156 | 16 | 1 | 0.449 | fragile |
| female_or_male_by_log_damage_negbin | all, as in the papers | 28 | +0.143 | 28 | 1 | 0.615 | fragile |

<!-- rating_by_damage plan sha256 916b49006c59c9c1ddd0872c8b957bfbe01e02815974869e58784e6e425e784d -->
<!-- female_or_male_by_damage plan sha256 9a028c1e7eaa67cb6952d6f8536db224b072a7454eee4fa8f9f42de9f705af7b -->
<!-- rating_by_damage_negbin plan sha256 bc8a6bbb9b632b25ce74899fa7333fe277c74d71e18e01bae87b6e507932778c -->
<!-- female_or_male_by_damage_negbin plan sha256 3775c3ae4c8d1a7366e64334eabb7359ff78870c8b29158b653d80d53b75c64f -->
<!-- rating_by_log_damage plan sha256 7e3fe216353dbda237ec37f4692b0b3917de303bb51aab7c9d2e5b687223cd1a -->
<!-- female_or_male_by_log_damage plan sha256 506504120419745283cc2c80c019906433aba7c624be51e32726dfda9f83f384 -->
<!-- rating_by_log_damage_negbin plan sha256 2dcabfad9f1d862619e114ea4b1454334ed9edc009d99db81b773d495a2dd95a -->
<!-- female_or_male_by_log_damage_negbin plan sha256 b88f921e2406b2deae3432d15e2b841d77ef52254aad6839031d7c0024cf0b78 -->
