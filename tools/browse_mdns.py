#!/usr/bin/env python3
"""Show how the print server appears on the network (DNS-SD / Bonjour).
Usage: tools/browse_mdns.py   (needs: pip install zeroconf)"""
import time
from zeroconf import Zeroconf, ServiceBrowser

TYPE = "_pdl-datastream._tcp.local."
zc = Zeroconf()
found = []
class L:
    def add_service(self, z, t, n): found.append(n)
    def update_service(self, z, t, n): pass
    def remove_service(self, z, t, n): pass
ServiceBrowser(zc, TYPE, L())
time.sleep(4)
for n in found:
    i = zc.get_service_info(TYPE, n, 3000)
    if not i: continue
    print(f"{n}\n  host {i.server} {i.parsed_addresses()} port {i.port}")
    for k, v in i.properties.items():
        print(f"  {k.decode()} = {v.decode() if v else ''}")
if not found: print("no _pdl-datastream printers found")
zc.close()
