#!/usr/bin/env python3
"""Import the Freerouting session, add GND pours on both layers, fill zones, save.
Usage: finish_board.py <name>   (works on <name>.kicad_pcb and <name>.ses)"""
import os
import sys
import pcbnew
from pcbnew import VECTOR2I, FromMM

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = sys.argv[1]
PCB = os.path.join(HERE, NAME + ".kicad_pcb")
sys.path.insert(0, HERE)
from common import OX, OY, W, H

b = pcbnew.LoadBoard(PCB)
if not pcbnew.ImportSpecctraSES(b, os.path.join(HERE, NAME + ".ses")):
    raise SystemExit("SES import failed")

gnd = b.FindNet("GND")
# solid connection for through-hole and connector GND pins (thermal spokes get starved between
# their neighbours; connectors are hand-reworkable anyway)
for fp in b.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNetname() == "GND" and (pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                                          or fp.GetReference().startswith(("J", "U"))):
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetLocalClearance(FromMM(0.3))
    z.SetMinThickness(FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(FromMM(0.3))
    z.SetThermalReliefSpokeWidth(FromMM(0.4))
    o = z.Outline()
    o.NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        o.Append(FromMM(OX + x), FromMM(OY + y))
    b.Add(z)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print("tracks+vias:", len(b.GetTracks()))
