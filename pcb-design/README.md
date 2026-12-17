# Printlink PCBs

Two 40 × 52 mm, 2-layer, 1.6 mm boards with the same outline and M3 holes.

| Board | What it is |
|---|---|
| `printlink-s2` | The product (v2; file names kept from v1). ESP32-S3-MINI-1-N4R2 (4 MB flash, 2 MB PSRAM), USB-A host port to the printer, USB-C 5 V in, WS2812B status LED. No buttons and no headers. |
| `printlink-programmer` | Bench/production jig. USB-C → CH340C with esptool auto-reset, 6 SMD pogo pins. |

## Order at JLCPCB (or PCBWay)
Every part, pogo pins included, is a stocked LCSC part, chosen in December 2026 against JLCPCB stock.
JLCPCB: upload `fab/<board>/<board>-gerbers.zip`, turn on assembly, then upload
`fab/jlcpcb/<board>-bom-jlc.csv` and `fab/jlcpcb/<board>-cpl-jlc.csv`.
PCBWay: `fab/<board>/<board>-bom.csv` and `<board>-cpl.csv` (origin = board bottom-left).
Each board has 3 fiducials. Footprints for U1/J1/J2 (main) and J1/P1–P6 (programmer) are LCSC's
own land patterns (`kicad/footprints/printlink.pretty`, fetched with easyeda2kicad); still check
rotations in JLCPCB's placement preview.

## Programming a board
1. Screw M3 × 4 mm hex standoffs into all four programmer holes. The SMD pogo pins
   (BWCD-L5.0W2.0H2.5) stand 5 mm, so they compress about 1 mm. Check the pin's stroke on the
   first jig; use 4.5 mm standoffs or washers if it bottoms out.
2. Lay the Printlink board on the posts, parts up. Its bottom pads (5V GND TX RX EN IO0) sit on
   the pogo pins. Press down, or add M3 nuts or a clamp for a hands-free jig.
3. Plug the programmer's USB-C into the PC and run `idf.py -p /dev/ttyUSB0 flash`.
   The programmer powers the board and drives EN/IO0, so there is nothing to press.

## 3D models
- `fab/<board>/<board>.step`: full board with parts, for any CAD tool (Fusion, FreeCAD, SolidWorks)
  and for enclosure design. `<board>.glb` is the same with full colours, for viewers.
- `fab/printlink-jig.step` / `printlink-jig.png`: the programming stack: programmer,
  4 mm standoffs, main board on the pogo pins. `solidcraft/*.sc`: the same three models for SolidCraft.
- Part models: KiCad's library, plus `kicad/3dmodels/`:
  - `ESP32-S3-MINI-1.step`: Espressif's official model (github.com/espressif/kicad-libraries)
  - `USB_A_C2346.step`, `USB_C_6P_C456012.step`, `USB_C_16P_C2765186.step`,
    `Pogo_SMD_BWCD-L5.0W2.0H2.5.step`: LCSC/EasyEDA models of the ordered parts.

The 3D renders and the jig need CadQuery: `python3 -m venv ~/.venvs/cq && ~/.venvs/cq/bin/pip install cadquery`,
then `CADQUERY_PY=~/.venvs/cq/bin/python kicad/make.sh`.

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
| USB | U1 GPIO19/GPIO20 (pins 23/24) → R3/R4 22 Ω → U3 → J1 D−/D+ |
| EN | U1 pin 45, R5 10 kΩ to 3V3, C1 1 µF to GND (power-on reset), PROG EN |
| IO0 | U1 pin 4 (internal pull-up), PROG IO0 |
| UART | U1 TXD0/RXD0 → PROG TX/RX |
| LED_DIN | U1 GPIO48 (pin 30) → D1 |

## printlink-programmer connections
| Net | Between |
|---|---|
| VBUS | J1 → U2 (3V3 for the CH340C), U3, C4, F1 |
| +5V_TGT | F1 500 mA → pogo 5V (P1), power LED |
| UART | CH340C TXD → pogo RX; CH340C RXD ← pogo TX (3.3 V logic) |
| Auto-reset | Q1: base←DTR (10k), emitter RTS, collector EN. Q2: base←RTS (10k), emitter DTR, collector IO0 |

## Firmware
The board uses an ESP32-S3, like the dev board, so the firmware's defaults fit: target esp32s3,
status LED on GPIO48 (`CONFIG_PS_LED_GPIO=48`), USB host on GPIO19/20. Enable PSRAM in quad mode
(N4R2 has 2 MB quad PSRAM), not octal.
