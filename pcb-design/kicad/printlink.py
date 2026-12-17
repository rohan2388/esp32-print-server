#!/usr/bin/env python3
"""Printlink main board (ESP32-S3-MINI-1) (production): placement, nets, net classes.
Routing is done afterwards by Freerouting (see make.sh).

No buttons and no header: flashing goes through six B.Cu test pads that the programmer
board's pogo pins touch (5V, GND, TX, RX, EN, IO0; see common.PROG_PADS).
"""
import os
import pcbnew
from common import Pcb, W, H, PROG_PADS, prog_pad_xy

HERE = os.path.dirname(os.path.abspath(__file__))
b = Pcb(os.path.join(HERE, "printlink-s2.kicad_pcb"))
place = b.place

b.netclass("Power", 0.6, 0.2, ["VBUS_IN", "+5V_HOST", "+3V3", "GND"])
b.netclass("USB", 0.3, 0.2, ["USB_D*", "MCU_D*"])

# ------------------------------------------------------------------ U1 ESP32-S3-MINI-1-N4R2 (LCSC C3013941)
# Espressif footprint: origin at the centre of the 15.4 mm pad grid; module body y -12.8..7.7,
# so y = 12.8 puts the antenna end flush with the top edge. The footprint carries the antenna keep-out.
mod = {"1": "GND", "2": "GND", "42": "GND", "43": "GND",
       "3": "+3V3", "4": "IO0", "30": "LED_DIN",     # GPIO48 -> WS2812 (firmware default CONFIG_PS_LED_GPIO=48)
       "23": "MCU_D-", "24": "MCU_D+",               # GPIO19 / GPIO20 native USB
       "39": "TXD0", "40": "RXD0", "45": "EN"}
for n in range(46, 66):
    mod[str(n)] = "GND"
u1 = place("printlink", "ESP32-S3-MINI-1", "U1", "ESP32-S3-MINI-1-N4R2", 20.0, 12.8, pads=mod, ref_xy=(20.0, 22.0))
b.model(u1, "ESP32-S3-MINI-1.step", offset=(-7.7, -7.7, 0))   # Espressif model, origin at its corner

# ------------------------------------------------------------------ J1 USB-A, 901-211A1021D10100 (LCSC C2346), LCSC land pattern
# Footprint: opening toward local +x, body x -2.52..11.48. Rotated so the opening faces the bottom edge.
j1 = place("printlink", "USB_A_C2346", "J1", "USB-A 901-211A1021D10100", 14.5, H - 11.48, 270,
           {"1": "+5V_HOST", "2": "USB_D-", "3": "USB_D+", "4": "GND", "0": "GND"})
b.model(j1, "USB_A_C2346.step", rot=(0, 0, 270))
b.box(j1, 14.5 - 7.45, H - 14.25, 14.5 + 7.45, H, pcbnew.F_CrtYd, 0.05)   # LCSC footprint has no courtyard

# ------------------------------------------------------------------ J2 USB-C power in, TYPE-C 6P (LCSC C456012)
# Footprint: opening toward local +y, front at y +4.63.
j2 = place("printlink", "USB_C_6P_C456012", "J2", "TYPE-C 6P", 32.0, H - 4.63,
           pads={"A5": "CC1", "B5": "CC2", "A9": "VBUS_IN", "B9": "VBUS_IN",
                 "A12": "GND", "B12": "GND", "7": "GND"})
b.model(j2, "USB_C_6P_C456012.step", rot=(0, 0, 180))
place("Resistor_SMD", "R_0402_1005Metric", "R1", "5.1k", 30.5, 41.8, 90, {"1": "CC1", "2": "GND"})
place("Resistor_SMD", "R_0402_1005Metric", "R2", "5.1k", 33.5, 41.8, 90, {"1": "CC2", "2": "GND"})

# ------------------------------------------------------------------ 3V3: AMS1117-3.3 (1 GND, 2 OUT, 3 IN)
place("Package_TO_SOT_SMD", "SOT-223-3_TabPin2", "U2", "AMS1117-3.3", 33.0, 35.0, 90,
      {"1": "GND", "2": "+3V3", "3": "VBUS_IN"})
