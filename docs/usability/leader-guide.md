# Session leader guide

For the team members who run the sessions. It teaches the three tools so you can check them before the first participant. **Never show this guide to a participant**: it holds set A's answers, and the study measures people who get no training.

Do one practice run with each tool, on **set A** (`data/study_a.csv`), and compare your numbers with the key at the end. If they match, the tool and its help sheet work.

A team member's own run is not a participant row. If you record one anyway, give it a `T` code (`T01`), write "team member" in `notes`, and report it apart from the participants.

## Multiverse Studio (5 minutes)
1. Start the app: double-click **Multiverse Studio.exe** (or the desktop shortcut). From the source code, run `python -m multiverse_studio`. The welcome screen opens.
2. **Your data:** click **Upload** and choose `study_a.csv`. It says 196 rows.
3. **Your question:** *What do you want to explain?* → **grade**. *What might affect it?* → **sleep_hours**. Leave Blind mode on.
4. **Analysis choices:** under *Extreme values*, click **Drop beyond 1.5 IQR** to untick it. The big number says **4 analyses**. Press **Use these choices**.
5. **Fair comparisons:** for `study_hours`, answer **Yes, No, No**. Press **Use these answers**.
6. Press **Lock plan and run 4 analyses**. It takes about 10 seconds.
7. Read the answers:
   - The top box says **50%**: 2 of the 4 analyses are clear (Q3).
   - Type **1** to **4** in *Inspect an analysis by its position* to see each analysis's choices, effect and p-value. *Keep all* with *Nothing* is Q1; *Keep all* with *study_hours* is Q2.
8. Close the window (or refresh the page) to reset for the next person.

## Excel (15 minutes)
1. **Once per laptop:** File > Options > Add-ins. Next to *Manage*, choose **Excel Add-ins**, press **Go**, tick **Analysis ToolPak**, press **OK**. **Data Analysis** appears on the **Data** tab.
2. Double-click `study_a.csv`. Columns: A `grade`, B `sleep_hours`, C `study_hours`, data down to row 197. If every number lands in column A, the laptop uses commas for decimals: fix that before any session.
3. **Way 1:** **Data > Data Analysis > Regression > OK**. Input Y Range `$A$1:$A$197`, Input X Range `$B$1:$B$197`, tick **Labels**, press **OK**. In the `sleep_hours` row, **Coefficients** is the effect and **P-value** the p-value (`1.48E-05` means 0.0000148).
4. **Way 2:** back on the data sheet, run it again with X Range `$B$1:$C$197`.
5. **Remove extreme students:**
   1. Type `extreme` in D1.
   2. In D2 type `=OR(ABS(A2-AVERAGE(A:A))>3*STDEV.S(A:A), ABS(B2-AVERAGE(B:B))>3*STDEV.S(B:B))` and press Enter.
   3. Click D2 and double-click the small square at its bottom-right corner to fill the column.
   4. Click A1, then **Data > Filter**. On the `extreme` arrow, leave only **FALSE** ticked.
   5. Select columns A to C, copy, add a sheet (**+**), click A1, paste. The new sheet ends at row 195.
6. **Ways 3 and 4:** steps 3 and 4 again on the new sheet, with ranges ending at row 195.
7. Close Excel **without saving**.

## PSPP (20 minutes with the install)
1. **Once per laptop:** install PSPP with the Windows installer linked from [gnu.org/software/pspp/get.html](https://www.gnu.org/software/pspp/get.html). The `.sav` files are already in `data/`.
2. **File > Open** → `study_a.sav`.
3. **Way 1:** **Analyze > Regression > Linear…**. Move `grade` into **Dependent** and `sleep_hours` into **Independent(s)**, press **OK**. In the *Coefficients* table, row `sleep_hours`: **B** is the effect, **Sig.** the p-value (`.000` means below 0.0005).
4. **Way 2:** back in the data window, the same with `study_hours` also in Independent(s).
5. **Remove extreme students:**
   1. **Analyze > Descriptive Statistics > Descriptives…**: move `grade` and `sleep_hours` into Variables, tick **Save Z-scores of selected variables as new variables**, press **OK**.
   2. **Data > Select Cases… > If condition is satisfied > If…**: type `ABS(Zgrade) <= 3 AND ABS(Zsleep_hours) <= 3`, confirm, keep **Filtered**, press **OK**.
6. **Ways 3 and 4:** steps 3 and 4 again.
7. Close PSPP **without saving**.

## Practice answer key (set A only)
| Way | Extreme values | Study hours | Effect | p-value | Clear? |
|---|---|---|---|---|---|
| 1 | keep all | ignore | 2.74 | 0.0000148 | yes |
| 2 | keep all | keep equal | 0.11 | 0.87 | no |
| 3 | remove | ignore | 2.70 | 0.0000231 | yes |
| 4 | remove | keep equal | 0.23 | 0.73 | no |

Q1 = 2.74, Q2 = 0.11, Q3 = 2, Q4 = study hours. Set B's answers are in `data/answer_key.json`; there is no need to learn them.

## Running a participant
Follow [README.md](README.md): *Before each participant*, the *Session script* and *Recording*. In short:
1. Make a desktop folder with their code (`P01`) holding fresh `study_a.csv` and `study_b.csv` (and the two `.sav` files for a PSPP person). Never copy the answer key.
2. Read the script, time each task (15 minutes at most), give the SUS after each tool. Don't help: "Do what you would do if I weren't here."
3. The same day, type their row into `results.csv` (code only, no names), then run `python docs/usability/score.py`.
