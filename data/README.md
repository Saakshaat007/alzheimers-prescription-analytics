# Summary tables

National totals for September 2022 to August 2025. No row-level records are published here.

These files were exported from the project's finished dashboard. [`src/aggregate.py`](../src/aggregate.py) builds
tables with the same columns from the licensed workbook.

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

The MIT License covers the code only. Rights in the underlying data stay with its provider.
