# Code for Table 3 of "Generative AI and Labor Market Outcomes: Evidence from the United Kingdom"

What was improved, and how it was checked: see [the report](../IMPROVEMENT-REPORT.md).

Written on 2026-12-17 and 2026-12-18 from the paper (working paper dated 21 December 2025) by an Opus 5.5 agent of the
AI-economy census. A second agent (Opus 5.6) re-ran and checked it on 2026-12-21. The author published no code or data. This folder holds
code written from the paper. The main chain cannot run here: its input is the vendor's (Revelio Labs) profile data,
which are licensed. One input is built from public data: the occupation exposure of Equation (1).

## Scripts (code/)

- `01_occ_exposure.py`: Equation (1). The share of an occupation's tasks labelled E1 by Eloundou et al., weighted
  1.0 for core and 0.5 for supplemental tasks. Reads `inputs/full_labelset.tsv`, writes `out/occ_exposure.csv`
  (one row per O*NET-SOC code). Runs on the real public file.
- `02_firm_panel.py`: from position spells, the firm-month panel (unique people with an active spell, junior and
  senior counts, junior share, mean compensation), the firm exposure on 30 October 2022 (Equation (2)), and the
  sample rules. Writes one panel file, checks that it is balanced, and prints how many firms each rule drops.
- `03_did.py`: Equation (4) (static, the five columns of Table 3) or Equation (3) (event study). Firm and
  industry-by-month fixed effects absorbed by alternating projections; errors clustered by firm. Exposure divided by
  its standard deviation across firms.
- `04_check_table2.py`: a diagnostic. Occupation exposure split at the median, set beside Table 2's means. Writes
  `out/checks.txt`.
- `io_util.py`: reads a CSV and skips the first line of the made-up test files.

## How to run

From `improved/`:

    python3 code/01_occ_exposure.py
    python3 code/02_firm_panel.py --spells SPELLS.csv --firms FIRMS.csv --occ out/occ_exposure.csv --out out/panel.csv
    python3 code/03_did.py --panel out/panel.csv --out out/table3.csv
    python3 code/03_did.py --panel out/panel.csv --out out/figure1.csv --model event --outcome employees
    python3 code/04_check_table2.py

Python 3 with pandas (2.2 or later), numpy, scipy and statsmodels (statsmodels only for the test). The input layout is in
`out/layout.md`.

## Switches

- 01: `--rater gpt4|human`, `--norm share|sum`, `--weights coresupp|equal`, `--untyped drop|core|supp`.
- 02: `--first 2021-08`, `--last 2025-06`, `--min-size 100`, `--size-date 2022-10-30`, `--active overlap|first-day`,
  `--survive all-months|none`.
- 03: `--model static|event`, `--fe industry-month|month`, `--correction reghdfe|none`, `--share-zero drop|keep`,
  `--outcome COLUMN`; for the event model only, `--ref -1`, `--tmin -15`, `--tmax 30`.

Every choice the paper does not settle is in `out/choices.tsv`, with the place in the paper.

## Inputs and how to get them

- `inputs/full_labelset.tsv`: public task labels of Eloundou et al., repository openai/GPTs-are-GPTs on GitHub,
  data folder (address, date and sha256 in `inputs/SOURCES.tsv`).
- Position spells and firms: Revelio Labs (commercial). Access only under a licence from the vendor. The
  paper's extract was downloaded on 12 August 2025 (PDF p. 5).

## Test (test/)

`python3 test/run_test.py` builds tiny made-up files (first line "MADE UP, FOR EXECUTION ONLY") with a planted
effect, runs 02 and 03, checks the results, writes only "passed" or "failed" per check to `test/RESULT.txt`, and
deletes the made-up files and their outputs. It also checks that the within estimator equals a dummy-variable
regression in statsmodels on an unbalanced made-up panel. No number from the made-up files is a result.

## What was compared with the paper

Only the occupation exposure, as a diagnostic (`out/checks.txt`): the paper's 384 occupations are the vendor's
categories, not the O*NET list. The main output (Table 3, Employees, -0.003 with standard error 0.002 on
1,268,013 firm-months) needs the vendor data.
