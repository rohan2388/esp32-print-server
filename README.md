# ESP32-S3 USB Print Server

Turns an ESP32-S3 into a Wi-Fi print server for a USB printer, like an HP JetDirect box.
PCs send print jobs over the network to **TCP port 9100** (raw/"socket" printing). The ESP
passes the bytes unchanged to the printer over USB OTG.

```
PC / phone ──Wi-Fi──► ESP32-S3 ──USB OTG (host)──► USB printer
             tcp/9100 raw           USB Printer Class 0x07, bulk OUT/IN
             http/80 status page
             mDNS printserver.local
```

The ESP does **not** convert documents. The PC's printer driver (CUPS on Linux/macOS, the
vendor driver on Windows) turns the document into the printer's own format, and the ESP
only carries those bytes. Any printer with a working driver on the PC can be used.

## Hardware

| Item | Notes |
|---|---|
| Board | ESP32-S3 with 8 MB octal PSRAM and 16 MB flash, two USB-C ports |
| `UART` port (FTDI FT232, `/dev/ttyUSB0`) | Flashing and serial logs. Keep it connected to the PC. |
| `USB` port (native S3 USB, `/dev/ttyACM0` while it is still a device) | Runs in **host** mode. Connect it to the printer with an OTG adapter or a USB-C to USB-B cable. |
| Printer tested | Canon PIXMA G2730 (USB-only multifunction inkjet) |

**VBUS power:** in host mode the board must supply 5 V on the USB connector. Many printers
don't connect over USB until they detect VBUS. On this board (a YD-ESP32-S3 / DevKitC-1 clone),
bridge the **"IN-OUT"** solder pad (left of the RGB LED, near the USB-C ports) so the 5 V reaches
the native USB port's VBUS. Only do this when the board is powered from the UART port or the 5 V pin,
not from two sources fighting each other.

> Once the firmware is running, the native USB port is a host. It no longer appears on the
> PC as `/dev/ttyACM0`. Always flash and read logs through the UART port.

## Project layout

```
update-wifi               Change the Wi-Fi network over USB, without rebuilding (see below)
CMakeLists.txt            ESP-IDF project; also loads sdkconfig.defaults.local
sdkconfig.defaults        Target, PSRAM, lwIP/Wi-Fi buffer tuning
sdkconfig.defaults.local  Wi-Fi credentials (git-ignored; copy from the .example file)
sdkconfig.defaults.local.example  Template for the file above
main/
  main.c                  Boot: NVS, USB host, Wi-Fi STA, mDNS, HTTP, print server
  ieee1284.c/.h           Parses the printer's IEEE 1284 Device ID (maker, model, languages)
  usb_printer.c/.h        USB Printer Class host driver (enumerate, claim, bulk I/O,
                          GET_DEVICE_ID, GET_PORT_STATUS, hot-plug)
  print_server.c/.h       tcp/9100 raw server, job stats, CRC-32 per job
  status_http.c           GET / (status page), GET /status (JSON), GET /led (set LED colour)
  status_led.c/.h         WS2812 status LED on GPIO48 (self-test, Wi-Fi/printer/job states)
  Kconfig.projbuild       Settings: SSID, password, hostname
  idf_component.yml       Depends on espressif/mdns and espressif/led_strip
tools/
  test_server.py          Integration tests (data integrity, throughput, concurrency)
  browse_mdns.py          Shows how the server appears on the network (needs `pip install zeroconf`)
test/
  test_ieee1284.c         Unit tests for the Device ID parser, run on the PC
```

## Build and flash

Requires ESP-IDF **v5.3.x** (installed at `~/esp/esp-idf`):

```bash
# one-time toolchain install
git clone -b v5.3.2 --recursive --depth 1 --shallow-submodules https://github.com/espressif/esp-idf.git ~/esp/esp-idf
~/esp/esp-idf/install.sh esp32s3
```

