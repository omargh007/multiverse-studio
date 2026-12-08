# Session record (one sheet per participant, filled by the session leader)

Print one sheet per person. Use the code only (P01 to P04), never a name. Copy the values into `docs/usability/results.csv` the same day, then run `python docs/usability/score.py`.

Participant code: ______   Date: ______   Leader: ______

## 1. Order (see the table in `README.md`)
| Item | Value |
|---|---|
| First tool | app / excel |
| Dataset used with the app | A / B |
| Dataset used with Excel | A / B |

## 2. Background (tick one, no detail)
- Area of study or work: ____________________ (not computer science or data science)
- Excel experience: never / basic / regression
- Took a statistics course: yes / no
- SPSS experience: never / some / often

## 3. Task results (stopwatch, whole seconds; 900 if time ran out)
| | App | Excel |
|---|---|---|
| Time (seconds) | | |
| Said *done* within 15 minutes (yes / no) | | |
| Q1 (effect, Way 1, 2 decimals) | | |
| Q2 (effect, Way 2, 2 decimals) | | |
| Q3 (how many of the four ways are clear, 0 to 4) | | |
| Q4 (extreme values / study hours / neither) | | |
| Q5 (their sentence, copy it word for word) | | |
| Analyses the app ran (4 if they unticked the extra rule; blank if never run) | | n/a |

## 4. SUS: circle 1 (strongly disagree) to 5 (strongly agree), once for each tool
| # | Statement | App | Excel |
|---|---|---|---|
| 1 | I think that I would like to use this system frequently | 1 2 3 4 5 | 1 2 3 4 5 |
| 2 | I found the system unnecessarily complex | 1 2 3 4 5 | 1 2 3 4 5 |
| 3 | I thought the system was easy to use | 1 2 3 4 5 | 1 2 3 4 5 |
| 4 | I think that I would need the support of a technical person to be able to use this system | 1 2 3 4 5 | 1 2 3 4 5 |
| 5 | I found the various functions in this system were well integrated | 1 2 3 4 5 | 1 2 3 4 5 |
| 6 | I thought there was too much inconsistency in this system | 1 2 3 4 5 | 1 2 3 4 5 |
| 7 | I would imagine that most people would learn to use this system very quickly | 1 2 3 4 5 | 1 2 3 4 5 |
| 8 | I found the system very cumbersome to use | 1 2 3 4 5 | 1 2 3 4 5 |
| 9 | I felt very confident using the system | 1 2 3 4 5 | 1 2 3 4 5 |
| 10 | I needed to learn a lot of things before I could get going with this system | 1 2 3 4 5 | 1 2 3 4 5 |

## 5. Short talk (write what they said, no names)
- Hardest part:
- What they would change:
- Which tool they would use again, and why:

## 6. Notes
Crashes, restarts, help given (the leader may only say "Do what you would do if I weren't here"), anything unusual:

---

### Copying into `results.csv`
| Sheet field | Column(s) |
|---|---|
| Code | `participant` |
| (always) | `comparator` = `excel` |
| First tool | `first_tool` = `app` or `other` |
| Datasets | `app_set`, `other_set` |
| Background | `background`, `excel_experience`, `statistics_course`, `spss_experience` |
| Analyses the app ran | `app_analyses` |
| Times | `app_seconds`, `other_seconds` |
| Done in time | `app_completed`, `other_completed` |
| Answers | `app_q1` to `app_q4`, `other_q1` to `other_q4`; sentences in `app_q5`, `other_q5` |
| SUS answers 1 to 10 | `sus_app_1` to `sus_app_10`, `sus_other_1` to `sus_other_10` |
| Notes | `notes` |

The Excel column is called `other` in the CSV. `score.py` reverses the negatively worded SUS items itself, so enter the circled numbers as they are.
