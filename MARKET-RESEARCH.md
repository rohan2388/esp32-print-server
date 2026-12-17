# Wi-Fi USB print servers

All three options share a USB printer over Wi-Fi. The main differences are how clients submit jobs and how operators can troubleshoot them.

| Product | Documented printing options | Practical difference |
| --- | --- | --- |
| [ESP32-S3 project](README.md) | Raw TCP on port 9100 | The client driver prepares printer-ready bytes. The firmware exposes JSON status and records a CRC-32 checksum per job. |
| [TP-Link TL-WPS510U](https://www.tp-link.com/us/home-networking/print-server/tl-wps510u/) | LPR/LPD and IPP | Fits networks that already use IPP queues. |
| [StarTech PM1115UW](https://www.startech.com/en-us/products/pm1115uw) | LPR/LPD and SMB over IP | Adds 10/100 Ethernet for sites with unreliable Wi-Fi and SNMP for monitoring. |

## Recommendation

Keep raw TCP for clients with working socket queues. If users need an existing queue to work unchanged, investigate LPR/LPD first because both commercial models support it.

Publish a compatibility table starting with the Canon PIXMA G2730 tested in the README. Record the client OS, driver and successful print test for each model. A working local driver alone does not establish that the printer accepts a raw stream through the firmware's USB Printer Class interface.

## India pricing and DIY alternatives

- [Proprint TK178 on Flipkart](https://1.www.flipkart.com/proprint-tk178-wireless-print-server/p/itmb96d4807d5a64) was listed at ₹2,037. The description mixes TK178 and TK1178, so verify the hardware and protocols before buying.
- [Wavlink WL-NU516U1](https://www.wavlink.com/index.php/en_us/product/WL-NU516U1.html) supports JetDirect/AppSocket over a Wi-Fi or wired network. [Cartnow India](https://cartnow.in/collections/electronics/products/wavlink-nu516u1-usb2-0-wireless-printer-server-with-10-100mbps-lan-bridge-wifieu-plug) listed it at ₹4,999. Prices are snapshots. Neither listing confirms Canon G2730 compatibility.
- [MAXXTANG/ESP32S3_PrintServer](https://github.com/MAXXTANG/ESP32S3_PrintServer) uses the same ESP32-S3 and raw port 9100 approach. It is a DIY alternative.
