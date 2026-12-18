"""Turn the state-level doctor-visit workbook into summary tables.

Usage: python src/visits.py path/to/visits.xlsx [--out data]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = {
    "Product Sum": "product",
    "Patient Gender": "gender",
    "Patient Age Range": "age_band",
    "Method Of Payment": "payer",
    "Month": "month",
    "State": "state",
    "Patient Visits": "visits",
}
ANTIBODIES = {"LEQEMBI": "Leqembi", "KISUNLA": "Kisunla", "ADUHELM": "Aduhelm"}
OTHER = {"REXULTI", "RISPERDAL CONSTA"}  # antipsychotics
ORAL = {
    "ADLARITY", "ARICEPT", "DONEPEZIL HCL", "DONEPEZIL HCL ODT", "EXELON", "GALANTAMINE HBR",
    "GALANTAMINE HBR ER", "MEMANTINE HCL", "MEMANTINE HCL ER", "MEMANTINE/DONEPEZIL", "NAMENDA",
    "NAMENDA XR", "NAMZARIC", "RIVASTIGMINE", "ZUNVEYL",
}
AGE_GROUPS = {"65 TO 74": "65-74", "75 TO 84": "75-84", "85 +": "85+"}
PAYERS = {
    "MEDICARE": "Medicare", "COMMERCIAL": "Commercial",
    "FFS MEDICAID": "Medicaid", "MANAGED MEDICAID": "Medicaid",
}
RECENT_FROM = "2024-09"  # last 12 months of the extract
MIN_CELL = 11            # smaller non-zero counts are withheld from published tables

STATES = dict(zip(
    """ALABAMA ALASKA ARIZONA ARKANSAS CALIFORNIA COLORADO CONNECTICUT DELAWARE WASHINGTON,_DC FLORIDA
    GEORGIA HAWAII IDAHO ILLINOIS INDIANA IOWA KANSAS KENTUCKY LOUISIANA MAINE MARYLAND MASSACHUSETTS
    MICHIGAN MINNESOTA MISSISSIPPI MISSOURI MONTANA NEBRASKA NEVADA NEW_HAMPSHIRE NEW_JERSEY NEW_MEXICO
    NEW_YORK NORTH_CAROLINA NORTH_DAKOTA OHIO OKLAHOMA OREGON PENNSYLVANIA RHODE_ISLAND SOUTH_CAROLINA
    SOUTH_DAKOTA TENNESSEE TEXAS UTAH VERMONT VIRGINIA WASHINGTON WEST_VIRGINIA WISCONSIN WYOMING""".split(),
    """AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM
    NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY""".split(), strict=True,
))


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Standardise the workbook and drop rows that record no visits."""
    raw = raw.rename(columns=lambda c: str(c).strip())
    missing = set(COLUMNS) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    df = raw[list(COLUMNS)].rename(columns=COLUMNS)
    df = df.dropna(subset=["state", "visits"]).copy()

    unknown = set(df["product"]) - set(ANTIBODIES) - ORAL - OTHER
    if unknown:
        raise ValueError(f"Unrecognised products: {sorted(unknown)}")
    df["drug_class"] = np.select(
        [df["product"].isin(ANTIBODIES), df["product"].isin(ORAL)], ["Antibody", "Symptomatic"], "Other")
    df["drug_group"] = df["product"].map(ANTIBODIES).fillna(df["drug_class"])

    df["state"] = df["state"].replace("LOUISIANNA", "LOUISIANA").str.replace(" ", "_").map(STATES)
    if df["state"].isna().any():
        raise ValueError("Unrecognised state name")
    df["month"] = pd.to_datetime(df["month"]).dt.strftime("%Y-%m")
    df["age_group"] = df["age_band"].map(AGE_GROUPS).fillna("Under 65")
    df["payer"] = df["payer"].map(PAYERS).fillna("Other or unknown")
    df["gender"] = df["gender"].str.title()
    df["visits"] = df["visits"].astype(int)
    return df


def withhold_small(counts: pd.Series) -> pd.Series:
    return counts.astype("Int64").mask(counts.between(1, MIN_CELL - 1))


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby(["month", "drug_group"], as_index=False)["visits"].sum()


