"""Run the SQL versions of the core numbers (sql/*.sql) with DuckDB and check them against the pandas pipeline.

    python3 src/run_sql.py
    CORRIDOR=i10 python3 src/run_sql.py

Tables available to the queries:
  crashes   data/clean[/<corridor>]/crashes_clean.csv
  exposure  data/clean[/<corridor>]/exposure_county_year.csv
  segments  outputs[/<corridor>]/segments.csv

Outputs
  outputs[/<corridor>]/sql/<query>.csv
"""

import glob
import os

import duckdb
import pandas as pd

from corridor import CLEAN, OUT, ROOT

SQL_DIR = os.path.join(ROOT, "sql")


def connect():
    con = duckdb.connect()
    for name, path in [("crashes", os.path.join(CLEAN, "crashes_clean.csv")),
                       ("exposure", os.path.join(CLEAN, "exposure_county_year.csv")),
                       ("segments", os.path.join(OUT, "segments.csv"))]:
        con.register(name, con.read_csv(path))
    return con


def run_all(con):
    out_dir = os.path.join(OUT, "sql")
    os.makedirs(out_dir, exist_ok=True)
    results = {}
    for f in sorted(glob.glob(os.path.join(SQL_DIR, "*.sql"))):
        name = os.path.splitext(os.path.basename(f))[0]
        df = con.execute(open(f).read()).df()
        df.to_csv(os.path.join(out_dir, f"{name}.csv"), index=False)
        results[name] = df
    return results


def check(results):
    """SQL and pandas must agree. Returns a list of (check, ok)."""
    checks = []
    sev = pd.read_csv(os.path.join(OUT, "benchmark_severity.csv")).set_index("group")
    h = results["01_headline_rates"].iloc[0]
    checks.append(("crash count", int(h["crashes"]) == int(sev.loc["any crash", "crashes"])))
    checks.append(("serious count", int(h["serious"]) == int(sev.loc["serious or fatal (KA)", "crashes"])))
    checks.append(("any-crash rate", abs(h["rate_per_m"] - sev.loc["any crash", "rate_per_M"]) < 1e-3))

    county = pd.read_csv(os.path.join(OUT, "benchmark_county.csv")).set_index("group")
    sc = results["02_county_rates"].set_index("county")
    both = sc.join(county, how="inner", rsuffix="_pandas")
    checks.append(("county crash counts", (both["crashes"] == both["crashes_pandas"]).all() and len(both) == len(sc)))
    checks.append(("county rates", ((both["rate_per_m"] - both["rate_per_M"]).abs() < 1e-3).all()))

    cells = pd.read_csv(os.path.join(OUT, "scenario_priorities.csv"))
    sq = results["04_scenario_cells"].merge(cells, on=["collision", "light", "surface"], suffixes=("_sql", ""))
    checks.append(("scenario cells", len(sq) == len(cells)
                   and (sq["crashes_sql"] == sq["crashes"]).all() and (sq["serious_sql"] == sq["serious"]).all()))
    return checks


def main():
    results = run_all(connect())
    for name, df in results.items():
        print(f"-- {name}\n{df.head(10).round(3).to_string(index=False)}\n")
    checks = check(results)
    for c, ok in checks:
        print(f"{'ok  ' if ok else 'FAIL'} SQL matches pandas: {c}")
    if not all(ok for _, ok in checks):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
