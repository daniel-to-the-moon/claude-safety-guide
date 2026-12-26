#!/usr/bin/env python3
"""Minimal TCP client used on the peer side (e.g. SSH-path simulation)."""
import json
import socket
import sys

res_file, host, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
fam = socket.AF_INET6 if ":" in host else socket.AF_INET
s = socket.socket(fam, socket.SOCK_STREAM)
s.settimeout(1.5)
out = {"host": host, "port": port}
try:
    s.connect((host, port) if fam == socket.AF_INET else (host, port, 0, 0))
    s.settimeout(1.0)
    try:
        data = s.recv(128)
    except OSError:
        data = b""
    out.update({"connected": True, "banner": data.decode("utf-8", "replace")})
except OSError as e:
    out.update({"connected": False, "errno": e.errno, "err": str(e)})
finally:
    s.close()
with open(res_file, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False)
