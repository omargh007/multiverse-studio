# Example data

**The data files in this folder are licensed under the GNU General Public License, version 3 or later** (`LICENSE-GPL-3.txt`). The program code in this repository is licensed separately under MIT (`LICENSE` at the top level). These files are not part of the published Python package.

## Source
Both come from the R package **multiverse** 0.6.2 (Sarma, Kay and others), licensed GPL (>= 3): <https://CRAN.R-project.org/package=multiverse>

| | SHA-256 |
|---|---|
| `multiverse_0.6.2.tar.gz` | `010e3dc54722801f00856856c211243ef87cc53ecd1e9416bc9304e7e3230d1c` |
| `data/hurricane.rda` inside it | `58ec7c337b50a62ac24921367a94abc64e9c84eb97ed84efa4da40f856762527` |

## Files
| File | What it is | Change made |
|---|---|---|
| `hurricanes.csv` | 94 US hurricanes, 1950 to 2012: name, femininity ratings, deaths, normalised damage, pressure, wind speed | Converted from `hurricane.rda` to CSV. No values changed. |
| `hurricanes_prepared.csv` | The analysis table | Made on 28 November 2026 from `hurricanes.csv` by `../hurricanes/case.py`: columns renamed, logarithms added, one yes/no column per exclusion rule. |

## Cite
- Jung, K., Shavitt, S., Viswanathan, M., & Hilbe, J. M. (2014). Female hurricanes are deadlier than male hurricanes. *Proceedings of the National Academy of Sciences, 111*(24), 8782–8787. <https://doi.org/10.1073/pnas.1402786111>
- Sarma, A., Kale, A., Moon, M., Taback, N., Chevalier, F., Hullman, J., & Kay, M. *multiverse: Create 'multiverse analysis' in R* (version 0.6.2). <https://doi.org/10.32614/CRAN.package.multiverse>
