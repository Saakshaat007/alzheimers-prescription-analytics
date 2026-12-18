# Published tables

No row-level records are published here.

## Pharmacy prescriptions, September 2022 to August 2025

These files were exported from the project's first finished dashboard. [`src/aggregate.py`](../src/aggregate.py) builds
tables with the same columns from the source workbook.

| File | One row per | Coverage |
|---|---|---|
| `monthly_trx.csv` | month, product type, channel | all prescriptions |
| `monthly_spend.csv` | month, product type | all pharmacy dollars |
| `age_gender_channel.csv` | age band, gender, channel | all prescriptions |
| `age_gender_product_type.csv` | age band, gender, product type | all prescriptions |
| `specialty_trx.csv` | specialty, channel | top 25 of 73 specialties |
| `specialty_spend.csv` | specialty, channel | top 10 specialties |
| `product_trx.csv` | product, channel | all 20 products |
| `product_spend.csv` | product, channel | top 15 products |

`trx` is total prescriptions dispensed. `pharmacy_dollars` is the source's "TRx Pharmacy $" field.

## Doctor visits, September 2019 to August 2025

Built by [`src/visits.py`](../src/visits.py). Counts are recorded visits, not national estimates. Blank means the count
was between 1 and 10 and is withheld.

| File | One row per |
|---|---|
| `visits_monthly.csv` | month, drug group |
| `visits_state.csv` | period, state (antibody visits and all visits) |
| `visits_mix.csv` | patient group, drug class, for the last 12 months |

## Results

| File | Contents | Built by |
|---|---|---|
| `results/adoption_model.csv` | adjusted odds ratios with intervals | `visits.py` |
| `results/price_gap.csv`, `results/price_by_product.csv` | the retail and long-term care price gap | `analysis.py` |
| `results/forecast.csv`, `results/forecast_scorecard.csv` | six-month forecast and model tests | `analysis.py` |
| `results/calendar_effect.csv` | trend and calendar effect | `analysis.py` |

The MIT License covers the code only. Rights in the underlying data stay with its provider.
