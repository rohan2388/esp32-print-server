#!/usr/bin/env python3
"""Integration tests for the ESP32 print server.

Usage: tools/test_server.py <host> [--sizes 1k,1M,20M] [--printer]

Sends random payloads to tcp/9100 and checks via GET /status that the ESP
received exactly the same number of bytes with the same CRC-32.
Without --printer the ESP must have no printer attached (sink mode), so
random bytes are safe. With --printer, only a harmless status/probe test runs.
"""
import argparse, json, os, socket, sys, time, urllib.request, zlib

def status(host):
    return json.load(urllib.request.urlopen(f"http://{host}/status", timeout=5))

def wait_job(host, prev_total, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        s = status(host)
        if s["jobs"]["total"] > prev_total and not s["jobs"]["active"]:
            return s
        time.sleep(0.2)
    raise TimeoutError("job never completed")

def send(host, data):
    with socket.create_connection((host, 9100), timeout=30) as c:
        c.sendall(data)
        c.shutdown(socket.SHUT_WR)
        c.settimeout(5)
        try:
            while c.recv(4096): pass
        except socket.timeout:
            pass

def parse_size(s):
    m = {"k": 1024, "m": 1024**2}
    return int(float(s[:-1]) * m[s[-1].lower()]) if s[-1].lower() in m else int(s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host")
    ap.add_argument("--sizes", default="1,1k,64k,1M,10M")
    ap.add_argument("--printer", action="store_true")
    a = ap.parse_args()

    st = status(a.host)
    print("printer:", json.dumps(st["printer"]))
    fails = 0
    if not a.printer:
        if st["printer"]["connected"]:
            sys.exit("a printer is attached: refusing to send random bytes (use --printer)")
        for sz in a.sizes.split(","):
            n = parse_size(sz)
            data = os.urandom(n)
            prev = status(a.host)["jobs"]["total"]
            t = time.time()
            send(a.host, data)
            s = wait_job(a.host, prev)["jobs"]
            dt = time.time() - t
            ok = s["last_bytes"] == n and int(s["last_crc32"], 16) == zlib.crc32(data)
            fails += not ok
            print(f"{'PASS' if ok else 'FAIL'} {n:>10} bytes  crc {s['last_crc32']}  {n/dt/1024:8.0f} KB/s")
        # concurrent clients queue in the backlog and are served in turn
        prev = status(a.host)["jobs"]["total"]
        import threading
        th = [threading.Thread(target=send, args=(a.host, os.urandom(200_000))) for _ in range(3)]
        [t.start() for t in th]; [t.join() for t in th]
        time.sleep(1)
        got = status(a.host)["jobs"]["total"] - prev
        fails += got != 3
        print(f"{'PASS' if got == 3 else 'FAIL'} 3 concurrent clients -> {got} jobs")
    else:
        ps = st["printer"]
        ok = ps["connected"] and ps["device_id"]
        fails += not ok
        print(f"{'PASS' if ok else 'FAIL'} printer attached, 1284 ID read")
    s = status(a.host)
    print(f"jobs total={s['jobs']['total']} failed={s['jobs']['failed']} free_heap={s['free_heap']}")
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
