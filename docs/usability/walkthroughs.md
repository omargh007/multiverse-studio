# Walkthroughs with real users

These are sessions with real people, unlike `simulated-walkthroughs.md`. They are informal observations. Both people filled in the SUS questionnaire for the app after their session (scored with `score.py`). No task time was recorded, so none is reported. People are numbered (P1, P2, ...) and not named.

## P1 (8 December 2026)

| | |
|---|---|
| Background | Second-year business student. Introductory statistics (averages, percentages), no advanced concepts. No programming. |
| Prior use | First time with the app. |
| Session | Remote, led by Imad. Task sheet set A. App version current on 8 December (commit not recorded). |

**What happened**
- Completed every set A task: most without help, the rest with help from the session leader.
- Found the reported number correctly.
- Read the result as proof that the intervention works.
- Could not explain why different analysis choices can give different results.
- Did not notice some of the uncertainty warnings.

**What they said** (as remembered by the session leader)
- "So basically, it worked?"
- "I'm not really sure what most of these numbers mean, honestly, but that's probably because of lack of experience?"

**What they liked**
- The app gives a concrete result instead of making them calculate it by hand.
- The final summary is easy to find.

**SUS for the app:** 72.5 (answers 4, 2, 4, 2, 4, 2, 4, 2, 3, 2). The lowest answer was on confidence (item 9, 3 of 5): they could operate the app but were not sure how to read the results.

**What it suggests**
A correct answer can hide a wrong reading of what the result shows. This matches a point the simulated walkthroughs raised but no real user had confirmed: "consistent" and "effect of" read as proof of cause. The missed uncertainty warnings are new.

## P2 (8 December 2026)

| | |
|---|---|
| Background | Third-year sociology student. One introductory research-methods course. No programming. |
| Prior use | First time with the app. |
| Session | Remote, led by Imad. The built-in **Collider trap** example. App version current on 8 December (commit not recorded). |

**What happened**
- Finished the example, with some help from the session leader.
- Read most of the explanatory text before clicking anything.
- Hesitated at the word "collider".
- At first assumed that keeping more things equal (more control variables) makes an analysis more accurate.
- Noticed that the verdict changed after the analysis was adjusted, and suspected the app was contradicting itself.
- In the end understood that the example is built to show a reversal, but could not say with confidence why it happens.

**What they said** (as remembered by the session leader)
- "Wait, wasn't the whole point to control for variables?"
- "Which result am I supposed to trust?"
- "I think I understand what happened, but not why."

**What they liked**
- Being able to compare results.
- The example makes an abstract idea feel concrete.

**SUS for the app:** 30 (answers 3, 4, 2, 4, 3, 4, 2, 4, 2, 4). They found it complex, felt they would need statistical help, saw some outputs as inconsistent and felt they needed to learn several ideas first. This agrees with what they said in the session.

**What it suggests**
A user can follow what the example shows without understanding why. The app says a collider "is caused by both the factor and the outcome" and that keeping it equal "distorts the effect" (`core/guardrails.py`), but for P2 that one sentence was not enough to explain the reversal. P2 also could not tell which of the two verdicts to trust.
