#!/usr/bin/env python3
"""Simulated SSH server inside the SUT namespace.

Listens on port 22 on the tunnel address (100.64.0.2) and the underlay address
(10.99.0.2). On accept it sends an SSH banner. Runs as an ordinary (unauthorized)
process, so its replies test the OUTPUT policy for source port 22.
"""
import socket
import threading
import time


def serve(addr, fam, log):
    s = socket.socket(fam, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((addr, 22))
    s.listen(8)
    while True:
        c, peer = s.accept()
        with open(log, "a", encoding="utf-8") as f:
            f.write("accept %s from %s\n" % (addr, peer[0]))
        try:
            c.sendall(b"SSH-2.0-egress-sim\r\n")
            time.sleep(0.2)
        except OSError:
            pass
        finally:
            c.close()


def main():
    log = "/tmp/egress-v2/sshd_sim.log"
    for addr, fam in (("100.64.0.2", socket.AF_INET), ("10.99.0.2", socket.AF_INET)):
        threading.Thread(target=serve, args=(addr, fam, log), daemon=True).start()
    while True:
        time.sleep(3600)


if __name__ == "__main__":
    main()
