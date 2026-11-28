"""Rerun the whole analysis from data/raw to outputs/ in one command.

    python3 run_all.py

Steps that need internet (fetch_roadway_inventory.py) or the large CRIS unit export
(build_unit_flags.py) are skipped when their inputs are already in the repo or missing.
"""

import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, "data", "raw")

STEPS = [
    ("fetch_roadway_inventory.py", lambda: not os.path.exists(os.path.join(RAW, "roadway_inventory_i45.csv")),
     "roadway inventory already in data/raw"),
    ("src/day2_benchmark.py", lambda: True, ""),
    ("src/day3_segments.py", lambda: True, ""),
    ("src/build_unit_flags.py", lambda: os.path.exists(os.path.join(RAW, "cris_i45_units_2016_2025.csv")),
     "CRIS unit export not in data/raw; using committed data/clean/units_crash_flags.csv and qie_units_by_condition.csv"),
    ("src/day3_conditions.py", lambda: True, ""),
    ("src/day4_proof.py", lambda: True, ""),
    ("src/measured_exposure.py", lambda: True, ""),
    ("src/hotspots_eb.py", lambda: True, ""),
    ("src/model_severity.py", lambda: True, ""),
]


def main():
    t0 = time.time()
    for script, should_run, skip_reason in STEPS:
        if not should_run():
            print(f"-- skip {script}: {skip_reason}")
            continue
        t = time.time()
        print(f"-> {script}", flush=True)
        r = subprocess.run([sys.executable, os.path.join(ROOT, script)], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if r.returncode != 0:
            print(r.stderr)
            sys.exit(f"failed: {script}")
        print(f"   done in {time.time() - t:.0f}s")
    print(f"all steps finished in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
