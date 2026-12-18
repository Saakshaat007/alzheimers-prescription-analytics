# Methodology

## Sources

| | Pharmacy prescriptions | Doctor visits |
|---|---|---|
| Rows | 202,499 | 496,791 |
| Period | Sep 2022 to Aug 2025 | Sep 2019 to Aug 2025 |
| Measures | Prescriptions, pharmacy dollars | Recorded visits |
| Detail | Product, age, gender, specialty, channel | Product, age, gender, payer, state |

## Cleaning the visit data

| Problem found | What was done |
|---|---|
| 87% of rows have no visit count (434,806) | Left out; the remaining 61,985 rows hold 154,387 visits |
| One fully blank row, which appeared as the year 1900 | Removed |
| Three measure columns with identical values | Kept one |
| "LOUISIANNA" | Corrected |
| A year-month code where January 2023 is `20231` and October is `202310` | Ignored; the date column is used |

Unknown products, states, channels or product types stop the run with an error.

## Drug groups

- **Antibodies:** Leqembi, Kisunla, Aduhelm.
- **Older (symptomatic) drugs:** donepezil, memantine, galantamine and rivastigmine products, including brands.
- **Other:** Rexulti and Risperdal Consta, which are antipsychotics. They count towards all visits only.

## Adoption model

Outcome: whether a visit in the last 12 months was for an antibody rather than an older drug. Inputs: payer, age group
and gender, with a separate baseline for each state. States need at least 100 visits and one antibody visit, which
leaves 33.

Visits in one state share clinics and patients, so treating them as independent would make the intervals far too
narrow. Whole states are resampled 500 times instead. A very small ridge penalty (0.01) keeps the sparsest states
stable.

## Price gap

For product *p* and channel *c*, let *s* be the product's share of prescriptions and *r* its dollars per prescription:

- mix = sum of (s_retail − s_ltc) × average r
- same drug, different dollars = sum of (r_retail − r_ltc) × average s

The two parts add up to the gap exactly. It uses the 15 largest products by spending, which cover over 99.9% of dollars.

## Forecast

The model regresses the log of monthly generic prescriptions on a straight trend, the days in the month and the
workdays in the month (excluding federal holidays). Four simpler methods serve as comparisons.

The first test forecast is made after 18 months of data, then again after each later month. A test changes the final
month and checks that no earlier forecast moves. The published range around the forecast uses the largest past miss up
to each horizon. It is not a formal confidence interval.

## Privacy

No row-level records are published. Counts from 1 to 10 are withheld in the state and patient-group tables.