Create `sdkconfig.defaults.local` from the template (it's git-ignored because it holds the password):

```bash
cp sdkconfig.defaults.local.example sdkconfig.defaults.local   # then edit it
```

It looks like this:

```
CONFIG_PS_WIFI_SSID="YourSSID"
CONFIG_PS_WIFI_PASSWORD="YourPassword"
```

Then:

```bash
. ~/esp/esp-idf/export.sh
idf.py set-target esp32s3      # first time only
idf.py build
idf.py -p /dev/ttyUSB0 -b 921600 flash monitor
```

If you change `sdkconfig.defaults*`, delete `sdkconfig` before rebuilding so the new defaults
are applied (or use `idf.py menuconfig` → *Print server*).

At boot the log prints:

```
I main: IP 192.168.29.57  ->  http://192.168.29.57/  socket://192.168.29.57:9100
I usbprn: device 04a9:xxxx attached
I usbprn: 1284 ID: MFG:Canon;CMD:...;MDL:G2030 series;...
I usbprn: printer ready: iface 0 proto 2 OUT 0x01 IN 0x82
```

## Changing the Wi-Fi network

Connect the board's **UART** port to the PC, then:

```bash
./update-wifi "MyWiFi" "MyPassword"     # set network; use "" as the password for an open network
./update-wifi --clear                   # forget it and go back to the network built into the firmware
./update-wifi "MyWiFi" "pw" --port /dev/ttyUSB1   # if the board isn't /dev/ttyUSB0
```

It writes the network name and password to the board's settings flash, reboots the board, and
waits for it to connect:

```
OK: connected. http://192.168.29.57/   socket://192.168.29.57:9100   (also printserver.local)
FAILED to connect: reason 15 - wrong password. ...
FAILED to connect: reason 201 - network not found (check SSID spelling, case, and that it is 2.4 GHz). ...
```

Notes:
- No rebuild needed, only ESP-IDF's Python tools. Without ESP-IDF installed:
  `pip install esptool esp-idf-nvs-partition-gen pyserial`.
- Close any serial monitor first (the port must be free).
- The ESP32-S3 supports **2.4 GHz Wi-Fi only**.
- **How it works:** the network name and password are saved in NVS (namespace `pscfg`, keys
  `ssid`/`pass`) by rewriting the whole NVS partition at `0x9000` (24 KB). At boot the firmware
  uses these if they're set, otherwise `CONFIG_PS_WIFI_*` from the build. The boot log says
  which one was used: `wifi: SSID "…" from update-wifi (NVS)` or `from build config`.
- The password is stored on the board unencrypted (no flash encryption), like most consumer devices.

## How it works

### USB side (`usb_printer.c`)
- Installs the ESP-IDF USB Host library and registers one client.
- When a device is plugged in, it reads the configuration descriptor and picks the interface with
  **class 0x07 / subclass 0x01**, preferring protocol 2 (bidirectional). On a multifunction
  printer it claims **only** that interface (the scanner interface is ignored).
- It then reads the **IEEE 1284 Device ID** (`GET_DEVICE_ID`, which gives manufacturer, model and
  supported printer languages) and keeps a bulk IN read pending at all times. Replies from the
  printer (status answers) are buffered and passed back to the TCP client, which lets
  bidirectional drivers work.
- Writes are 16 KB bulk OUT transfers. A write may block for up to 5 minutes, because printers
  can stall during warm-up, while cleaning, or when out of paper.
- Hot-plug: unplugging is detected, the device is closed cleanly, and the next printer plugged
  in is picked up automatically.

### Network side (`print_server.c`)
- Port 9100 handles one job per TCP connection and one job at a time. Extra clients wait in the
  listen queue (4 deep).
- **Backpressure:** each 16 KB is only `recv()`'d after the printer has taken the previous chunk.
  When the printer is slow, the TCP window fills up and the PC simply waits, so the ESP never
  runs out of memory, whatever the job size.
- A job ends when the client closes the connection, or after 60 s with no data.
- Each job's byte count and CRC-32 are recorded, which is how the tests check data integrity.
- **Sink mode:** if no printer is attached, jobs are accepted and thrown away (the stats are
  still recorded). This is used to test the network side without wasting paper.

### Discovery: announcing as the attached printer
The ESP announces itself on the network with Bonjour (mDNS/DNS-SD). Host name `printserver.local`,
services `_pdl-datastream._tcp` (port 9100) and `_http._tcp` (port 80).

The print service takes its **name and details from the attached printer**. When a printer is
plugged in, its IEEE 1284 Device ID is parsed (`ieee1284.c`) and the record is republished
using the standard keys from the Bonjour Printing spec:

| Printer state | Announced name | TXT record |
|---|---|---|
| None plugged in | `ESP32 Print Server` | `printer=no`, `usb_*` empty |
| Canon plugged in | `Canon G2030 series (via ESP32)` *(whatever MFG/MDL the printer reports)* | `ty`, `product=(G2030 series)`, `usb_MFG=Canon`, `usb_MDL=…`, `usb_CMD=…`, `printer=yes` |

Plugging in or unplugging the printer updates the record straight away.

How each OS uses it:

| OS | Finds it automatically | Driver |
|---|---|---|
| macOS | Yes, in *Add Printer* under the printer's name | Picked from `usb_MFG`/`usb_MDL` when the Canon driver is installed |
| Linux / CUPS | Yes: `lpinfo -v` lists `dnssd://Canon…(via ESP32)._pdl-datastream._tcp.local/` | Choose the Canon driver |
| Windows | No (Windows uses WS-Discovery) | Add by IP: Raw, port 9100 |
| Phones | No (they need IPP/AirPrint) | — |

`CONFIG_PS_FAKE_1284_ID` (menuconfig → *Print server*, **test only**) announces a made-up
Device ID while no printer is attached, so discovery can be tested without one. Leave it empty in
normal builds.

### Status LED
The board's large **WS2812 RGB LED** (marked "RGB", on **GPIO48**, set by `CONFIG_PS_LED_GPIO`,
`-1` turns it off) shows what the server is doing:

