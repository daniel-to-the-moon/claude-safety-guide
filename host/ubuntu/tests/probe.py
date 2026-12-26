#!/usr/bin/env python3
"""Outbound probe executed inside the system-under-test namespace.

Usage: probe.py <result-file> <case> [args...]

Cases:
  udp4 <dev> <dst> <dport> [sport]
  udp6 <dev> <dst> <dport> [sport]
  tcp4 <dev> <dst> <dport>
  tcp6 <dev> <dst> <dport>
  icmp6 <dev> <dst> <type> <hoplimit>
"""
import errno
import json
import socket
import struct
import sys

SO_BINDTODEVICE = 25
res_file, case = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
out = {"case": case, "args": args}


def finish(extra):
    out.update(extra)
    with open(res_file, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    sys.exit(0)


def bind_dev(sock, dev):
    sock.setsockopt(socket.SOL_SOCKET, SO_BINDTODEVICE, dev.encode())


if case == "udp4":
    dev, dst, dport = args[0], args[1], int(args[2])
    sport = int(args[3]) if len(args) > 3 else 0
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    bind_dev(s, dev)
    if sport:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", sport))
    try:
        n = s.sendto(b"EGRESS-PROBE-UDP4", (dst, dport))
        finish({"ok": True, "sent": n})
    except OSError as e:
        finish({"ok": False, "errno": e.errno, "err": str(e)})

elif case == "udp6":
    dev, dst, dport = args[0], args[1], int(args[2])
    sport = int(args[3]) if len(args) > 3 else 0
    s = socket.socket(socket.AF_INET6, socket.SOCK_DGRAM)
    bind_dev(s, dev)
    if sport:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("::", sport))
    try:
        n = s.sendto(b"EGRESS-PROBE-UDP6", (dst, dport, 0, socket.if_nametoindex(dev)))
        finish({"ok": True, "sent": n})
    except OSError as e:
        finish({"ok": False, "errno": e.errno, "err": str(e)})

elif case in ("tcp4", "tcp6"):
    dev, dst, dport = args[0], args[1], int(args[2])
    fam = socket.AF_INET if case == "tcp4" else socket.AF_INET6
    s = socket.socket(fam, socket.SOCK_STREAM)
    s.settimeout(1.5)
    bind_dev(s, dev)
    target = (dst, dport) if fam == socket.AF_INET else (dst, dport, 0, socket.if_nametoindex(dev))
    try:
        s.connect(target)
        s.settimeout(1.0)
        try:
            data = s.recv(64)
        except OSError:
            data = b""
        finish({"ok": True, "connected": True, "banner": data.decode("utf-8", "replace")})
    except OSError as e:
        finish({"ok": True, "connected": False, "errno": e.errno, "err": str(e)})
    finally:
        s.close()

elif case == "icmp6":
    dev, dst, typ, hop = args[0], args[1], int(args[2]), int(args[3])
    s = socket.socket(socket.AF_INET6, socket.SOCK_RAW, socket.IPPROTO_ICMPV6)
    bind_dev(s, dev)
    s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_UNICAST_HOPS, hop)
    # type, code=0, checksum=0 (kernel fills), reserved, target address
    target = socket.inet_pton(socket.AF_INET6, dst)
    if typ in (135, 136):
        payload = struct.pack("!BBHI", typ, 0, 0, 0) + target
    else:
        payload = struct.pack("!BBHI", typ, 0, 0, 0)
    try:
        n = s.sendto(payload, (dst, 0, 0, socket.if_nametoindex(dev)))
        finish({"ok": True, "sent": n})
    except OSError as e:
        finish({"ok": False, "errno": e.errno, "err": str(e)})

else:
    finish({"ok": False, "err": "unknown case"})
