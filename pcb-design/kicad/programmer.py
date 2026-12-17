#!/usr/bin/env python3
"""Printlink programmer: USB-C -> CH340C USB-UART with esptool auto-reset, pogo pins.

Same outline and M3 holes as the main board. Four M3 x 4 mm standoffs hold the main board above it,
component side up: its bottom programming pads press on the six 5 mm SMD pogo pins. The programmer powers the board (5 V through a fuse) and drives EN/IO0 so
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

# ------------------------------------------------------------------ J1 USB-C 16P (data), TYPE-C 16PIN 2MD(073), LCSC C2765186
# LCSC land pattern: opening toward local +y, front at y +4.9. Paired pads (A1B12 ...) are one pad each.
j1 = place("printlink", "USB_C_16P_C2765186", "J1", "TYPE-C 16P", 31.0, H - 4.9,
           pads={"A1B12": "GND", "B1A12": "GND", "A4B9": "VBUS", "B4A9": "VBUS",
                 "A5": "CC1", "B5": "CC2", "A6": "USB_D+", "B6": "USB_D+", "A7": "USB_D-", "B7": "USB_D-",
                 "13": "GND", "14": "GND"})
b.model(j1, "USB_C_16P_C2765186.step")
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

# ------------------------------------------------------------------ pogo pins: 6 x SMD BWCD-L5.0W2.0H2.5 (LCSC C2826549), 5 mm tall
# Soldered by the assembler on the top side, pointing up at the main board's bottom pads.
for i, (netname, label) in enumerate(PROG_PADS):
    x, y = prog_pad_xy(i)
    pp = place("printlink", "Pogo_SMD_BWCD-L5.0W2.0H2.5", f"P{i + 1}", "Pogo 5mm", x, y,
               pads={"1": POGO_NET[netname]})
    b.model(pp, "Pogo_SMD_BWCD-L5.0W2.0H2.5.step")
    pp.Reference().SetVisible(False)
    b.silk(label, x + (-2.6 if i % 2 == 0 else 2.7), y, 0.7)
x0, y0 = prog_pad_xy(0); x1, y1 = prog_pad_xy(5)
b.silk("POGO", (x0 + x1) / 2, y0 - 2.3, 0.7)

# ------------------------------------------------------------------ holes, fiducials, marking
b.mounting_holes()
b.fiducials([(2.2, 14.0), (38.0, 27.0), (22.0, 50.5)])
b.silk("PRINTLINK PROGRAMMER v2", 20.0, 3.0, 1.0)
b.silk("4x M3 x 4mm standoffs", 20.0, 5.0, 0.7)
b.silk("board on top, parts up", 20.0, 6.4, 0.7)
b.silk("USB", 31.0, 50.5, 0.8)

b.save()
