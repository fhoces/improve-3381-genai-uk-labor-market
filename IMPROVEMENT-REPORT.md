# Improvement report: Generative AI and Labor Market Outcomes: Evidence from the United Kingdom

| | |
|---|---|
| Study | Generative AI and Labor Market Outcomes: Evidence from the United Kingdom (the author's page lists it as Generative AI Exposure and Labour Market Outcomes: Evidence from the United Kingdom) |
| Authors | Bouke Klein Teeselink, 2025 |
| Version used | Working paper dated December 21, 2025. Listed at https://sites.google.com/view/boukekleinteeselink/working-papers, which links to SSRN |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code written by the census project, not run on the author's data; marks "our code" and "occupation exposure built by us from public labels" |
| Date | 17 and 18 December 2026 (searches, plan, code, checks); 21 December 2026 (second check, corrections, this report) |
| Done by | Claude Opus 5.5 (searches, plan, code and checks) and Claude Opus 5.6 (second check, corrections, report), under the census project's improvement protocol |
| Cost | 5.85 dollars at API list prices: 4.33 for the plan, code and checks of 18 December and 1.52 for the second check |

## 1. Summary
The paper compares UK firms with more and less exposure to large language models, before and after November 2022. One
standard deviation more exposure goes with 0.3 percent fewer employees (Table 3, Employees: -0.003, standard error
0.002). The author published no code and no data. This work adds Python code from the raw records to Table 3, which
moves the study from 3 to 4 of 7: code now exists, though it cannot be run without the vendor's licensed records.

## 2. What the author published
The paper only. Places searched on 17 December 2026:

- GitHub: two searches on the title, and the lists of the author's two accounts. Nothing for this paper. Two
  repositories are close in subject. One holds scores of the International Labour Organization by occupation, which this
  paper does not use. The other is the data of another paper, on university degrees.
- OSF, Harvard Dataverse and Zenodo: no deposit for this paper.
- The author's page of working papers: a link to SSRN only.
- openICPSR: not searched. The site answered with an error.
- SSRN and ResearchGate: not opened. SSRN is closed to scripts under the project's rules, and ResearchGate refused.

## 3. What was improved
- `code/01_occ_exposure.py` computes the exposure of each occupation (Equation 1) from the public task labels of
  Eloundou et al. It runs on the real file and scores 873 occupations. The scores are in `out/occ_exposure.csv`.
- `code/02_firm_panel.py` turns records of job spells into a table of firms by month: people employed, junior and senior
  people, mean pay. It computes each firm's exposure on 30 October 2022 (Equation 2) and applies the sample rules.
- `code/03_did.py` estimates the five columns of Table 3 (Equation 4) and the month-by-month version (Equation 3).
- `code/04_check_table2.py` sets the occupation exposure beside the means in Table 2.
- `out/layout.md` states the input files the code expects.

## 4. How it was checked
The checks were run by the census project's agents on 18 December and again on 21 December 2026.

- **Main output (Table 3, Employees, -0.003): not run.** The vendor's records are licensed.
- **Second run: same outputs.** The occupation scores and the test results were identical. One line of `out/checks.txt`
  (the printed sum) had been added by hand. The script now writes it, with the same numbers.
- **Execution test on made-up files: passed, 19 of 19 checks.** The sample rules keep the right firms. Headcounts and firm
  exposure equal the planted ones. The planted effect falls inside its 95 percent interval. The coefficient, its
  standard error and the adjusted R-squared equal those of a standard statistics library. No estimate from the made-up
  files is kept.
- **Occupation exposure against Table 2: a diagnostic, not a match test.** The paper uses 384 occupation categories
  of the vendor. Ours are the 873 O*NET occupations. No choice was made from these numbers.

| Mean exposure of occupations | Ours, GPT-4 labels | Ours, human labels | Printed, Table 2 |
|---|---|---|---|
| Below the median | 0.037 | 0.029 | 0.045 |
| Above the median | 0.240 | 0.260 | 0.263 |

- **Size of the panel, by arithmetic: agrees.** 26,979 firms times 47 months is 1,268,013, the count in Table 3.

The second check corrected four things in the code. None of them changes the estimate for Employees, tested on made-up files.
- The low-seniority fraction used every firm-month. Table 3 prints 1,267,955 for it, the same count as for low-seniority
  employment. The code now leaves out firm-months with no low-seniority person.
- The adjusted R-squared counted too many parameters. The difference is far below the three decimals the paper prints.
- A firm listed twice in the input was counted twice. The script now stops.
- Three switches of the month-by-month model were ignored by the Table 3 model. The script now stops when they are given.

The panel script also prints now how many firms each sample rule drops.

## 5. What it does not do
- It does not reproduce Table 3. The steps from the vendor's records onward were run on made-up files only.
- It does not cover job postings (Tables 4 and A1), the splits by pay and region, or the robustness tables.
- The estimate is for firms in the United Kingdom with 100 or more employees, not for the United States.

## 6. Choices the paper does not state
All 24 are in `out/choices.tsv`, with the place in the paper and the reason. The ones that matter most:

- Labels: those given by GPT-4. The paper does not say whether it used these or the human ones. Switch: `--rater human`.
- Equation 1: divided by the sum of the weights. The text says "share", the printed equation is a sum. Switch: `--norm sum`.
- Occupation of each person: read from the vendor's records. The paper describes this step for job postings only.
- Months: August 2021 to June 2025, the 47 months that give the printed count. The text says 15 months before and 30
  after. Switches: `--first` and `--last`.
- Firms that stayed in business: people employed in every one of the 47 months. The paper's data start in January 2021,
  so its rule may cover 54 months.
- Industry effects: the vendor's industry categories by calendar month (pages 25 and 43 of the PDF).

## 7. How to get the data
- Task labels of Eloundou et al.: public, at
  https://raw.githubusercontent.com/openai/GPTs-are-GPTs/main/data/full_labelset.tsv. Save the file as
  `inputs/full_labelset.tsv`. It is another study's public file and is not in this repository. Its sha256 is in `inputs/SOURCES.tsv`.
- Records of job spells and firms: sold under licence by Revelio Labs. Nothing was obtained. No public file gives the
  employment of named UK firms by month and occupation.

Whoever runs the code on the records can compare with Table 3. The main output matches if the coefficient rounds to
-0.003 with one star and the count is 1,268,013.

## 8. How to run it
Python 3 with pandas, numpy and scipy (statsmodels for the test only). Run with Python 3.11.11, pandas 2.2.3, numpy
1.26.4, scipy 1.13.1 and statsmodels 0.14.6. From the folder `improved/`:

```
python3 code/01_occ_exposure.py
python3 code/04_check_table2.py
python3 test/run_test.py
python3 code/02_firm_panel.py --spells SPELLS.csv --firms FIRMS.csv --occ out/occ_exposure.csv --out panel.csv
python3 code/03_did.py --panel panel.csv --out table3.csv
```

The first two need the public label file. The third needs nothing. The last two need the vendor's records.

## 9. Files
- The author published no code or data, so there are no original materials to point to but the paper.
- improved/ (the files of this work): `README.md`; `code/`, the four scripts and a helper; `out/`, the occupation scores,
  the diagnostic, the choices and the input layout; `test/`, the execution test and its result; `inputs/`, the source
  list, without the label file.
