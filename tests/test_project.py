import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from aggregate import build_tables, clean  # noqa: E402
from build_dashboard import build  # noqa: E402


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