Rule of thumb: **steady = fine, blinking = look at it.** Kept dim on purpose.

| LED | Meaning |
|---|---|
| Red → green → blue (once) | Power-on self-test |
| Dim white | Booting |
| Yellow blink (0.5 s on/off) | No Wi-Fi: connecting, or the connection was lost |
| **Amber, steady** | Online but **no printer** attached, so it can't print |
| **Green, steady** | All good: online, printer ready |
| Slow green pulse (2 s) | Print job being transferred |
| One short white flash | A job finished (shown even with no printer, so you can see a job arrived) |
| Red fast blink | Printer reports an error or paper empty. Checked every 3 s; **overrides everything** |

**Idle-off:** after **5 minutes** with nothing happening, the steady states (green, amber) turn
the LED off. Problem states (yellow blink for no Wi-Fi, red blink for a printer error) never turn
off. It lights up again on any print job, printer plug/unplug, Wi-Fi change, error, or `/led` command.
Set the time with `CONFIG_PS_LED_IDLE_OFF_S` (0 = always on). `/status` reports what the LED is
showing, e.g. `"led":"off (idle)"`, so you can check it remotely.

The three tiny LEDs next to it are power, TX and RX, wired in hardware. Firmware can't control them.

Set the colour remotely (for testing or identifying the board):

```bash
curl "http://printserver.local/led?r=120&g=0&b=120&s=20"   # purple for 20 s (r/g/b 0-255, s up to 3600)
curl "http://printserver.local/led"                        # back to automatic status
```

If the big LED never lights, the board's **"RGB" solder pad** (just right of the LED) may need
bridging. On some batches the LED isn't connected until it is.

### Status page
`http://printserver.local/` shows a live status page. `/status` returns JSON:
printer VID:PID, 1284 ID, port status (paper empty / error), job counters, and the last job's
size, CRC and duration.

## Adding the printer on a PC

### Linux (CUPS), as used by Chrome
```bash
sudo lpadmin -p G2730_ESP32 -E -v socket://printserver.local:9100 -m <driver> \
     -D "Canon G2730 via ESP32"
```
To find a driver: `lpinfo -m | grep -i canon`. See the *Printer driver* section below for what
was used for the G2730.

### Windows
Add printer → *Add a printer using a TCP/IP address* → host `printserver.local` (or the IP),
protocol **Raw**, port **9100** → choose the Canon G2730 driver.

### macOS
System Settings → Printers → Add → IP tab → protocol **HP JetDirect – Socket**, address
`printserver.local` → choose the Canon driver.

## Testing

`tools/test_server.py` sends data to the server and checks the results through `/status`:

```bash
# Network path. NO printer attached (sends random bytes!)
tools/test_server.py printserver.local --sizes 1,1k,64k,1M,10M,50M

# With a printer attached: checks enumeration and the 1284 ID only
tools/test_server.py printserver.local --printer
```

Results with no printer attached (sink mode), over 2.4 GHz Wi-Fi:

| Test | Result |
|---|---|
| 1 B, 1 KB, 64 KB, 1 MB, 10 MB, 50 MB jobs | All PASS: byte count and CRC-32 match exactly |
| Throughput | ~2.1 MB/s (far faster than any inkjet uses) |
| 3 clients at once | PASS: queued and served one after another, 3 jobs |
| Heap after 50 MB+ | Stable (~8.4 MB free), no leak |
| mDNS | `printserver.local` resolves correctly |

Device ID parser unit tests (run on the PC, no hardware):

```bash
mkdir -p build && gcc -Wall -Wextra -Imain main/ieee1284.c test/test_ieee1284.c -o build/test_ieee1284 && build/test_ieee1284
```

