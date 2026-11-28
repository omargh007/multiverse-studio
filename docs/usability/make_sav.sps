* Turn the two study CSV files into PSPP data files (.sav).
* Run inside docs/usability/data:  pspp ../make_sav.sps.

GET DATA /TYPE=TXT /FILE='study_a.csv' /ARRANGEMENT=DELIMITED /DELIMITERS=','
  /FIRSTCASE=2 /VARIABLES=grade F8.1 sleep_hours F8.1 study_hours F8.1.
SAVE OUTFILE='study_a.sav'.

GET DATA /TYPE=TXT /FILE='study_b.csv' /ARRANGEMENT=DELIMITED /DELIMITERS=','
  /FIRSTCASE=2 /VARIABLES=grade F8.1 sleep_hours F8.1 study_hours F8.1.
SAVE OUTFILE='study_b.sav'.
