"""Run the queries in sql/ with DuckDB over the published tables.

Usage: python src/run_sql.py
"""
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    for path in (ROOT / "data").glob("*.csv"):
        con.register(path.stem, pd.read_csv(path))
    return con


def run(name: str) -> pd.DataFrame:
    return connect().execute((ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8")).df()


if __name__ == "__main__":
    for query in sorted((ROOT / "sql").glob("*.sql")):
        print(f"\n{query.stem}\n{run(query.stem).to_string(index=False)}")
