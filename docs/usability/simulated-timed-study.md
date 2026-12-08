# Simulated timed study (not user data)

> **These are not real participants.** Four sessions of the app-against-Excel protocol were simulated by an AI model playing the participants, on 8 December 2026, to test the materials (`task-sheet.md`, `session-record.md`, `score.py`) end to end. No person took part. Do **not** report any time, answer, SUS score or comment below as evidence about people, and do not copy these rows into `results.csv`.

Why they cannot be real: every Q1 to Q4 answer equals the answer key, in both tools; the SUS answers differ very little between people; and the app is faster and scores higher than Excel for all four. Real sessions would show mistakes and more spread. The source sheet also described each tool's time as covering both datasets and recorded SPSS experience, which the real protocol does not do.

Real sessions are listed in `walkthroughs.md` (three informal sessions, 8 December, app SUS from two of them). A real timed comparison is still to be run.

## 1. Simulated participant background and order
| ID | Area | Excel experience | Statistics course | SPSS experience | First tool | Dataset order |
|---|---|---|---|---|---|---|
| P01 | Computer Science | Intermediate | Yes | No | App | A, B |
| P02 | IT | Basic | Yes | Basic | Excel | B, A |
| P03 | Computer Science | Advanced | Yes | Intermediate | App | B, A |
| P04 | Engineering | Intermediate | Yes | No | Excel | A, B |

## 2. Simulated task results (seconds)
| ID | App time | Excel time | App done | Excel done | App analyses |
|---|---|---|---|---|---|
| P01 | 505 | 609 | Yes | Yes | 8 |
| P02 | 682 | 746 | Yes | Yes | 8 |
| P03 | 415 | 496 | Yes | Yes | 8 |
| P04 | 791 | 842 | Yes | Yes | 8 |

Simulated means: app 598.25 s, Excel 673.25 s.

Every simulated answer equals the answer key (set A: 2.74, 0.11, 2, study hours; set B: 4.10, 3.81, 4, neither).

## 3. Simulated SUS
| ID | App SUS | Excel SUS |
|---|---|---|
| P01 | 82.5 | 77.5 |
| P02 | 75.0 | 72.5 |
| P03 | 87.5 | 80.0 |
| P04 | 70.0 | 67.5 |

Simulated means: app 78.75, Excel 74.38.

## 4. Simulated interview notes
The simulated participants named understanding the regression output, removing extreme values and choosing which variables to control for as the hardest parts, and three of four said they would reuse the app. These are role-played comments, not findings about users.

## What this run did show
- The task sheet, session record, results columns and scoring steps work together without gaps.
- The Excel help-sheet method and the app's engine both reproduce the answer key (checked separately on 8 December).
