import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import analysis  # noqa: E402
import visits  # noqa: E402
from aggregate import build_tables, clean  # noqa: E402
from build_dashboard import build  # noqa: E402
from run_sql import run  # noqa: E402


def table(name):
    return pd.read_csv(ROOT / "data" / f"{name}.csv")


def raw_rows(channel="LONG-TERM CARE"):
    """Synthetic rows in the source workbook's layout."""
    base = {"Product Sum": "DRUG A", "Brand/Generic": "GENERIC", "Gender": "FEMALE", "Age": "85 +",
            "Month": "2023-05-01", "Physician Specialty": "NEUROLOGY"}
    return pd.DataFrame([
        {**base, "Sales Channel": "COMBINED RETAIL", "TRx": 10, "TRx Pharmacy $": 100},
        {**base, "Sales Channel": channel, "TRx": 5, "TRx Pharmacy $": 20},
        {**base, "Sales Channel": channel, "TRx": 2, "TRx Pharmacy $": 8, "Gender": "MALE"},
    ])


def test_tables_agree_on_total_prescriptions():
    names = ["monthly_trx", "age_gender_channel", "age_gender_product_type", "product_trx"]
    assert {table(n)["trx"].sum() for n in names} == {51_261_861}


def test_tables_agree_on_channel_totals():
    totals = [table(n).groupby("channel")["trx"].sum().to_dict()
              for n in ["monthly_trx", "age_gender_channel", "product_trx"]]
    assert totals[0] == totals[1] == totals[2]


def test_every_month_is_present_once_per_series():
    monthly = table("monthly_trx")
    assert monthly["month"].nunique() == 36
    assert not monthly.duplicated(["month", "product_type", "channel"]).any()
    assert not table("monthly_spend").duplicated(["month", "product_type"]).any()


def test_aggregation_sums_rows():
    tables = build_tables(clean(raw_rows()))
    assert tables["monthly_trx"]["trx"].tolist() == [7, 10]
    assert tables["monthly_spend"]["pharmacy_dollars"].tolist() == [128]
    assert set(tables["age_gender_channel"]["age_band"]) == {"85+"}


def test_aggregation_keeps_the_published_schema():
    for name, frame in build_tables(clean(raw_rows())).items():
        assert list(frame.columns) == list(table(name).columns)


def test_misspelled_channel_stops_the_run():
    with pytest.raises(ValueError, match="LONG TERM CARE"):
        clean(raw_rows(channel="LONG TERM CARE"))


def test_published_dashboard_matches_the_data():
    assert (ROOT / "docs" / "index.html").read_text(encoding="utf-8") == build()


# --- Doctor visits ---------------------------------------------------------

def visit_rows(**change):
    base = {"Product Sum": "LEQEMBI", "Patient Gender": "FEMALE", "Patient Age Range": "75 TO 84",
            "Method Of Payment": "MEDICARE", "Month": "2025-01-01", "State": "LOUISIANNA", "\nPatient Visits": 3.0}
    return pd.DataFrame([{**base, **change}, {**base, "\nPatient Visits": None}])


def test_visits_are_cleaned():
    df = visits.clean(visit_rows())
    assert len(df) == 1  # the row without a count is dropped
    assert df.iloc[0][["state", "drug_class", "payer"]].tolist() == ["LA", "Antibody", "Medicare"]


def test_unknown_product_stops_the_run():
    with pytest.raises(ValueError, match="NEW DRUG"):
        visits.clean(visit_rows(**{"Product Sum": "NEW DRUG"}))


def test_small_counts_are_withheld():
    assert visits.withhold_small(pd.Series([0, 1, 10, 11])).isna().tolist() == [False, True, True, False]
    state = table("visits_state")
    for column in ("antibody_visits", "all_visits"):
        assert not state[column].between(1, visits.MIN_CELL - 1).any()


def test_visit_months_are_complete():
    monthly = table("visits_monthly")
    assert monthly["month"].nunique() == 72
    assert monthly["visits"].sum() == 154_387


def test_logistic_fit_recovers_known_effects():
    rng = np.random.default_rng(0)
    x = np.column_stack([rng.integers(0, 2, 40_000), np.ones(40_000)]).astype(float)
    y = rng.random(40_000) < 1 / (1 + np.exp(-(x @ [1.2, -0.5])))
    assert visits.logistic_fit(x, y, np.ones(40_000)) == pytest.approx([1.2, -0.5], abs=0.06)


# --- Analysis --------------------------------------------------------------

def test_price_gap_parts_add_up():
    summary, _ = analysis.price_gap(table("product_trx"), table("product_spend"))
    value = summary.set_index("part")["dollars_per_rx"]
    assert value["Retail price"] - value["Long-term care price"] == pytest.approx(value["Gap"], abs=0.02)
    assert value["Product mix"] + value["Same drug, different dollars"] == pytest.approx(value["Gap"], abs=0.02)


def test_backtest_never_sees_the_future():
    series = analysis.generic_series()
    changed = series.copy()
    changed.iloc[-1] *= 10
    before = analysis.backtest(series).set_index(["model", "horizon", "month"])["predicted"]
    after = analysis.backtest(changed).set_index(["model", "horizon", "month"])["predicted"]
    pd.testing.assert_series_equal(before, after)


def test_published_results_match_the_code():
    series = analysis.generic_series()
    errors = analysis.backtest(series)
    saved = pd.read_csv(ROOT / "data" / "results" / "forecast.csv")
    pd.testing.assert_frame_equal(analysis.forecast(series, errors), saved, check_dtype=False, rtol=1e-4)


def test_sql_agrees_with_pandas():
    monthly = table("visits_monthly")
    antibody = monthly[monthly["drug_group"].isin(["Leqembi", "Kisunla", "Aduhelm"])]
    expected = antibody[antibody["month"].between("2025-04", "2025-06")]["visits"].sum()
    quarters = run("01_antibody_share_by_quarter").set_index("quarter")
    assert quarters.loc["2025-Q2", "antibody_visits"] == expected


@pytest.mark.parametrize("query", [p.stem for p in sorted((ROOT / "sql").glob("*.sql"))])
def test_every_query_returns_rows(query):
    assert len(run(query)) > 0
