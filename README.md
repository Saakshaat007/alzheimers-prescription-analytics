<div align="center">

# Alzheimer's Drug Market Analytics

### Alzheimer's care is moving to infusions that pharmacy data can't see

Two U.S. datasets, 51.3 million prescriptions and 154 thousand recorded doctor visits, turned into a tested
pipeline, a seven-page interactive dashboard, and answers a brand or market-insight team could use.

[![Live dashboard](https://img.shields.io/badge/Open_the_live_dashboard-257de0?style=for-the-badge)](https://saakshaat007.github.io/alzheimers-prescription-analytics/)

[![CI](https://github.com/Saakshaat007/alzheimers-prescription-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/Saakshaat007/alzheimers-prescription-analytics/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![SQL](https://img.shields.io/badge/SQL_(DuckDB)-FFF000?logo=duckdb&logoColor=black)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)
[![License: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)

[**Dashboard**](https://saakshaat007.github.io/alzheimers-prescription-analytics/) ·
[Findings](docs/findings.md) ·
[Methodology](docs/methodology.md) ·
[Analysis notebook](notebooks/01_market_analysis.ipynb) ·
[SQL](sql)

</div>

<a href="https://saakshaat007.github.io/alzheimers-prescription-analytics/">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/overview_dark.png">
  <img alt="Dashboard overview: monthly antibody visits rise from zero and pass older drugs in July 2025, beside five key findings" src="docs/images/overview_light.png">
</picture>
</a>

## The problem

Since 2021, antibody infusions (Aduhelm, Leqembi and Kisunla) have joined a market long made up of cheap generic
pills. They are mostly given in clinics, so a team that tracks the market through pharmacy prescriptions has a blind
spot. This project puts pharmacy and doctor-visit data side by side to ask how big that blind spot is, who the new
drugs reach, and what is happening to the old market.

## What it found

| Finding | Evidence | What to do with it |
|---|---|---|
| **Pharmacy data misses the new market** | Antibodies were 52% of recorded drug visits in July and August 2025, but only 484 of 51.3M pharmacy prescriptions | Don't size this market from pharmacy data alone |
| **The new drugs mostly added visits** | Antibody visits went from 239 to 16,918 a year, while visits for older drugs fell 10% | Plan for clinic and infusion capacity, not just switching |
| **Adoption is very uneven** | Florida and Texas supply 53% of antibody visits; four states with 30 or more visits show none | Look at access state by state |
| **Insurance matters, even at the same age** | Medicare visits have 4.8 times the odds of commercial ones (95% interval 3.5 to 6.8) | Check commercial coverage barriers |
| **Retail brings in 2.4 times the dollars per prescription** | $570 against $239 in long-term care, and product mix explains none of it | Ask for days of supply before negotiating on price |
| **The monthly dips are the calendar** | Month length and workdays explain 74% of the movement around the trend | Compare months on a calendar-adjusted basis |

The evidence and caveats for each are in [`docs/findings.md`](docs/findings.md).

> **Visits aren't patients.** Infusion patients come in 13 to 26 times a year, pill patients far less. Under plausible
> assumptions, antibodies' 46% share of visits across the two drug types could be only 6% to 21% of patients. The
> dashboard has a calculator for testing this.

## The dashboard

Seven pages, each opening with its main point. Every chart has hover details and a data table, and the page supports
dark mode and small screens. **[Open it →](https://saakshaat007.github.io/alzheimers-prescription-analytics/)**

<table>
<tr>
<td width="50%"><b>New drugs</b>: launch curves and a visits-to-patients calculator<br><br>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/launches_dark.png"><img src="docs/images/launches_light.png" alt="Launch curves for Leqembi, Kisunla and Aduhelm, and a calculator with two sliders"></picture></td>
<td width="50%"><b>Who and where</b>: state map, adjusted odds, patient groups<br><br>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/patients_dark.png"><img src="docs/images/patients_light.png" alt="Tile map of antibody share of visits by state, with odds ratios and age groups below"></picture></td>
</tr>
<tr>
<td width="50%"><b>Price gap</b>: the same drugs, less than half the dollars<br><br>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/price_dark.png"><img src="docs/images/price_light.png" alt="Dot plot comparing retail and long-term care dollars per prescription for 15 products"></picture></td>
<td width="50%"><b>Forecast</b>: six months ahead, with the model scorecard<br><br>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/outlook_dark.png"><img src="docs/images/outlook_light.png" alt="Forecast of generic prescriptions with a range, and average miss for five models"></picture></td>
</tr>
</table>

## How it works

```mermaid
flowchart LR
  A["Pharmacy extract<br/>202,499 rows"] --> C["aggregate.py"]
  B["Doctor-visit extract<br/>496,791 rows"] --> D["visits.py<br/>clean, withhold small<br/>counts, adoption model"]
  C --> E["Published tables<br/>data/"]
  D --> E
  E --> F["analysis.py<br/>price gap, backtest,<br/>forecast"]
  E --> G["SQL queries<br/>DuckDB"]
  F --> H["Dashboard<br/>GitHub Pages"]
  E --> H
  E --> I["CI: lint, SQL,<br/>20 tests"]
```

| Method | Why it was used |
|---|---|
| **Logistic regression with state effects** | Medicare patients are also older. The model separates the two, and intervals come from resampling whole states because visits within a state aren't independent. |
| **Kitagawa decomposition** | Splits the price gap exactly into product mix and dollars for the same drug. |
| **Rolling backtest** | Five models forecast from 18 past starting points using only earlier months. A test proves no future data leaks in. |
| **SQL window functions** | Quarterly growth, aligned launch curves, cumulative state share and rank comparisons in [four queries](sql). |

### Forecast scorecard

Average miss when forecasting past months:

| Model | 1 month | 3 months | 6 months |
|---|---|---|---|
| **Trend and calendar** | **1.7%** | **2.0%** | **3.0%** |
| Damped trend smoothing | 2.9% | 3.1% | 3.5% |
| Last month | 3.7% | 2.6% | 4.2% |
| Drift | 3.8% | 2.8% | 4.4% |
| Same month last year | 4.3% | 4.2% | 4.4% |

With 13 to 18 tests per horizon, this ranking is a guide, not proof.

## The error that changed the story

My first version of the monthly chart showed a sharp zigzag, and I read it as a monthly refill cycle. It wasn't real.
The table still held separate Retail and Non-Retail rows, so each line had two points in every month.

Adding the channels together removed the pattern and nearly doubled the May 2023 generic figure, from 795,308 to
1,421,884. A second check found a filter looking for `LONG TERM CARE` when the data says `LONG-TERM CARE`. It returned
an empty chart and no error.

Now the pipeline stops on any label it doesn't know, and tests check that independent tables agree on the same total.

## Run it

```bash
git clone https://github.com/Saakshaat007/alzheimers-prescription-analytics.git
cd alzheimers-prescription-analytics
pip install -r requirements.txt
make all      # analysis, dashboard, lint and tests
make sql      # print the query results
```

Then open `docs/index.html`.

| Path | Contents |
|---|---|
| [`src/`](src) | Two data pipelines, the analysis and the dashboard builder |
| [`sql/`](sql) | Four DuckDB queries over the published tables |
| [`data/`](data) | Published summary tables and model results, with a data dictionary |
| [`notebooks/`](notebooks) | The [full analysis](notebooks/01_market_analysis.ipynb) with outputs, and the [original coursework dashboard](notebooks/02_original_coursework_dashboard.ipynb) |
| [`docs/`](docs) | Findings, methodology and the live dashboard |
| [`tests/`](tests/test_project.py) | 20 tests: cleaning rules, reconciliation, leakage and reproducibility |

## Limits

- Visits are recorded counts, not national estimates. Uneven panel coverage would show up as state differences.
- The odds describe patterns in visits. They don't show that insurance causes the difference.
- Dollars are pharmacy dollars as reported. They aren't manufacturer revenue or patient cost.
- The data has no days of supply, so lower prices and shorter fills can't be told apart.

## Data

Both extracts were provided for graduate coursework (DAAN 871, Penn State). The row-level files aren't included; only
summary tables are published, and state counts from 1 to 10 are withheld. See [`data/README.md`](data/README.md).

Code is under the [MIT License](LICENSE), which doesn't cover the data.

---

**Saakshaat Saini** · [GitHub](https://github.com/Saakshaat007)
