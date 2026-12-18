"""Turn the licensed row-level NPA workbook into the summary tables in data/.

Usage: python src/aggregate.py path/to/workbook.xlsx [--out data]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

COLUMNS = {
    "Product Sum": "product",
    "Brand/Generic": "product_type",
    "Gender": "gender",
    "Age": "age_band",
    "Month": "month",
    "Physician Specialty": "specialty",
    "Sales Channel": "channel",
    "TRx": "trx",
    "TRx Pharmacy $": "pharmacy_dollars",
}
CHANNELS = {"COMBINED RETAIL": "Retail", "LONG-TERM CARE": "Long-Term Care"}
PRODUCT_TYPES = {"BRAND": "Brand", "BRANDED GENERIC": "Branded Generic", "GENERIC": "Generic"}


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Rename and standardise columns, failing loudly on anything unexpected."""
    missing = set(COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df = raw[list(COLUMNS)].rename(columns=COLUMNS)
    for column, mapping in (("channel", CHANNELS), ("product_type", PRODUCT_TYPES)):
        # A near-miss label ("LONG TERM CARE") once emptied a filter without any
        # error, so unknown labels now stop the run.
        unknown = set(df[column].dropna().unique()) - set(mapping)
        if unknown or df[column].isna().any():
            raise ValueError(f"Unrecognised {column} labels: {sorted(unknown) or 'missing values'}")
        df[column] = df[column].map(mapping)
    df["month"] = pd.to_datetime(df["month"]).dt.strftime("%Y-%m")
    df["gender"] = df["gender"].str.title()
    df["age_band"] = (
        df["age_band"].str.replace(" TO ", "-").str.replace(" +", "+", regex=False)
        .replace("UNSPECIFIED", "Unspecified")
    )
    return df


def _total(df: pd.DataFrame, keys: list[str], value: str) -> pd.DataFrame:
    return df.groupby(keys, as_index=False)[value].sum()


def _ranked(df: pd.DataFrame, entity: str, value: str, top_n: int) -> pd.DataFrame:
    """Both channels for the top-N entities, largest first, zero-filled."""
    table = df.pivot_table(index=entity, columns="channel", values=value, aggfunc="sum", fill_value=0)
    table = table.reindex(columns=list(CHANNELS.values()), fill_value=0)
    table = table.loc[table.sum(axis=1).sort_values(ascending=False).index[:top_n]]
    return table.stack().rename(value).reset_index()


def build_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "monthly_trx": _total(df, ["month", "product_type", "channel"], "trx"),
        "monthly_spend": _total(df, ["month", "product_type"], "pharmacy_dollars"),
        "age_gender_channel": _total(df, ["age_band", "gender", "channel"], "trx"),
        "age_gender_product_type": _total(df, ["age_band", "gender", "product_type"], "trx"),
        "specialty_trx": _ranked(df, "specialty", "trx", 25),
        "specialty_spend": _ranked(df, "specialty", "pharmacy_dollars", 10),
        "product_trx": _ranked(df, "product", "trx", 20),
        "product_spend": _ranked(df, "product", "pharmacy_dollars", 15),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, table in build_tables(clean(pd.read_excel(args.workbook))).items():
        table.to_csv(args.out / f"{name}.csv", index=False)
        print(f"{name}: {len(table):,} rows")


if __name__ == "__main__":
    main()
