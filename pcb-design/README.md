# Printlink PCBs

Two 40 × 52 mm, 2-layer, 1.6 mm boards with the same outline and M3 holes.

| Board | What it is |
|---|---|
| `printlink-s2` | The product. ESP32-S2-MINI-2 (4 MB flash, 2 MB PSRAM), USB-A host port to the printer, USB-C 5 V in, WS2812B status LED. No buttons and no headers. |
| `printlink-programmer` | Bench/production jig. USB-C → CH340C with esptool auto-reset, 2×3 pogo pins. |

## Order at PCBWay
Per board, from `fab/<board>/`: upload `<board>-gerbers.zip`; for assembly also
`<board>-bom.csv` and `<board>-cpl.csv` (pick-and-place, origin = board bottom-left).
Each board has 3 fiducials. BOM lines marked `VERIFY` have no confirmed LCSC part number.
The pogo pins on the programmer are fitted by hand after assembly (not in the pick-and-place).

## Programming a board
1. Screw M3 standoffs into all four programmer holes. Height = pogo pin length minus about half
   its stroke (for P75-E2 in R75-1C receptacles, about 8–10 mm above the programmer; set by trial).
2. Lay the Printlink board on the posts, parts up. Its bottom pads (5V GND TX RX EN IO0) sit on
   the pogo pins. Press down, or add M3 nuts or a clamp for a hands-free jig.
3. Plug the programmer's USB-C into the PC and run `idf.py -p /dev/ttyUSB0 flash`.
   The programmer powers the board and drives EN/IO0, so there is nothing to press.

## Rebuild
`kicad/make.sh` (or `make.sh printlink-s2` / `make.sh printlink-programmer`): places the parts,
autoroutes with Freerouting, pours GND on both layers, runs DRC (stops on any error), writes `fab/`.
Needs KiCad 9 and the Freerouting CLI in `~/.local/share/freerouting/`.
`common.py` holds the shared outline, holes and pad positions; keep them shared or the jig stops
lining up. There is no schematic: connections are defined in `printlink.py` / `programmer.py`.

## printlink-s2 connections
| Net | Between |
|---|---|
| VBUS_IN | J2 USB-C VBUS → U2 IN, C3, F1, PROG 5V |
| +5V_HOST | F1 → J1 VBUS, U3, C6, D1, C8 |
| +3V3 | U2 → U1 pin 3, C2, C4, C5, C7, R5 |
| USB | U1 IO19/IO20 → R3/R4 22 Ω → U3 → J1 D−/D+ |
| EN | U1 pin 45, R5 10 kΩ to 3V3, C1 1 µF to GND (power-on reset), PROG EN |
| IO0 | U1 pin 4 (internal pull-up), PROG IO0 |
| UART | U1 TXD0/RXD0 → PROG TX/RX |
| LED_DIN | U1 IO15 → D1 |

## printlink-programmer connections
| Net | Between |
|---|---|
| VBUS | J1 → U2 (3V3 for the CH340C), U3, C4, F1 |
| +5V_TGT | F1 500 mA → pogo 5V, power LED |
| UART | CH340C TXD → pogo RX; CH340C RXD ← pogo TX (3.3 V logic) |
| Auto-reset | Q1: base←DTR (10k), emitter RTS, collector EN. Q2: base←RTS (10k), emitter DTR, collector IO0 |

## Firmware changes the main board needs
- Status LED is on **GPIO15**: `CONFIG_PS_LED_GPIO=15` (the S2 has no GPIO48).
- `idf.py set-target esp32s2`, PSRAM enabled.
