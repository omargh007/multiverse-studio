# Simulated walkthroughs (28 November 2026)

> **These are not user tests.** No person took part. Each "user" was an AI agent asked to act as a non-programmer and to learn the app from its screens only. They are an inspection method for finding problems. Do not report them as participants, and take no SUS score, task time or success rate from them. One agent also said it could see the project's notes, so it was less naive than a real newcomer.

## Method
Four role-played users drove the running app (commit `56de90a`) in a browser, one action at a time, each with a data file whose true answer we knew. Their main claims were then reproduced in code or in a fresh browser.

| Role | Job | What happened |
|---|---|---|
| Psychology student | The study task sheet, set A | All four scored answers right (one within rounding: 2.75 for 2.74) |
| Training coordinator | "Did the training raise sales?" from a semicolon file | Right answer (about +4.7), saved the PDF; was offered an ID number to keep equal |
| Nurse manager | Check a reported effect of +0.3 | Right overall reading, after the cherry-pick check pushed the other way |
| Methods lecturer | Class demonstration of the collider example | The verdict flips as intended; text size could not be changed |

## Problems reproduced

| No. | Problem | How it was reproduced |
|---|---|---|
| 14 | Cherry-pick check ignores direction: with every analysis negative, a reported +0.3 is "stronger than all 9" and "most favourable"; with 9 of 12 negative it is "within the typical range" | `api.cherry_pick_check` |
| 15 | The **Display** (text size) button cannot be clicked: the page header covers it | Fresh browser, 1366 and 1920 pixels wide |
| 16 | "270 of 270 analyses are fair" with no fairness question answered | Workbench |
| 17 | After **Run again**, the reported number stays in its box but the cherry-pick result is gone | Workbench |
| 18 | The saved script has no record of a change made after results were seen, though the app says every export records it. Its data path is absolute, includes the user's folder name, and the data are not included | Workbench |
| 19 | Switching light or dark while the page is open leaves headings invisible until the next click | Fresh browser |
| 20 | With two of three answers a variable is named a "mediator", and the third answer renames it "collider" | `api.assess_control` |
| 21 | "Nobody, not even you, can change the analysis after peeking": the user can, and it is recorded | Page text |
| 22 | Two numberings: position 1 on the curve opens "Analysis #2" | Rehearsal of the study task |

Already listed in `docs/STATUS.md` and met again: the ID column offered as a control (bug 6) and the "changes the answer most" wording (item B).

## Reported by the simulated users, not separately checked
These are judgements about wording and layout. Real users should confirm them.

- Selected choices look like unselected ones: no tick marks, and "IQR" is not explained (3 of 4).
- No plain table of the analyses; chart row labels are tiny or cut off (3 of 4).
- "Consistent" and "effect of" read as proof of cause.
- "Change in the log-odds" means nothing to a non-statistician.
- For a two-word column, the preselected word can be the reverse of what the user means ("untrained").
- "Fragile" beside "9 of 9 point the same way" is not explained.
- "p = 0.0000" looks like an error.
- Left-out hollow dots blend into a solid band on large charts.

## Discarded
Failures from the remote control itself (clicks by screen position, a jumping page) are not listed.
