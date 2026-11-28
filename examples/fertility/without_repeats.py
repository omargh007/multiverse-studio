"""Label the 30 runs again with the repeated relationship rule left out (see README.md).

Run from the repository root (about 10 minutes):  python examples/fertility/without_repeats.py

This is not part of the locked plan. It was added after the repeats were noticed.
"""

import case
import pandas as pd

from multiverse_studio.io.loaders import load_table


def main() -> None:
    # R3 picks the same single women as R2, and the same partnered women as R1
    del case.RELATIONSHIP["R3"]
    table = load_table(case.PREPARED)
    rows = []
    for group in case.GROUPS:
        for rule in case.FERTILITY:
            for nmo in case.NEXT_PERIOD:
                session = case.plan(rule, nmo, group, table)
                case.run(session, table)
                v = session.verdict
                rows.append(
                    {
                        "group": group,
                        "fertility": rule,
                        "next_period": nmo,
                        "analyses": v.n_valid,
                        "luck_check_p": round(v.permutation_p, 6),
                        "label": v.label,
                    }
                )
                print(group, rule, nmo, v.label, f"{v.permutation_p:.3f}", flush=True)
    out = case.RESULTS / "runs_without_repeats.csv"
    pd.DataFrame(rows).to_csv(out, index=False, lineterminator="\n")


if __name__ == "__main__":
    main()
