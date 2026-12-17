#!/usr/bin/env python3
"""Generate pcb-design/board.svg (placement + footprints, 1 unit = 1 mm).

Footprint sources:
  U1  ESP32-S2-WROOM  - Espressif datasheet v1.5, Fig.10 Recommended PCB Land Pattern
  J1  USB-A THT       - Wurth 61400416021 datasheet, Recommended Hole Pattern
  J2  USB-C 6P power  - GCT USB4125 drawing rev A6, Recommended PCB Layout
Others are standard IPC packages (SOT-223, SOT-23-6, 0402/0603/0805/1206, 2.54 header).
"""
from pathlib import Path

W, H = 44.0, 56.0          # board size, mm
S = 12                      # px per mm in the preview (viewBox stays in mm)
out = []

def rect(x, y, w, h, cls, rx=0):
    out.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" rx="{rx}" class="{cls}"/>')

def crect(cx, cy, w, h, cls, rx=0):
    rect(cx - w / 2, cy - h / 2, w, h, cls, rx)

def circ(cx, cy, r, cls):
    out.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" class="{cls}"/>')

def text(x, y, s, cls="silk-t", anchor="middle", size=None, rot=0):
    st = f' font-size="{size}"' if size else ""
    tr = f' transform="rotate({rot} {x:.3f} {y:.3f})"' if rot else ""
    out.append(f'<text x="{x:.3f}" y="{y:.3f}" text-anchor="{anchor}" class="{cls}"{st}{tr}>{s}</text>')

def tht(cx, cy, drill, ring, cls="pad"):
    circ(cx, cy, ring / 2, cls)
    circ(cx, cy, drill / 2, "drill")

def slot(cx, cy, w, h):
    crect(cx, cy, w + 0.5, h + 0.5, "pad", rx=(w + 0.5) / 2)
    crect(cx, cy, w, h, "drill", rx=w / 2)

def two_pad(cx, cy, pitch, pw, ph, ref, val, vertical=False, body=None):
    if vertical:
        crect(cx, cy - pitch / 2, ph, pw, "pad"); crect(cx, cy + pitch / 2, ph, pw, "pad")
        bw, bh = (body or (ph + 0.6, pitch + pw + 0.4))
    else:
        crect(cx - pitch / 2, cy, pw, ph, "pad"); crect(cx + pitch / 2, cy, pw, ph, "pad")
        bw, bh = (body or (pitch + pw + 0.4, ph + 0.6))
    crect(cx, cy, bw, bh, "silk")
    text(cx, cy - bh / 2 - 0.4, ref, size=0.9)

# ---------------- board ----------------
rect(0, 0, W, H, "board", rx=1.5)
for (x, y) in [(3.5, 3.5), (40.5, 3.5), (3.5, 30.0), (40.5, 30.0)]:
    circ(x, y, 3.0, "keep"); circ(x, y, 1.6, "drill"); text(x, y + 4.3, "M3", size=0.9)

# ---------------- U1 ESP32-S2-WROOM (18 x 31) ----------------
MX, MY = 13.0, 0.0                       # module top-left; antenna at board top edge
rect(MX, MY, 18, 31, "silk")
rect(MX, MY, 18, 6.22, "antenna")
text(MX + 9, MY + 3.6, "ANTENNA KEEP-OUT", "note", size=1.0)
text(MX + 9, MY + 14, "U1", size=1.6)
text(MX + 9, MY + 16, "ESP32-S2-WROOM", size=1.1)
left_names = ["GND","3V3","IO0","IO1","IO2","IO3","IO4","IO5","IO6","IO7","IO8","IO9","IO10","IO11","IO12","IO13"]
right_names = ["GND","EN","IO46","IO45","RXD0","TXD0","IO42","IO41","IO40","IO39","IO38","IO37","IO36","IO35","IO34","IO33"]  # pins 42..27, top to bottom
bot_names = ["IO14","IO15","IO16","IO17","IO18","IO19","IO20","IO21","IO26","GND"]
for i in range(16):                      # pins 1..16 left, 1.5 mm pitch, pin1 centre 7.5 from top
    y = MY + 7.5 + i * 1.5
    crect(MX + 0.25, y, 1.5, 0.9, "pad")       # 0.5 outside edge, 1.0 inside
    text(MX + 1.4, y + 0.3, left_names[i], "pin", anchor="start")
    crect(MX + 18 - 0.25, y, 1.5, 0.9, "pad")   # pins 42..27 right
    text(MX + 16.6, y + 0.3, right_names[i], "pin", anchor="end")
