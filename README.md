# Improvement of "Generative AI and Labor Market Outcomes: Evidence from the United Kingdom" (Klein Teeselink)

Working paper dated 21 December 2025 (the author's page lists it as "Generative AI Exposure and Labour Market Outcomes: Evidence from the
United Kingdom").

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from
the paper by the census project, from the raw job-spell records to Table 3, plus the occupation exposure built by the project from
public task labels. It has checks on made-up files. Everything is in `improved/`. It holds none of the author's materials and no input
data, not even the public label file.

## Where to get the original materials

- **The paper**: listed on the author's page of working papers, https://sites.google.com/view/boukekleinteeselink/working-papers, which
  links to SSRN. The author published no code and no data for it. Section 2 of the report lists the places searched.
- **Task labels of Eloundou and others** (public, another study's file): https://github.com/openai/GPTs-are-GPTs, file
  `data/full_labelset.tsv`. Save it as `improved/inputs/full_labelset.tsv`. Its checksum is in `improved/inputs/SOURCES.tsv`.
- **Records of job spells and firms**: sold under licence by Revelio Labs. No public file replaces them.

## Running

Python 3 with pandas, numpy and scipy (statsmodels for the test only). From `improved/`, with the label file in `inputs/`:

    python3 code/01_occ_exposure.py     # occupation exposure, writes out/occ_exposure.csv
    python3 code/04_check_table2.py     # comparison with Table 2, writes out/checks.txt
    python3 test/run_test.py            # made-up files, needs no input

The steps that need the vendor's records are in `improved/README.md`.
