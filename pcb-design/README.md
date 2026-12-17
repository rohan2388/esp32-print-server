# Printlink S2 PCB (v1, placement draft)

`board.svg` — 44 × 56 mm, 2-layer, top view, 1 SVG unit = 1 mm. Regenerate: `python3 gen.py`.
`bom.csv` — parts with LCSC numbers (PCBWay assembly sources these; confirm stock in their BOM quote).

## Footprints (from datasheets)
| Ref | Part | Source |
|---|---|---|
| U1 | ESP32-S2-WROOM 18×31 mm, 42 pads 1.5×0.9 @ 1.5 mm pitch, 3×3 thermal (1×1 @ 1.5) | Espressif datasheet v1.5 Fig. 10 |
| J1 | Würth 61400416021: pins Ø0.92 @ 2.5/2.0/2.5 mm (7 mm span), shell Ø2.30 @ 13.14 mm, 2.71 mm in front of pins, 10.28 mm from mating face | Würth datasheet p.1 |
| J2 | GCT USB4125: pads 1.2 tall, GND ±2.75 (0.8 w), VBUS ±1.52 (0.7 w), CC ±0.5; shell slots @ 8.64 mm | GCT drawing rev A6 |

## Nets
- J2 VBUS → U2 IN (C3) ; U2 OUT 3V3 (C4,C5) → U1 pin 2 (C2,C7), J3 3V3
- J2 CC1/CC2 → R1/R2 5.1k → GND
- J2 VBUS → F1 → J1 VBUS (C6)
- U1 IO19 (USB D-) → R3 → U3 → J1 D- ; U1 IO20 (USB D+) → R4 → U3 → J1 D+
- U1 EN (41) → R5 10k to 3V3, C1 1µF to GND, SW2 to GND
- U1 IO0 (3) → SW1 to GND
- U1 TXD0/RXD0 → J3 ; IO15 → R6 → D1 → GND

## Notes / still to do
- Native USB on S2 is used as host for the printer, so flashing is via J3 UART + BOOT.
- Antenna keep-out: no copper on any layer under the top 6.22 mm of U1; it sits at the board edge.
- J2 slot positions are approximate from the drawing — verify against the GCT footprint before fab.
- Routing not done; next step is KiCad (import these positions) for traces + Gerbers.
- ESP32-S2-WROOM is EOL; ESP32-S2-SOLO-2 is the current module (different land pattern).