for i in range(10):                      # pins 17..26 bottom, first 2.25 from left
    x = MX + 2.25 + i * 1.5
    crect(x, MY + 31 + 0.25, 0.9, 1.5, "pad")
    text(x, MY + 29.6, bot_names[i], "pin", size=0.42, rot=-90, anchor="start")
text(MX - 0.6, MY + 7.8, "1", "silk-t", size=0.9, anchor="end")
for r in range(3):                       # thermal pad 3x3 of 1x1, pitch 1.5 (4 mm block)
    for c in range(3):
        crect(MX + 7.81 + 0.5 + c * 1.5, MY + 31 - 15.45 - 4 + 0.5 + r * 1.5, 1, 1, "pad")

# ---------------- J1 USB-A Wurth 61400416021 ----------------
AX, AFRONT = 12.0, H                     # centre x, mating face at board edge
pin_y = AFRONT - 10.28 - 2.71            # signal row
tab_y = AFRONT - 10.28                   # shell tabs
crect(AX, AFRONT - 7.0, 14.5, 14.0, "silk")
for i, dx in enumerate([-3.5, -1.0, 1.0, 3.5]):
    tht(AX + dx, pin_y, 0.92, 1.5, "pad-sq" if i == 0 else "pad")
for dx in (-6.57, 6.57):
    tht(AX + dx, tab_y, 2.30, 3.2)
text(AX, AFRONT - 4.0, "J1  USB-A (HOST → PRINTER)", size=1.0)
text(AX, AFRONT - 2.4, "1 VBUS  2 D-  3 D+  4 GND", "note", size=0.8)

# ---------------- J2 USB-C 6P power only, GCT USB4125 ----------------
CX, CFRONT = 34.5, H
pad_y = CFRONT - 6.80 + 0.6              # pad row at rear of body
crect(CX, CFRONT - 3.4, 8.94, 6.80, "silk")
for dx, w in [(-2.75, .8), (-1.52, .7), (-0.5, .76), (0.5, .76), (1.52, .7), (2.75, .8)]:
    crect(CX + dx, pad_y, w, 1.2, "pad")
for dx in (-4.32, 4.32):
    slot(CX + dx, pad_y + 0.68, 0.6, 1.7)
    slot(CX + dx, pad_y + 0.68 + 3.80, 0.6, 1.2)
text(CX, CFRONT - 2.6, "J2  USB-C 5V IN", size=1.0)
text(CX, CFRONT - 1.2, "GND VBUS CC1 CC2 VBUS GND", "note", size=0.6)

# ---------------- power: U2 AMS1117-3.3 SOT-223 ----------------
LX, LY = 37.0, 41.0
for dx in (-2.3, 0, 2.3):
    crect(LX + dx, LY + 3.15, 1.2, 2.0, "pad")
crect(LX, LY - 3.15, 3.6, 2.0, "pad")
crect(LX, LY, 6.7, 3.7, "silk")
text(LX, LY + 0.4, "U2 3V3", size=0.9)
two_pad(30.0, 41.0, 1.9, 1.2, 1.4, "C3", "10u")          # 0805 input
two_pad(33.0, 36.0, 1.9, 1.2, 1.4, "C4", "22u")          # 0805 output
two_pad(36.0, 34.0, 1.0, 0.6, 0.6, "C5", "100n")         # 0402
# CC pull-downs 5.1k 0402 next to J2
two_pad(31.0, 46.6, 1.0, 0.6, 0.6, "R1", "5k1", vertical=True)
two_pad(29.0, 46.6, 1.0, 0.6, 0.6, "R2", "5k1", vertical=True)

# ---------------- USB-A side: fuse + ESD ----------------
two_pad(4.5, 38.5, 2.8, 1.0, 1.8, "F1", "0.5A", vertical=True)   # 1206 PPTC
two_pad(9.0, 39.0, 1.9, 1.2, 1.4, "C6", "47u", vertical=True)                   # 0805 bulk on VBUS
# U3 USBLC6-2SC6 SOT-23-6
EX, EY = 20.5, 38.5
for dx in (-0.95, 0, 0.95):
    crect(EX + dx, EY - 1.1, 0.6, 1.0, "pad"); crect(EX + dx, EY + 1.1, 0.6, 1.0, "pad")
