#!/usr/bin/env python3
"""Printlink programmer: USB-C -> CH340C USB-UART with esptool auto-reset, pogo pins.

Same outline and M3 holes as the main board. Put M3 posts through the four holes, lay the
main board on them component side up: its bottom programming pads land on the six pogo
pins. The programmer powers the board (5 V through a fuse) and drives EN/IO0 so
`idf.py flash` enters the bootloader by itself.
"""
import os
import pcbnew
from common import Pcb, W, H, PROG_PADS, prog_pad_xy

HERE = os.path.dirname(os.path.abspath(__file__))
b = Pcb(os.path.join(HERE, "printlink-programmer.kicad_pcb"))
place = b.place

b.netclass("Power", 0.6, 0.2, ["VBUS", "+5V_TGT", "+3V3", "GND"])
b.netclass("USB", 0.3, 0.2, ["UD*", "USB_D*"])

# Programmer-side name for each pad of the main board: its TX goes to our RX and back.
POGO_NET = {"VBUS_IN": "+5V_TGT", "GND": "GND", "TXD0": "TGT_TX", "RXD0": "TGT_RX",
            "EN": "EN", "IO0": "IO0"}

# ------------------------------------------------------------------ J1 USB-C 16P (data), GCT USB4105, edge line at +3.675
place("Connector_USB", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "J1", "USB4105-GF-A",
      31.0, H - 3.675,
      pads={"A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND",
            "A4": "VBUS", "B4": "VBUS", "A9": "VBUS", "B9": "VBUS",
            "A5": "CC1", "B5": "CC2", "A6": "USB_D+", "B6": "USB_D+", "A7": "USB_D-", "B7": "USB_D-",
            "S1": "GND"})
place("Resistor_SMD", "R_0402_1005Metric", "R1", "5.1k", 27.0, 41.5, 90, {"1": "CC1", "2": "GND"})
place("Resistor_SMD", "R_0402_1005Metric", "R2", "5.1k", 35.0, 41.5, 90, {"1": "CC2", "2": "GND"})
# USBLC6-2SC6: 1 IO1, 2 GND, 3 IO2, 4 IO2, 5 VBUS, 6 IO1
place("Package_TO_SOT_SMD", "SOT-23-6", "U3", "USBLC6-2SC6", 31.0, 38.5, 0,
      {"1": "USB_D-", "6": "USB_D-", "3": "USB_D+", "4": "USB_D+", "2": "GND", "5": "VBUS"})
place("Capacitor_SMD", "C_0805_2012Metric", "C4", "10uF", 37.5, 36.0, 90, {"1": "VBUS", "2": "GND"})

# ------------------------------------------------------------------ 3V3 for the CH340 only: XC6206P332MR (1 VSS, 2 VOUT, 3 VIN)
place("Package_TO_SOT_SMD", "SOT-23", "U2", "XC6206P332MR", 31.0, 30.0, 0, {"1": "GND", "2": "+3V3", "3": "VBUS"})
place("Capacitor_SMD", "C_0402_1005Metric", "C2", "1uF", 34.5, 30.0, 90, {"1": "VBUS", "2": "GND"})
place("Capacitor_SMD", "C_0402_1005Metric", "C3", "1uF", 27.5, 30.0, 90, {"1": "+3V3", "2": "GND"})

# ------------------------------------------------------------------ U1 CH340C (internal clock), run at 3.3 V so the UART is 3.3 V logic
place("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", "U1", "CH340C", 22.0, 19.0, 0,
      {"1": "GND", "2": "TGT_RX", "3": "TGT_TX", "4": "+3V3", "5": "USB_D+", "6": "USB_D-",
       "13": "DTR", "14": "RTS", "16": "+3V3"})
place("Capacitor_SMD", "C_0402_1005Metric", "C1", "100nF", 27.0, 14.0, 0, {"1": "+3V3", "2": "GND"})
place("Capacitor_SMD", "C_0402_1005Metric", "C5", "100nF", 17.0, 14.0, 0, {"1": "+3V3", "2": "GND"})

# ------------------------------------------------------------------ esptool auto-reset (MMBT3904: 1 B, 2 E, 3 C)
place("Package_TO_SOT_SMD", "SOT-23", "Q1", "MMBT3904", 16.3, 22.0, 0, {"1": "Q1_B", "2": "RTS", "3": "EN"})
place("Package_TO_SOT_SMD", "SOT-23", "Q2", "MMBT3904", 16.3, 29.0, 0, {"1": "Q2_B", "2": "DTR", "3": "IO0"})
place("Resistor_SMD", "R_0402_1005Metric", "R3", "10k", 16.3, 24.8, 0, {"1": "DTR", "2": "Q1_B"})
place("Resistor_SMD", "R_0402_1005Metric", "R4", "10k", 16.3, 31.8, 0, {"1": "RTS", "2": "Q2_B"})

# ------------------------------------------------------------------ target power: fuse + power LED
place("Fuse", "Fuse_1206_3216Metric", "F1", "500mA PPTC", 20.0, 38.0, 90, {"1": "VBUS", "2": "+5V_TGT"})
place("LED_SMD", "LED_0603_1608Metric", "D1", "Green", 33.0, 10.5, 0, {"1": "GND", "2": "LED_A"})
place("Resistor_SMD", "R_0402_1005Metric", "R5", "2.2k", 33.0, 13.0, 0, {"1": "LED_A", "2": "+5V_TGT"})

# ------------------------------------------------------------------ pogo pins, R75-1C receptacles + P75 pins (1.7 mm holes)
pg = b.custom("P1", "Pogo 2x3", "Pogo_R75_2x3_P2.54", *prog_pad_xy(0))
for i, (netname, label) in enumerate(PROG_PADS):
    x, y = prog_pad_xy(i)
    b.add_pad(pg, str(i + 1), x, y, 2.2, 1.7, pcbnew.PAD_SHAPE_RECT if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
    b.silk(label, x + (-2.5 if i % 2 == 0 else 2.6), y, 0.7)
x0, y0 = prog_pad_xy(0); x1, y1 = prog_pad_xy(5)
b.box(pg, x0 - 1.4, y0 - 1.4, x1 + 1.4, y1 + 1.4, pcbnew.F_CrtYd, 0.05)
b.box(pg, x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5, pcbnew.F_SilkS, 0.12)
pg.Value().SetVisible(False); pg.Reference().SetPosition(b.P((x0 + x1) / 2, y0 - 2.2))
b.connect(pg, {str(i + 1): POGO_NET[n] for i, (n, _) in enumerate(PROG_PADS)})

# ------------------------------------------------------------------ holes, fiducials, marking
b.mounting_holes()
b.fiducials([(2.2, 14.0), (38.0, 27.0), (22.0, 50.5)])
b.silk("PRINTLINK PROGRAMMER v1", 20.0, 3.0, 1.0)
b.silk("M3 posts in all 4 holes", 20.0, 5.0, 0.7)
b.silk("board on top, parts up", 20.0, 6.4, 0.7)
b.silk("USB", 31.0, 50.5, 0.8)

b.save()