place("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF", 38.0, 41.0, 90, {"1": "VBUS_IN", "2": "GND"})
place("Capacitor_SMD", "C_0805_2012Metric", "C4", "22uF", 26.5, 31.5, 0, {"1": "+3V3", "2": "GND"})
place("Capacitor_SMD", "C_0402_1005Metric", "C5", "100nF", 26.5, 33.5, 0, {"1": "+3V3", "2": "GND"})

# ------------------------------------------------------------------ module decoupling + EN power-on reset (RC)
place("Capacitor_SMD", "C_0805_2012Metric", "C7", "10uF", 10.0, 10.0, 90, {"1": "+3V3", "2": "GND"})
place("Capacitor_SMD", "C_0402_1005Metric", "C2", "100nF", 10.6, 7.3, 0, {"1": "+3V3", "2": "GND"})
place("Resistor_SMD", "R_0402_1005Metric", "R5", "10k", 30.0, 5.6, 0, {"1": "+3V3", "2": "EN"})
place("Capacitor_SMD", "C_0402_1005Metric", "C1", "1uF", 30.0, 7.6, 0, {"1": "EN", "2": "GND"})
# IO0 has the chip's internal pull-up: boots the app unless the programmer pulls it low.

# ------------------------------------------------------------------ WS2812B status LED (1 VDD, 2 DOUT, 3 VSS, 4 DIN)
place("LED_SMD", "LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm", "D1", "WS2812B-V6", 31.5, 26.5, 0,
      {"1": "+5V_HOST", "3": "GND", "4": "LED_DIN"})
place("Capacitor_SMD", "C_0402_1005Metric", "C8", "100nF", 31.5, 23.0, 0, {"1": "+5V_HOST", "2": "GND"})

# ------------------------------------------------------------------ USB-A host side: fuse, bulk, ESD, series R
place("Fuse", "Fuse_1206_3216Metric", "F1", "500mA PPTC", 25.0, 41.0, 90, {"1": "VBUS_IN", "2": "+5V_HOST"})
place("Capacitor_SMD", "C_0805_2012Metric", "C6", "47uF", 25.0, 46.5, 90, {"1": "+5V_HOST", "2": "GND"})
# USBLC6-2SC6: 1 IO1, 2 GND, 3 IO2, 4 IO2, 5 VBUS, 6 IO1
place("Package_TO_SOT_SMD", "SOT-23-6", "U3", "USBLC6-2SC6", 16.0, 31.0, 0,
      {"1": "USB_D-", "6": "USB_D-", "3": "USB_D+", "4": "USB_D+", "2": "GND", "5": "+5V_HOST"})
place("Resistor_SMD", "R_0402_1005Metric", "R3", "22R", 18.8, 25.0, 90, {"1": "MCU_D-", "2": "USB_D-"})
place("Resistor_SMD", "R_0402_1005Metric", "R4", "22R", 21.2, 25.0, 90, {"1": "MCU_D+", "2": "USB_D+"})

# ------------------------------------------------------------------ programming pads (bottom copper, no paste)
tp = b.custom("TP1", "PROG", "ProgPads_2x3_P2.54_Bottom", *prog_pad_xy(0))
for i, (netname, label) in enumerate(PROG_PADS):
    x, y = prog_pad_xy(i)
    b.add_pad(tp, str(i + 1), x, y, 1.8, back=True)
    b.silk(label, x + (-2.3 if i % 2 == 0 else 2.3), y, 0.7, pcbnew.B_SilkS)
b.box(tp, prog_pad_xy(0)[0] - 1.3, prog_pad_xy(0)[1] - 1.3, prog_pad_xy(5)[0] + 1.3, prog_pad_xy(5)[1] + 1.3,
      pcbnew.B_CrtYd, 0.05)
tp.Reference().SetVisible(False); tp.Value().SetVisible(False)
b.connect(tp, {str(i + 1): n for i, (n, _) in enumerate(PROG_PADS)})

# ------------------------------------------------------------------ holes, fiducials, marking
b.mounting_holes()
b.fiducials([(2.0, 24.0), (38.0, 13.5), (24.4, 50.6)])
b.silk("PRINTLINK S3 v2", 22.0, 36.0, 1.2, pcbnew.B_SilkS)
b.silk("PROG", 9.27, 23.0, 0.8, pcbnew.B_SilkS)
b.silk("5V IN", 32.0, 50.5, 0.8); b.silk("PRINTER", 14.5, 50.5, 0.8)

b.save()