crect(EX, EY, 3.1, 1.8, "silk")
text(EX + 2.2, EY + 0.3, "U3", anchor="start", size=0.9)
two_pad(16.0, 36.0, 1.0, 0.6, 0.6, "R3", "22R")   # D- series
two_pad(16.0, 38.0, 1.0, 0.6, 0.6, "R4", "22R")   # D+ series

# ---------------- left zone: buttons, EN RC ----------------
for (by, ref, lab) in [(10.0, "SW1", "BOOT"), (21.0, "SW2", "RESET")]:
    crect(6.0, by, 5.2, 5.2, "silk")
    circ(6.0, by, 1.6, "silk")
    for dx in (-3.05, 3.05):
        for dy in (-1.85, 1.85):
            crect(6.0 + dx, by + dy, 1.0, 0.75, "pad")
    text(6.0, by - 3.3, f"{ref} {lab}", size=0.9)
two_pad(9.5, 27.0, 1.0, 0.6, 0.6, "R5", "10k", vertical=True)   # EN pull-up
two_pad(7.5, 27.0, 1.0, 0.6, 0.6, "C1", "1u", vertical=True)    # EN cap
two_pad(11.0, 31.5, 1.0, 0.6, 0.6, "C2", "100n", vertical=True)  # 3V3 decoupling at pin 2
two_pad(9.0, 31.5, 1.9, 1.2, 1.4, "C7", "10u", vertical=True)

# ---------------- right zone: UART header, LED ----------------
for i, n in enumerate(["GND", "TX", "RX", "3V3"]):
    y = 9.0 + i * 2.54
    tht(38.0, y, 1.0, 1.7, "pad-sq" if i == 0 else "pad")
    text(40.0, y + 0.35, n, "pin", anchor="start", size=0.8)
rect(36.73, 7.73, 2.54, 10.16, "silk")
text(37.8, 6.6, "J3 UART", size=0.9)
two_pad(36.0, 22.0, 1.6, 0.8, 0.8, "D1", "LED", vertical=True)   # 0603
two_pad(38.0, 22.0, 1.0, 0.6, 0.6, "R6", "1k", vertical=True)

# ---------------- labels ----------------
text(22.0, 33.6, "PRINTLINK S2 · v1 · 44×56 mm", "silk-t", size=0.8)

# ---------------- dimensions ----------------
dims = [
    f'<line x1="0" y1="-3" x2="{W}" y2="-3" class="dim"/>',
    f'<line x1="-3" y1="0" x2="-3" y2="{H}" class="dim"/>',
]
out += dims
text(W / 2, -3.6, f"{W:g} mm", "dim-t", size=1.4)
text(-3.6, H / 2, f"{H:g} mm", "dim-t", size=1.4, rot=-90)

style = """
.board{fill:#1f5f3a;stroke:#e8e2c8;stroke-width:.2}
.pad,.pad-sq{fill:#d9a441;stroke:none}
.pad-sq{fill:#e8b552}
.drill{fill:#111}
.keep{fill:none;stroke:#e8e2c8;stroke-width:.15;stroke-dasharray:.6 .4}
.silk{fill:none;stroke:#f4f1e6;stroke-width:.15}
.antenna{fill:#ffffff18;stroke:#ff7a59;stroke-width:.15;stroke-dasharray:.6 .4}
text{font-family:ui-monospace,Menlo,monospace}
.silk-t{fill:#f4f1e6;font-size:1.1px}
.pin{fill:#cfd8cf;font-size:.5px}
.note{fill:#ffcf9e;font-size:.8px}
.dim{stroke:#888;stroke-width:.1}
.dim-t{fill:#aaa}
"""
pad = 6
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{(W+2*pad)*S:.0f}" height="{(H+2*pad)*S:.0f}" '
       f'viewBox="{-pad} {-pad} {W+2*pad} {H+2*pad}">\n<style>{style}</style>\n'
       f'<rect x="{-pad}" y="{-pad}" width="{W+2*pad}" height="{H+2*pad}" fill="#141414"/>\n'
       + "\n".join(out) + "\n</svg>\n")
Path(__file__).with_name("board.svg").write_text(svg)
print("wrote board.svg")
