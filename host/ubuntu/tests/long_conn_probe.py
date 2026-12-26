#!/usr/bin/env python3
"""Long-lived TCP connection used for the 'pre-existing underlay connection' test.

Connects through enp0s3 BEFORE the guard is loaded, then waits for the go-file,
then sends data on the same socket. If the guard is correct, the post-load data
must not reach the peer (no early conntrack accept).

Usage: long_conn_probe.py <state-file> <go-file> <dst> <dport>
"""
import json
import os
import socket
import struct
import sys
import time

state_file, go_file, dst, dport = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
SO_BINDTODEVICE = 25
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.settimeout(2.0)
s.setsockopt(socket.SOL_SOCKET, SO_BINDTODEVICE, b"enp0s3")
res = {"connected": False}
try:
    s.connect((dst, dport))
    res["connected"] = True
except OSError as e:
    res["err"] = str(e)
with open(state_file, "w", encoding="utf-8") as f:
    json.dump(res, f)
if res["connected"]:
    deadline = time.time() + 30
    while not os.path.exists(go_file) and time.time() < deadline:
        time.sleep(0.05)
    try:
        s.sendall(b"AFTER-LOAD-MARKER\n")
        res["sent_after_load"] = True
    except OSError as e:
        res["sent_after_load"] = False
        res["send_err"] = str(e)
    time.sleep(0.3)
    try:
        # Send RST instead of FIN so no retransmission lingers into later tests.
        s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        s.close()
    except OSError:
        pass
with open(state_file + ".final", "w", encoding="utf-8") as f:
    json.dump(res, f)
