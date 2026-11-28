"""Download TxDOT Roadway Inventory segments for the corridor highway (the denominator: truck miles).

Run from the project folder (needs internet):
    python3 fetch_roadway_inventory.py                 # I-45
    CORRIDOR=i10 python3 fetch_roadway_inventory.py    # I-10

Writes data/raw/roadway_inventory_<corridor>.csv, one row per roadway segment.
(The committed I-10 file holds main-lane segments in the corridor counties only.)

Source: TxDOT Roadway Inventory (public), ArcGIS feature service
https://services.arcgis.com/KTcxiTD9dsQw4r7Z/arcgis/rest/services/TxDOT_Roadway_Inventory/FeatureServer/0

Key fields
- CO          TxDOT county number (57 Dallas, 71 Ellis, 82 Freestone, 85 Galveston, 102 Harris,
              145 Leon, 154 Madison, 170 Montgomery, 175 Navarro, 236 Walker)
- RDBD_ID     roadbed. KG = main lanes (both directions, use this one).
              LG / RG repeat the same mileage and traffic for each side, so adding them would double count.
              GS = frontage roads; AG / XG = ramps and connectors.
- LEN_SEC     segment length in miles
- ADT_CUR     average daily traffic (both directions), ADT_YEAR = year of that count
- TRK_AADT_PCT  percent of traffic that is trucks
- DTRKVMT     daily truck vehicle-miles traveled on the segment (= LEN_SEC * ADT_CUR * truck share)
- HY_1..HY_9  traffic counts for earlier years (HY_1 = one year before ADT_YEAR), where TxDOT has them
"""

import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request

URL = ("https://services.arcgis.com/KTcxiTD9dsQw4r7Z/arcgis/rest/services/"
       "TxDOT_Roadway_Inventory/FeatureServer/0/query")
FIELDS = ["OBJECTID", "CO", "RDBD_ID", "C_SEC", "BMP", "EMP", "FRM_DFO", "TO_DFO", "LEN_SEC",
          "RU", "F_SYSTEM", "NUM_LANES", "SPD_MAX", "ADT_YEAR", "ADT_CUR", "TRK_AADT_PCT",
          "PCT_SADT", "PCT_CADT", "AADT_TRUCKS", "DVMT", "DTRKVMT"] + [f"HY_{i}" for i in range(1, 10)]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from corridor import HWY, ROADWAY_CSV as OUT  # noqa: E402
PAGE = 2000


def get(params):
    q = urllib.parse.urlencode(params)
    with urllib.request.urlopen(f"{URL}?{q}", timeout=60) as r:
        return json.load(r)


def main():
    rows, offset = [], 0
    while True:
        data = get({
            "where": f"HWY='{HWY}'",
            "outFields": ",".join(FIELDS),
            "returnGeometry": "false",
            "orderByFields": "OBJECTID",
            "resultOffset": offset,
            "resultRecordCount": PAGE,
            "f": "json",
        })
        if "error" in data:
            raise RuntimeError(data["error"])
        feats = [f["attributes"] for f in data.get("features", [])]
        rows += feats
        print(f"fetched {len(rows)} segments")
        if len(feats) < PAGE:
            break
        offset += PAGE
        time.sleep(0.5)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"saved {len(rows)} rows to {OUT}")

    # quick sanity check: main-lane truck miles per day by county
    kg = [r for r in rows if r["RDBD_ID"] == "KG"]
    by_co = {}
    for r in kg:
        by_co[r["CO"]] = by_co.get(r["CO"], 0) + (r["DTRKVMT"] or 0)
    print("main-lane daily truck VMT by county code:", {k: round(v) for k, v in sorted(by_co.items())})


if __name__ == "__main__":
    main()
