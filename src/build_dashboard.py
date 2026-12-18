"""Embed the summary tables in the dashboard template.

Usage: python src/build_dashboard.py   ->  writes docs/index.html
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def build() -> str:
    tables = {
        path.stem: json.loads(pd.read_csv(path).to_json(orient="values"))
        for path in sorted((ROOT / "data").rglob("*.csv"))
    }
    template = (ROOT / "src" / "dashboard_template.html").read_text(encoding="utf-8")
    return template.replace("__DATA__", json.dumps(tables, separators=(",", ":")))


if __name__ == "__main__":
    out = ROOT / "docs" / "index.html"
    out.write_text(build(), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
