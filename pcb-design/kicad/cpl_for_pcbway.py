#!/usr/bin/env python3
"""Rewrite KiCad's position CSV with PCBWay's column names and drop mounting holes, fiducials, test pads and pogo pins (not machine-placed)."""
import csv, sys
src = sys.argv[1]
rows = list(csv.DictReader(open(src)))
with open(src, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in rows:
        if r["Ref"].startswith(("H", "FID", "TP", "P")):
            continue
        w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top" if r["Side"] == "top" else "Bottom", r["Rot"]])