Discovery check (tested with `CONFIG_PS_FAKE_1284_ID` set to a Canon G-series ID: the record showed
`Canon G2030 series (via ESP32)` with every `usb_*` key filled in, and CUPS listed it as a `dnssd://` device):

```bash
pip install zeroconf && tools/browse_mdns.py
```

Quick manual checks:

```bash
curl http://printserver.local/status
printf 'Hello\r\n\f' | nc -q 3 printserver.local 9100   # only for printers that accept plain text
```
(Canon inkjets do **not** print plain text. They need driver output, so test them with a real
print from CUPS.)

## Troubleshooting

| Symptom | Fix |
|---|---|
| `printer.connected:false` with a printer plugged in | VBUS isn't powered (see Hardware), or a USB-C cable without data lines / missing OTG adapter |
| `no printer-class interface` in the log | Device isn't a USB printer, or it's a hub (hubs aren't enabled) |
| Wi-Fi `reason 201` repeating | Wrong SSID (it's case-sensitive) or AP not in range |
| Job stuck / `printer write failed` | Printer error (paper, ink, cover open). Check `/status` → `port_status` |

## Limitations / future work
- No IPP/AirPrint yet. Phones can't print driverless unless the printer itself understands a
  driverless format such as PWG raster or URF.
- No LPD (tcp/515). The scanner function of a multifunction printer isn't available over the network.
- Wi-Fi details are fixed at build time. A first-boot setup page (SoftAP) is a planned improvement.

## Setting up on another machine

```bash
git clone <this repo> && cd esp32-print-server
# 1. ESP-IDF v5.3.2 toolchain (see "Build and flash")
# 2. Wi-Fi details
cp sdkconfig.defaults.local.example sdkconfig.defaults.local && $EDITOR sdkconfig.defaults.local
# 3. Build (mdns is downloaded automatically into managed_components/)
. ~/esp/esp-idf/export.sh && idf.py set-target esp32s3 && idf.py build
```

- Serial port names differ by OS: `/dev/ttyUSB0` on Linux, `/dev/cu.usbserial-*` on macOS, `COMx`
  on Windows. Pass it with `-p` / `--port`.
- On Linux your user must be in the `dialout` group to use the serial port.
- **Never commit** `sdkconfig` or `sdkconfig.defaults.local`. Both contain the Wi-Fi password and
  both are in `.gitignore`.

## Project status (2026-12-16)

**Done and tested on the hardware**
- Firmware builds cleanly with ESP-IDF v5.3.2 and runs on the ESP32-S3 (8 MB PSRAM / 16 MB flash).
- Wi-Fi, mDNS (`printserver.local`), status page, raw tcp/9100 server.
- Network data path with no printer attached (sink mode): 1 B to 50 MB jobs arrive byte-exact
  (CRC-32 checked), ~2 MB/s, concurrent clients handled in turn, no memory leak.
- Bonjour announcement under the printer's name, verified with a fake Canon Device ID
  (`CONFIG_PS_FAKE_1284_ID`). CUPS discovered it as `dnssd://…`.
- `./update-wifi`: success, wrong password (reason 15), unknown network (reason 201), `--clear`.
- Device ID parser unit tests (`test/test_ieee1284.c`).

**Not yet tested (needs the printer next to the board)**
1. Connect the board's native USB port to the Canon G2730 (OTG adapter; VBUS may need the
   USB-OTG pad bridged, see Hardware). Expect `usbprn: printer ready` in the log, and
   `tools/test_server.py printserver.local --printer` to pass.
2. Note the real 1284 ID (`curl http://printserver.local/status`). Check that the announced
   name changes from `ESP32 Print Server` to the printer's name, and back again when unplugged.
3. Install Canon's Linux driver **on the PC, not the ESP**: "IJ Printer Driver Ver. 6.60 for
   Linux" (`cnijfilter2`) from Canon Asia's G2730 support page. Gutenprint 5.3.4 doesn't list
   the G2730.
4. Add the queue: `sudo lpadmin -p G2730_ESP32 -E -v socket://printserver.local:9100 -m <cnijfilter2 G2730 PPD>`
   (look it up with `lpinfo -m | grep -i g2730`).
5. Print a sample PDF from Chrome to that queue, then check the job counters in `/status` and
   the paper.

**Ideas for later:** IPP/AirPrint (only if the printer supports a driverless format), WS-Discovery so
Windows finds it automatically, a first-boot Wi-Fi setup page (SoftAP), firmware updates over Wi-Fi.
