# User guide

Multiverse Studio answers one question: **does a finding hold up** when you make the other reasonable choices in analysing it? You need a table of data and a question of the form "does X affect Y?". No code.

## 1. Start the app
Install it once (see [Install](../README.md#install)), then run:

```bash
python -m multiverse_studio
```

The app opens in your browser. It runs only on your computer, and your data does not leave it. To stop it, close the terminal window or press `Ctrl+C` in it.

For light or dark mode, open the **⋮** menu at the top right, then Settings. **Display** makes the text larger, for example on a projector.

## 2. Prepare your table
- A CSV, text or Excel file (`.xlsx`). Only the first Excel sheet is read.
- One row per person or case, one column per measurement, column names in the first row.
- Delete names and ID numbers. The app may otherwise suggest keeping an ID equal, which means nothing.
- A yes/no column can hold 0 and 1, two words, or two other numbers such as 1 and 2.
- Put the columns that matter most early: the app suggests keeping equal the first four other columns it can use.

How the app reads a column:

| It shows | Meaning | As the outcome |
|---|---|---|
| Number | any numbers | linear regression |
| Yes / no | exactly two values | logistic regression |
| Count | whole numbers from 0, with 3 to 50 different values | Poisson regression |
| Category, Text, Date | words or dates | cannot be the outcome or the factor |

A column that holds only whole numbers, such as a rating from 1 to 10, is read as a count and gets Poisson regression. If it is really a score or a measurement, pick **Linear regression** under **Model** in the same step. If a few cases have far larger counts than the rest (deaths per storm, say), pick **Negative binomial regression**: Poisson assumes the counts vary little and then reports more certainty than the data justify.

## 3. Walk through an example
The examples are made-up data where the true answer is known, so you can see whether the method finds it.

### Your data
Under **Or try an example with a known answer**, pick **Hidden common cause**, then **Use this example**. In this data, sleep has no direct effect on grades: study time drives both.

![Start screen with the data block open](screenshots/guide/start.png)

To use your own file instead, upload it under **Load your table (CSV or Excel)**.

### Your question
Choose `grade` under **What do you want to explain?** and `sleep_hours` under **What might affect it?** If a column holds two words, or a yes/no outcome holds two numbers other than 0 and 1, the app also asks which value the effect is about.

Leave **Blind mode** on. Your plan is then locked, with a fingerprint, before any result is shown.

### Analysis choices
Every option you leave ticked is one that a careful person could defend. The app runs every combination, here 90.

![Suggested analysis choices](screenshots/guide/choices.png)

Untick what you could not defend, then press **Use these choices**. Do not tick both "As is" and "Log scale" for the factor: the typical effect would mix two scales.

Under **Things to keep equal**, the box **Columns to keep equal, in the order to add them** starts with the first four usable columns of your file. Replace them with the columns that could fake the effect for your question (up to six), and put the ones you are surest about first: the options are "Nothing", then the first column, then the first two, and so on. Leave out anything that is a result of your factor or of your outcome; the fairness step checks this too.

**Does the effect depend on something else?** This optional question sits at the top of the choices, folded away. Open it to test a claim such as "the effect is larger for women" or "the effect grows with storm damage": pick the column the effect may depend on (a number, or a column of two values). Every analysis then reports **how much the effect grows** per unit of that column, or for one value rather than the other (an interaction), not the effect itself, and the verdict, the curve and the exports say so. The app asks the fairness questions about that column too. Leave it at "No, one effect for everyone" for an ordinary question.

### Fair comparisons
For each variable, answer four questions: does it happen before the factor, could the factor cause it, could the outcome cause it, and could it affect the outcome? For the example, answer Yes, No, No, Yes for `study_hours` and `has_job`, Yes, No, No, No for `year`, and Not sure, No, No, No for `tiredness`.

![Fairness questions](screenshots/guide/fairness.png)

Keeping equal something that the factor or the outcome causes distorts the effect, so those analyses are left out of the verdict. Something that comes first and could affect the outcome is a common cause: *not* keeping it equal can fake an effect, so analyses that leave it out are left out too. In the example, these are `study_hours` and `has_job`. If you skip a question, the analyses are kept and the results say what was not checked. Press **Use these answers**.

Answers belong to your question. If you change the outcome or the factor, the questions start blank. Go back to an earlier question and its answers return, until you load other data.

### Run
Open **Run settings**. The **Luck check** removes the effect of the factor from your data, resamples the rows and runs every analysis again, to see how often data with no effect give a pattern as strong as yours (the bootstrap under the null of Simonsohn, Simmons and Nelson). It starts at 500 draws, the number the verdict rule is defined with. Fewer draws run faster but a real effect is sometimes labelled fragile, so use fewer only while exploring.

Press **Lock plan and run**. You can cancel while it runs.

## 4. Read the results
![Verdict and specification curve](screenshots/guide/results.png)

### The verdict
| Label | Meaning |
|---|---|
| **Consistent** | The luck check is passed (p below 0.05) and at least 90% of analyses point the same way |
| **Depends on choices** | The luck check is passed, but the direction changes with the choices |
| **Fragile** | The luck check is not passed |

If you skip the luck check, "passed" instead means that at least half of the analyses are significant. Read the numbers under the label, not only the label.

The example is **Fragile**, which is right: there is no direct effect to find.

### Before and after the fairness check
When some analyses were left out as unfair, a box under the verdict shows two results side by side: **Every analysis**, as if nothing had been checked, and **Fair analyses only**, which is your result. A sentence underneath says whether leaving the unfair analyses out changed the answer. In the **Collider trap** example, counting them makes sleep look like it lowers grades (Consistent); without them the result is Fragile. The luck check is run on the fair analyses only.

### The curve
Each dot is one analysis, sorted by the effect it found, with its 95% interval (99% if you chose a significance level of 0.01). Blue is significant in the typical direction, orange is significant in the opposite direction, grey is not significant, and a hollow dot is left out. The rows underneath show the choices behind each dot. Click a dot, or type its position, to see that analysis and its code. Its heading gives its position on the curve and its own analysis number, which the saved files use.

In the example, 10 of the 14 analyses that keep nothing equal find a significant link between more sleep and higher grades. They leave out the common causes, so they are hollow dots. None of the 42 fair analyses is significant.

### Repeated analyses
Different choices sometimes lead to exactly the same rows and model, for example keeping `has_job` equal among students who all have a job. The app spots these repeats, counts each distinct analysis once in the verdict and the luck check, and draws it once on the curve. A note under the verdict says how many fair analyses repeat another: 24 of the 66 in the example.

### Which choice matters most, and cherry-picking
![Which choice matters most, and the cherry-pick check](screenshots/guide/checks.png)

**Which choice matters most?** shows how much of the variation in the effect each choice explains. Here it is what you keep equal.

Open **What each choice does** to see why. For every option it lists how many fair analyses used it, their typical effect and how many are significant, with one sentence such as "With "weight" the effect almost disappears". This is where you see whether an effect shrinks, vanishes or turns around when you keep something equal.

Under **Cherry-pick check**, type an effect that someone reported (here 2.5). The app says whether it is typical of the fair analyses or one of the most favourable, and whether most analyses point the other way.

### Ready-to-use text
Methods and results paragraphs written from your run. Read them before you use them.

## 5. Save, share and reopen
![Save and share](screenshots/guide/save.png)

| Button | You get |
|---|---|
| `Save .py` | A script that repeats the analysis. It needs Python with Multiverse Studio installed |
| `Save .json` | Every analysis, the verdict, the plan and software versions |
| `Save .msession` | A file to reopen the analysis in the app |
| `Save .pdf` | A report to print or send |
| `Save .csv` (or `.xlsx`) | The exact data file the analysis used. Keep it next to the script |

The script and the JSON report name only the data file, not where it is on your computer. To run the script elsewhere, put the data file next to it. The analysis file (`.msession`) does contain the location of your data file, which can include your user name, because the app needs it to reopen the analysis. Check before you share it.

**Reopen** with **Reopen a saved analysis** in the data block. The data file must still be where it was. If it has changed, the old results are not shown and you run the plan again; the change is recorded. The app keeps copies of the files you load in a folder named `Multiverse Studio` in your home folder.

**Changing the plan after you have seen results** is allowed. Press **Edit** and the app warns you. As soon as you change something, the results are cleared and the change is recorded. The note appears with later results, in the saved report and analysis files, and at the top of the script.

## 6. Before you report
- Keep the luck check at 500 draws.
- Report the numbers (how many analyses, typical effect, how many significant), not only the label.
- A consistent result means the answer does not depend on these choices. It does not prove that X causes Y.
- The fairness rules are only as good as your answers about what causes what.

## If something goes wrong
| You see | What to do |
|---|---|
| The file could not be loaded | Save it as "CSV UTF-8" or `.xlsx` and load it again |
| Your column is not in the list | It was read as category, text or date. Recode it as numbers or two values |
| Many analyses "Could not be fitted" | Too few rows after filtering (at least 10 are needed), the same column is used to keep equal and to pick who to include, or a group always gives the same yes/no answer or has only zero counts |
| The run takes long | Untick some choices, lower **Most analyses to run**, or use fewer luck-check draws while exploring |
