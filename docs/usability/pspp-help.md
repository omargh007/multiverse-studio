# PSPP help sheet

Open your file from the folder on the desktop: **File > Open**, then `study_a.sav` or `study_b.sav`. You see one row per student, with the columns `grade`, `sleep_hours` and `study_hours`.

## Run a regression
1. Click **Analyze > Regression > Linear...**
2. Move `grade` into **Dependent**.
3. Move into **Independent**:
   - to **ignore** study hours: `sleep_hours` only;
   - to **keep study hours equal**: `sleep_hours` and `study_hours`.
4. Check both boxes list exactly what you want, then press **OK**. The results appear in the output window.
5. In the table **Coefficients (grade)**, find the **sleep_hours** row:
   - **B** is the effect;
   - **Sig.** is the p-value. `.000` means smaller than 0.0005.
6. Go back to the window with your data to run another analysis.

## Remove extreme students
1. Click **Analyze > Descriptive Statistics > Descriptives...**
2. Move `grade` and `sleep_hours` into **Variables**. Tick **Save Z-scores of selected variables as new variables**, then press **OK**. Your data gets two new columns, `Zgrade` and `Zsleep_hours`: how many standard deviations each student is from the average.
3. Back in the data window, click **Data > Select Cases...**
4. Choose **If condition is satisfied** and press **If...**. Type this, then confirm:

   `ABS(Zgrade) <= 3 AND ABS(Zsleep_hours) <= 3`

5. Under **Unselected Cases Are**, keep **Filtered**. Press **OK**.
6. Run your regressions again. The extreme students are now left out.

To bring every student back: **Data > Select Cases...**, choose **All Cases**, press **OK**.
