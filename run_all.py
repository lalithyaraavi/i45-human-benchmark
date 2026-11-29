"""Rerun the whole analysis from data/raw to outputs/ in one command.

    python3 run_all.py                 # I-45 Dallas-Houston
    CORRIDOR=i10 python3 run_all.py    # I-10 Houston-San Antonio (writes to outputs/i10)

Steps that need internet (fetch_roadway_inventory.py) or the large CRIS unit export
(build_unit_flags.py) are skipped when their inputs are already in the repo or missing.
"""

import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))
from corridor import LABEL, ROADWAY_CSV, UNITS_CSV  # noqa: E402

STEPS = [
    ("fetch_roadway_inventory.py", lambda: not os.path.exists(ROADWAY_CSV),
     "roadway inventory already in data/raw"),
    ("src/day2_benchmark.py", lambda: True, ""),
    ("src/day3_segments.py", lambda: True, ""),
    ("src/build_unit_flags.py", lambda: os.path.exists(UNITS_CSV),
     "CRIS unit export not in data/raw; using the committed units_crash_flags.csv and qie_units_by_condition.csv"),
    ("src/day3_conditions.py", lambda: True, ""),
    ("src/day4_proof.py", lambda: True, ""),
    ("src/measured_exposure.py", lambda: True, ""),
    ("src/hotspots_eb.py", lambda: True, ""),
    ("src/model_severity.py", lambda: True, ""),
    ("src/scenarios.py", lambda: True, ""),
    ("src/run_sql.py", lambda: True, ""),
    ("src/compare_corridors.py", lambda: True, ""),
    ("src/safety_case.py", lambda: True, ""),
]


def main():
    t0 = time.time()
    print(f"corridor: {LABEL}")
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
