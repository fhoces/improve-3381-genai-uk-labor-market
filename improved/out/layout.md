# Input layout for the chain behind Table 3

The vendor's profile and company files are licensed by Revelio Labs and are not public. The scripts expect
them reshaped to the two files below (one row per position spell; one row per firm). Column names are ours.

## spells.csv (one row per position spell)

| column | type | meaning |
|---|---|---|
| person_id | text | the person (one LinkedIn profile) |
| position_id | text | the position spell |
| firm_id | text | the employer (the vendor's company id) |
| onet_code | text | O*NET-SOC code of the position, 8 digits as in the label file (for example 11-1011.00); the vendor assigns it (the paper does not say how, PDF p. 7) |
| seniority | integer 1 to 7 | the vendor's seniority level (footnote 3, PDF p. 6) |
| salary | number, pounds a year | salary plus bonuses, observed or the vendor's estimate (footnote 4) |
| start_date | YYYY-MM-DD | start of the spell |
| end_date | YYYY-MM-DD or empty | end of the spell; empty while ongoing |

The extract should hold every spell active at any time from January 2021 to June 2025 (PDF p. 6), UK firms.

## firms.csv (one row per firm)

| column | type | meaning |
|---|---|---|
| firm_id | text | as in spells.csv |
| industry | text | the vendor's industry category (50 categories named on PDF p. 43); used for the industry-by-month effects |

## occ_exposure.csv

Written by code/01_occ_exposure.py from the public label file (columns onet, alpha, ntasks).

## Sample rules (with the place in the paper)

1. Firms with 100 or more unique people on 30 October 2022 (PDF p. 7).
2. Firms with at least one scored employee on that day (needed for Equation (2)).
3. Firms with a positive headcount in every month of the window, August 2021 to June 2025 (PDF p. 6; the
   printed 1,268,013 firm-months is 26,979 firms times 47 months, PDF p. 7).
4. Firm-months whose outcome is zero are dropped for log outcomes, and the low-seniority fraction uses the firm-months
   with at least one low-seniority person (Table 3's counts differ by column, PDF p. 15).
