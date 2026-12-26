#!/usr/bin/env python3
"""Simulated remote peer for isolated egress_guard tests.

Runs inside the peer network namespace. Logs:
  - every packet arriving on the veth peer interfaces (AF_PACKET, incoming only)
  - accepted TCP connections and data received on them (server side)

Usage: peer.py <logfile> <ifname> [<ifname> ...]
"""
import json
import socket
import struct
import sys
import threading
import time

LOG = sys.argv[1]
IFS = sys.argv[2:] or ["peer-ul", "peer-ts"]
_lock = threading.Lock()
PACKET_OUTGOING = 4


def log(rec):
    rec["ts"] = time.time()
    with _lock:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()


def sniffer(ifname):
    s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0003))
    s.bind((ifname, 0))
    while True:
        data, addr = s.recvfrom(65535)
        pkttype = addr[2]
        if pkttype == PACKET_OUTGOING:
            continue
        if len(data) < 14:
            continue
        eth = struct.unpack("!H", data[12:14])[0]
        rec = {"kind": "pkt", "if": ifname, "ethertype": hex(eth), "len": len(data)}
        if eth == 0x0800 and len(data) >= 34:
            ihl = (data[14] & 0x0F) * 4
            proto = data[23]
            rec.update({"ipver": 4, "proto": proto})
            if proto in (6, 17) and len(data) >= 14 + ihl + 4:
                sp, dp = struct.unpack("!HH", data[14 + ihl:14 + ihl + 4])
                rec.update({"sport": sp, "dport": dp})
        elif eth == 0x86DD and len(data) >= 54:
            nh = data[20]
            rec.update({"ipver": 6, "proto": nh})
            if nh == 58:
                rec["icmp6type"] = data[54]
            elif nh in (6, 17):
                sp, dp = struct.unpack("!HH", data[54:58])
                rec.update({"sport": sp, "dport": dp})
        log(rec)


def tcp_server(addr, port, family):
    s = socket.socket(family, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((addr, port))
    s.listen(16)
    while True:
        c, peer = s.accept()
        log({"kind": "tcp_accept", "addr": addr, "port": port, "peer": peer[0]})
        try:
            c.sendall(b"PONG\n")
            c.settimeout(1.0)
            try:
                data = c.recv(4096)
                if data:
                    log({"kind": "tcp_data", "addr": addr, "port": port,
                         "data": data.decode("utf-8", "replace")})
            except OSError:
                pass
        except OSError:
            pass
        finally:
            c.close()


def main():
    threads = []
    for ifname in IFS:
        t = threading.Thread(target=sniffer, args=(ifname,), daemon=True)
        t.start()
        threads.append(t)
    servers = [
        ("10.99.0.1", 9002, socket.AF_INET),
        ("100.64.0.1", 9002, socket.AF_INET),
        ("fd00:99::1", 9002, socket.AF_INET6),
        ("fd00:64::1", 9002, socket.AF_INET6),
    ]
    for addr, port, fam in servers:
        t = threading.Thread(target=tcp_server, args=(addr, port, fam), daemon=True)
        t.start()
        threads.append(t)
    log({"kind": "peer_ready"})
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