def by_state(df: pd.DataFrame) -> pd.DataFrame:
    """Antibody and total visits by state for each calendar year and the last 12 months."""
    recent = df[df["month"] >= RECENT_FROM].assign(period="Last 12 months")
    yearly = df[df["month"] >= "2023"].assign(period=lambda d: d["month"].str[:4])
    frames = pd.concat([yearly, recent])
    table = frames.pivot_table(index=["period", "state"], columns="drug_class", values="visits",
                               aggfunc="sum", fill_value=0).reset_index()
    total = table[["Antibody", "Symptomatic", "Other"]].sum(axis=1)
    return pd.DataFrame({
        "period": table["period"], "state": table["state"],
        "antibody_visits": withhold_small(table["Antibody"]), "all_visits": withhold_small(total),
    })


def patient_mix(df: pd.DataFrame) -> pd.DataFrame:
    recent = df[(df["month"] >= RECENT_FROM) & (df["drug_class"] != "Other")]
    frames = []
    for dimension in ("payer", "age_group", "gender"):
        counts = recent.groupby([dimension, "drug_class"], as_index=False)["visits"].sum()
        frames.append(counts.rename(columns={dimension: "level"}).assign(dimension=dimension))
    table = pd.concat(frames)[["dimension", "level", "drug_class", "visits"]]
    return table.assign(visits=withhold_small(table["visits"]))


def logistic_fit(x: np.ndarray, y: np.ndarray, weight: np.ndarray, ridge: float = 0.01) -> np.ndarray:
    """Weighted logistic regression by Newton's method.

    The ridge is small enough to leave the estimates almost unchanged while
    keeping states with very few antibody visits stable.
    """
    beta = np.zeros(x.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-np.clip(x @ beta, -30, 30)))
        gradient = x.T @ (weight * (y - p)) - ridge * beta
        hessian = (x * (weight * p * (1 - p))[:, None]).T @ x + ridge * np.eye(x.shape[1])
        step = np.linalg.solve(hessian, gradient)
        beta += step
        if np.abs(step).max() < 1e-8:
            return beta
    raise RuntimeError("Logistic regression did not converge")


def adoption_model(df: pd.DataFrame, repeats: int = 500, seed: int = 7) -> pd.DataFrame:
    """Adjusted odds that a visit is for an antibody rather than a symptomatic drug.

    Logistic regression with state effects. Visits from one state are not
    independent, so intervals come from resampling whole states.
    """
    data = df[(df["month"] >= RECENT_FROM) & (df["drug_class"] != "Other")
              & (df["payer"] != "Other or unknown")]
    totals = data.pivot_table(index="state", columns="drug_class", values="visits", aggfunc="sum", fill_value=0)
    keep = totals.index[(totals.sum(axis=1) >= 100) & (totals["Antibody"] > 0)]
    data = data[data["state"].isin(keep)]
    cells = data.groupby(["state", "payer", "age_group", "gender", "drug_class"], as_index=False)["visits"].sum()

    terms = {
        "Medicare vs commercial": cells["payer"] == "Medicare",
        "Medicaid vs commercial": cells["payer"] == "Medicaid",
        "Under 65 vs 75-84": cells["age_group"] == "Under 65",
        "65-74 vs 75-84": cells["age_group"] == "65-74",
        "85+ vs 75-84": cells["age_group"] == "85+",
        "Men vs women": cells["gender"] == "Male",
    }
    design = np.column_stack([*(v.astype(float) for v in terms.values()),
                              pd.get_dummies(cells["state"]).to_numpy(float)])
    target = (cells["drug_class"] == "Antibody").to_numpy()
    codes, names = pd.factorize(cells["state"])
    weights = cells["visits"].to_numpy(float)

    def fit(sample_weight: np.ndarray) -> np.ndarray:
        return logistic_fit(design, target, sample_weight)[:len(terms)]

    point = fit(weights)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(repeats):
        picked = np.bincount(rng.integers(0, len(names), len(names)), minlength=len(names))
        draws.append(fit(weights * picked[codes]))
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    return pd.DataFrame({
        "comparison": list(terms), "odds_ratio": np.exp(point).round(3),
        "low_95": np.exp(low).round(3), "high_95": np.exp(high).round(3), "states": len(names),
    })


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args()
    (args.out / "results").mkdir(parents=True, exist_ok=True)
    df = clean(pd.read_excel(args.workbook))
    tables = {
        "visits_monthly": monthly(df), "visits_state": by_state(df),
        "visits_mix": patient_mix(df), "results/adoption_model": adoption_model(df),
    }
    for name, table in tables.items():
        table.to_csv(args.out / f"{name}.csv", index=False)
        print(f"{name}: {len(table):,} rows")


if __name__ == "__main__":
    main()
