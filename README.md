<div align="center">

# Alzheimer's Prescription Analytics

### Who prescribes Alzheimer's drugs, to whom, and through which channel

An interactive dashboard built on 51.3 million U.S. prescriptions, for pharma commercial and market-insight teams.

[![Live dashboard](https://img.shields.io/badge/Open_the_live_dashboard-257de0?style=for-the-badge)](https://saakshaat007.github.io/alzheimers-prescription-analytics/)

[![CI](https://github.com/Saakshaat007/alzheimers-prescription-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/Saakshaat007/alzheimers-prescription-analytics/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)
[![License: MIT](https://img.shields.io/badge/code-MIT-blue)](LICENSE)

</div>

<a href="https://saakshaat007.github.io/alzheimers-prescription-analytics/">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/dashboard_dark.png">
  <img alt="Dashboard with four headline figures and four charts: monthly trend, age and gender, prescriber specialty, and product by channel" src="docs/images/dashboard_light.png">
</picture>
</a>

## What the data shows

| Finding | Evidence | Why it matters |
|---|---|---|
| **Retail earns far more per prescription** | Retail has 56% of prescriptions but 75% of pharmacy dollars: about $570 each, against $240 in long-term care | Volume alone misstates where the money is |
| **Neurology is the retail specialty** | It ranks 4th by volume (8.2M) but 1st by pharmacy dollars ($4.6B), and 92% of its prescriptions are retail | Retail and long-term care need different prescriber targets |
| **Four specialties write 73% of prescriptions** | Internal medicine 10.3M, nurse practitioners 9.8M, family practice 8.8M, neurology 8.2M | A short target list covers most of the market |
| **Brands are fading** | Monthly brand volume fell 55%, from 19,183 to 8,633, while generics grew 11% | Generics are already 99% of prescriptions |
| **Two molecules carry the market** | Donepezil HCl and memantine HCl make up 88% of prescriptions | Supply or price changes in either affect most patients |

<table>
<tr>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/brand_decline_dark.png">
  <img alt="Line chart of monthly brand prescriptions falling from 19,183 in September 2022 to 8,633 in August 2025, with branded generics close to zero" src="docs/images/brand_decline_light.png">
</picture>
</td>
<td width="50%">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/ltc_age_dark.png">
  <img alt="Bar chart of long-term care prescriptions by age and gender; women aged 85 and over are the largest group at 6.8 million" src="docs/images/ltc_age_light.png">
</picture>
</td>
</tr>
</table>

## The error that changed the story

My first version of the monthly chart showed a sharp zigzag, and I read it as a monthly refill cycle. It wasn't real.
The table still held separate Retail and Non-Retail rows, so each line had two points in every month.

Adding the channels together removed the pattern and nearly doubled the May 2023 generic figure, from 795,308 to
1,421,884. A second check found a filter looking for `LONG TERM CARE` when the data says `LONG-TERM CARE`. It
returned an empty chart and no error.

Both are now guarded in code: the pipeline stops on any unknown label, and the tests check that each month appears
once per series and that independent tables agree on the same total.

## How it works

```mermaid
flowchart LR
  A["Licensed workbook<br/>202,499 rows<br/>(not published)"] --> B["aggregate.py<br/>check labels, sum"]
  B --> C["8 summary tables<br/>data/*.csv"]
  C --> D["build_dashboard.py"]
  D --> E["docs/index.html<br/>GitHub Pages"]
  C --> F["pytest<br/>totals reconcile"]
```

| Path | Contents |
|---|---|
| [`src/aggregate.py`](src/aggregate.py) | Cleans the source workbook and builds the summary tables |
| [`src/build_dashboard.py`](src/build_dashboard.py) | Embeds the tables in the dashboard template |
| [`data/`](data) | The published summary tables, with a data dictionary |
| [`notebooks/`](notebooks/exploration_and_dashboard.ipynb) | The original exploration and ipywidgets dashboard |
| [`tests/`](tests/test_project.py) | Reconciliation and regression tests |

## Design choices

- **Brands get their own scale.** Beside 1.4M generic prescriptions a month, the brand decline looks like a flat line at zero.
- **Products are compared by channel share.** A volume heatmap showed only the two largest drugs; shares make every product readable.
- **Every chart has a data table,** and the page supports dark mode and small screens.

## Run it

```bash
git clone https://github.com/Saakshaat007/alzheimers-prescription-analytics.git
cd alzheimers-prescription-analytics
pip install -r requirements.txt
python src/build_dashboard.py
python -m pytest
```

Then open `docs/index.html`. With access to the source workbook, `python src/aggregate.py workbook.xlsx` rebuilds the tables.

## Limits

- The data describes prescriptions, not patients, so it can't show diagnosis rates or how many people are treated.
- Dollars are pharmacy dollars as reported in the source. They aren't manufacturer revenue or patient cost.
- The gap in dollars per prescription isn't adjusted for product mix or days of supply.
- Long-term care is the only non-retail channel in this extract.

## Data

The source is a National Prescription Audit (NPA) extract used in graduate coursework (DAAN 871, Penn State). The
row-level file is licensed and isn't included. See [`data/README.md`](data/README.md) for what is published.

Code is under the [MIT License](LICENSE), which doesn't cover the data.

---

**Saakshaat Saini** · [GitHub](https://github.com/Saakshaat007)
