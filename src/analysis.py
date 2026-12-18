"""Price gap, calendar effect and forecast, all from the published tables.

Usage: python src/analysis.py   ->  writes data/results/*.csv
"""
from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from statsmodels.tsa.holtwinters import ExponentialSmoothing

DATA = Path(__file__).resolve().parents[1] / "data"
HORIZONS = (1, 3, 6)
FIRST_ORIGIN = 18  # months of history before the first test forecast


# --- Price gap -------------------------------------------------------------

def price_gap(trx: pd.DataFrame, spend: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the Retail minus Long-Term Care gap into product mix and price.

    Kitagawa decomposition: mix holds each product's average price fixed, price
    holds the average product mix fixed. The two parts add up to the gap exactly.
    """
    volume = trx.pivot(index="product", columns="channel", values="trx")
    dollars = spend.pivot(index="product", columns="channel", values="pharmacy_dollars")
    volume = volume.loc[dollars.index]
    price, share = dollars / volume, volume / volume.sum()
    r, c = "Retail", "Long-Term Care"
    mix = ((share[r] - share[c]) * (price[r] + price[c]) / 2).sum()
    rate = ((price[r] - price[c]) * (share[r] + share[c]) / 2).sum()
    summary = pd.DataFrame({
        "part": ["Retail price", "Long-term care price", "Gap", "Product mix", "Same drug, different dollars"],
        "dollars_per_rx": [(share[r] * price[r]).sum(), (share[c] * price[c]).sum(), mix + rate, mix, rate],
    }).round(2)
    detail = price.round(2).rename(columns={r: "retail", c: "long_term_care"})
    detail["ratio"] = (price[r] / price[c]).round(2)
    detail["trx"] = volume.sum(axis=1)
    detail = detail[["trx", "retail", "long_term_care", "ratio"]].sort_values("trx", ascending=False)
    return summary, detail.reset_index()


# --- Calendar and forecast -------------------------------------------------

def generic_series() -> pd.Series:
    trx = pd.read_csv(DATA / "monthly_trx.csv")
    series = trx[trx["product_type"] == "Generic"].groupby("month")["trx"].sum()
    series.index = pd.PeriodIndex(series.index, freq="M")
    return series.astype(float)


def calendar_design(months: pd.PeriodIndex, start: pd.Period) -> np.ndarray:
    holidays = USFederalHolidayCalendar().holidays("2022-01-01", "2030-12-31").values.astype("datetime64[D]")
    workdays = [np.busday_count(m.start_time.date(), (m + 1).start_time.date(), holidays=holidays) for m in months]
    trend = [(m - start).n for m in months]
    return np.column_stack([np.ones(len(months)), trend, months.days_in_month, workdays])


def calendar_forecast(history: pd.Series, steps: int) -> np.ndarray:
    future = pd.period_range(history.index[-1] + 1, periods=steps, freq="M")
    start = history.index[0]
    beta, *_ = np.linalg.lstsq(calendar_design(history.index, start), np.log(history.to_numpy()), rcond=None)
    return np.exp(calendar_design(future, start) @ beta)


def last_month(history: pd.Series, steps: int) -> np.ndarray:
    return np.repeat(history.iloc[-1], steps)


def same_month_last_year(history: pd.Series, steps: int) -> np.ndarray:
    return history.to_numpy()[-12:][:steps]


def drift(history: pd.Series, steps: int) -> np.ndarray:
    slope = (history.iloc[-1] - history.iloc[0]) / (len(history) - 1)
    return history.iloc[-1] + slope * np.arange(1, steps + 1)


def holt(history: pd.Series, steps: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ExponentialSmoothing(history.to_numpy(), trend="add", damped_trend=True).fit().forecast(steps)


MODELS = {
    "Last month": last_month,
    "Same month last year": same_month_last_year,
    "Drift": drift,
    "Damped trend smoothing": holt,
    "Trend and calendar": calendar_forecast,
}


def backtest(series: pd.Series) -> pd.DataFrame:
    """Forecast from every origin using only the months before it."""
    rows = []
    for origin in range(FIRST_ORIGIN, len(series)):
        steps = min(max(HORIZONS), len(series) - origin)
        for name, model in MODELS.items():
            predicted = model(series.iloc[:origin], steps)
            for h in range(1, steps + 1):
                actual = series.iloc[origin + h - 1]
                rows.append((name, h, str(series.index[origin + h - 1]), actual, predicted[h - 1],
                             100 * (predicted[h - 1] / actual - 1)))
    return pd.DataFrame(rows, columns=["model", "horizon", "month", "actual", "predicted", "error_pct"])


def scorecard(errors: pd.DataFrame) -> pd.DataFrame:
    chosen = errors[errors["horizon"].isin(HORIZONS)]
    table = chosen.groupby(["model", "horizon"])["error_pct"].agg(
        mean_abs_error_pct=lambda e: e.abs().mean(), bias_pct="mean", tests="size").reset_index()
    return table.round(2)


def forecast(series: pd.Series, errors: pd.DataFrame, steps: int = 6) -> pd.DataFrame:
    """Refit on all months. Ranges use the largest backtest miss up to that horizon."""
    model_errors = errors[errors["model"] == "Trend and calendar"].assign(size=lambda d: d["error_pct"].abs())
    width = model_errors.groupby("horizon")["size"].max().cummax().to_numpy()[:steps] / 100
    values = calendar_forecast(series, steps)
    months = pd.period_range(series.index[-1] + 1, periods=steps, freq="M").astype(str)
    return pd.DataFrame({"month": months, "forecast": values.round(), "low": (values * (1 - width)).round(),
                         "high": (values * (1 + width)).round()}).astype({"forecast": int, "low": int, "high": int})


def calendar_fit(series: pd.Series) -> pd.DataFrame:
    """How much of the detrended month-to-month movement month length explains."""
    design, y = calendar_design(series.index, series.index[0]), np.log(series.to_numpy())

    def residual_variance(x: np.ndarray) -> float:
        beta, *_ = np.linalg.lstsq(x, y, rcond=None)
        return float(np.var(y - x @ beta))

    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    return pd.DataFrame({
        "measure": ["annual_trend_pct", "movement_around_trend_explained_pct"],
        "value": [100 * (np.exp(12 * beta[1]) - 1),
                  100 * (1 - residual_variance(design) / residual_variance(design[:, :2]))],
    }).round(1)


def main() -> None:
    out = DATA / "results"
    out.mkdir(exist_ok=True)
    summary, detail = price_gap(pd.read_csv(DATA / "product_trx.csv"), pd.read_csv(DATA / "product_spend.csv"))
    series = generic_series()
    errors = backtest(series)
    tables = {
        "price_gap": summary, "price_by_product": detail, "forecast_scorecard": scorecard(errors),
        "forecast": forecast(series, errors), "calendar_effect": calendar_fit(series),
    }
    for name, table in tables.items():
        table.to_csv(out / f"{name}.csv", index=False)
        print(f"\n{name}\n{table.to_string(index=False)}")


if __name__ == "__main__":
    main()
