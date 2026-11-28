"""Corridor settings shared by every script.

The pipeline runs on one corridor at a time, picked with the CORRIDOR environment variable:

    python3 run_all.py                 # I-45 Dallas-Houston (default)
    CORRIDOR=i10 python3 run_all.py    # I-10 Houston-San Antonio

I-45 keeps the original paths (data/clean, outputs). Other corridors write to data/clean/<name> and
outputs/<name>, so their results never overwrite the I-45 ones.
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CORRIDORS = {
    "i45": {
        "label": "I-45 Dallas-Houston",
        "hwy": "IH0045",
        # TxDOT county number -> CRIS county name, north to south.
        # Galveston (85) is on I-45 but south of Houston, so it is left out.
        "counties": {57: "DALLAS", 71: "ELLIS", 175: "NAVARRO", 82: "FREESTONE", 145: "LEON",
                     154: "MADISON", 236: "WALKER", 170: "MONTGOMERY", 102: "HARRIS"},
        # nearest NOAA LCD station for each county (names match data/raw/noaa_wet_share_by_station_year.csv)
        "stations": {"DALLAS": "Dallas Love Field", "ELLIS": "Dallas Love Field", "NAVARRO": "Corsicana",
                     "FREESTONE": "Corsicana", "LEON": "College Station", "MADISON": "College Station",
                     "WALKER": "Conroe", "MONTGOMERY": "Conroe", "HARRIS": "Houston IAH"},
    },
    "i10": {
        "label": "I-10 Houston-San Antonio",
        "hwy": "IH0010",
        # east to west. Harris and Bexar are kept whole (as Harris is for I-45).
        "counties": {102: "HARRIS", 80: "FORT BEND", 237: "WALLER", 8: "AUSTIN", 45: "COLORADO",
                     76: "FAYETTE", 90: "GONZALES", 28: "CALDWELL", 95: "GUADALUPE", 15: "BEXAR"},
        # Only airports that report every hour are used. Smaller airports nearer the middle of the corridor
        # (La Grange, Gonzales, Giddings) only file a precipitation value when it rains, and San Marcos has
        # long gaps, so they can't give a share of hours.
        "stations": {"HARRIS": "Houston IAH", "FORT BEND": "Houston Sugar Land", "WALLER": "Houston Sugar Land",
                     "AUSTIN": "Houston Sugar Land", "COLORADO": "Houston Sugar Land",
                     "FAYETTE": "Austin Bergstrom", "GONZALES": "New Braunfels", "CALDWELL": "New Braunfels",
                     "GUADALUPE": "New Braunfels", "BEXAR": "San Antonio Intl"},
    },
}

NAME = os.environ.get("CORRIDOR", "i45").lower()
if NAME not in CORRIDORS:
    raise SystemExit(f"unknown CORRIDOR {NAME!r}; options: {', '.join(CORRIDORS)}")
CFG = CORRIDORS[NAME]

LABEL = CFG["label"]
HWY = CFG["hwy"]
COUNTIES = CFG["counties"]                 # TxDOT number -> name
COUNTY_ORDER = list(COUNTIES.values())     # along the corridor
COUNTY_NAMES = set(COUNTY_ORDER)
STATION_FOR_COUNTY = CFG["stations"]

RAW = os.path.join(ROOT, "data", "raw")
CLEAN = os.path.join(ROOT, "data", "clean") if NAME == "i45" else os.path.join(ROOT, "data", "clean", NAME)
OUT = os.path.join(ROOT, "outputs") if NAME == "i45" else os.path.join(ROOT, "outputs", NAME)
os.makedirs(CLEAN, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

CRASHES_CSV = os.path.join(RAW, f"cris_{NAME}_cmv_2016_2025.csv")
UNITS_CSV = os.path.join(RAW, f"cris_{NAME}_units_2016_2025.csv")
ROADWAY_CSV = os.path.join(RAW, f"roadway_inventory_{NAME}.csv")
NOAA_CSV = os.path.join(RAW, "noaa_wet_share_by_station_year.csv")
