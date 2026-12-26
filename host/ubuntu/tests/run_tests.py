#!/usr/bin/env python3
"""Isolated acceptance test runner for egress_guard v2.

Must be run as root on the target Ubuntu VM. It only touches disposable
network namespaces (eg-sut / eg-peer) and one transient systemd scope used to
place a probe process into a known cgroup. It never loads rules into the host
namespace and never modifies Tailscale, DNS, routes, or NetworkManager.

Outputs:
  /tmp/egress-v2/results.json
  /tmp/egress-v2/results.md
"""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

WORK = "/tmp/egress-v2"
BASE = os.path.dirname(os.path.abspath(__file__))
SRC_ROOT = os.path.dirname(BASE)  # .../v2
PROD_RULES = os.path.join(SRC_ROOT, "egress-guard.v2.nft")
if not os.path.exists(PROD_RULES):
    PROD_RULES = os.path.join(SRC_ROOT, "egress-guard.nft")
ALLOW_SCRIPT = os.path.join(SRC_ROOT, "allow-tailscaled.v2")
if not os.path.exists(ALLOW_SCRIPT):
    ALLOW_SCRIPT = os.path.join(SRC_ROOT, "allow-tailscaled")
TEST_RULES = os.path.join(WORK, "egress-guard.test.nft")
TEST_ALLOW = os.path.join(WORK, "allow-tailscaled.test")
PEER_LOG = os.path.join(WORK, "peer.log")
PROBE_OUT = os.path.join(WORK, "probe.json")
RESULTS_JSON = os.path.join(WORK, "results.json")
RESULTS_MD = os.path.join(WORK, "results.md")

NS_S, NS_P = "eg-sut", "eg-peer"
CGROUP_PROD = "system.slice/tailscaled.service"
CGROUP_TEST = "system.slice/egress-test.scope"
CGROUP_OTHER = "system.slice/egress-other.scope"

PEER_PID = None
SSHD_PID = None
RESULTS = []


def sh(cmd, check=False, timeout=30, input_text=None):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=input_text)
    if check and p.returncode != 0:
        raise RuntimeError("cmd failed: %s\n%s\n%s" % (" ".join(cmd), p.stdout, p.stderr))
    return p


def ns_sh(ns, args, **kw):
    # nsenter only switches the network namespace (mount ns stays host's), so
    # /sys/fs/cgroup remains visible for socket cgroupv2 rule loading/matching.
    return sh(["nsenter", "--net=/run/netns/" + ns, "--"] + args, **kw)


# ---------------------------------------------------------------- nft helpers
def counters():
    p = ns_sh(NS_S, ["nft", "-j", "list", "table", "inet", "egress_guard"])
    if p.returncode != 0:
        return {}
    d = json.loads(p.stdout)
    res = {}
    for obj in d.get("nftables", []):
        if "rule" not in obj:
            continue
        r = obj["rule"]
        c = r.get("comment")
        for e in r.get("expr", []):
            if "counter" in e:
                res[c] = e["counter"]["packets"]
    return res


def cdelta(before, after):
    keys = set(before) | set(after)
    return {k: after.get(k, 0) - before.get(k, 0) for k in keys}


def load_rules(path):
    p = ns_sh(NS_S, ["nft", "-f", path])
    return p


def rollback_guard():
    ns_sh(NS_S, ["nft", "delete", "table", "inet", "egress_guard"])


def fill_chain(script=None):
    """Install the tailscaled cgroup exception into underlay_tailscaled.

    Mirrors allow-tailscaled.v2: the main ruleset no longer carries the
    cgroup path so it can load before the service cgroup exists.
    """
    p = ns_sh(NS_S, ["sh", script or TEST_ALLOW])
    if p.returncode != 0:
        raise RuntimeError("allow-tailscaled fill failed: " + p.stderr)
    return p


# ---------------------------------------------------------------- peer helpers
def peer_mark():
    try:
        return os.path.getsize(PEER_LOG)
    except OSError:
        return 0


def peer_since(pos):
    try:
        with open(PEER_LOG, encoding="utf-8") as f:
            f.seek(pos)
            lines = f.read().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def wait_peer_ready():
    deadline = time.time() + 10
    while time.time() < deadline:
        if any(r.get("kind") == "peer_ready" for r in peer_since(0)):
            return True
        time.sleep(0.1)
    return False


# ---------------------------------------------------------------- probe helper
def probe(case, *args, cgroup=None, timeout=20):
    if os.path.exists(PROBE_OUT):
        os.remove(PROBE_OUT)
    inner = ["nsenter", "--net=/run/netns/" + NS_S, "--", "python3", os.path.join(WORK, "probe.py"),
             PROBE_OUT, case] + [str(a) for a in args]
    if cgroup:
        # Place the probe process into the requested cgroup before it creates
        # any socket, so socket cgroupv2 matching sees that exact cgroup.
        script = 'echo $$ > /sys/fs/cgroup/%s/cgroup.procs && exec "$@"' % cgroup
        cmd = ["sh", "-c", script, "sh"] + inner
    else:
        cmd = inner
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "err": "probe timeout"}
    if os.path.exists(PROBE_OUT):
        with open(PROBE_OUT, encoding="utf-8") as f:
            return json.load(f)
    return {"ok": False, "err": "no result file", "stdout": p.stdout, "stderr": p.stderr}


# ---------------------------------------------------------------- setup
def setup():
    for ns in (NS_S, NS_P):
        sh(["ip", "netns", "del", ns])
    # Transient cgroup directories used to prove socket cgroupv2 matching.
    # They exist only for the duration of the test run and are removed in cleanup().
    for cg in (CGROUP_TEST, CGROUP_OTHER):
        os.makedirs("/sys/fs/cgroup/" + cg, exist_ok=True)
    sh(["ip", "netns", "add", NS_P], check=True)
    sh(["ip", "netns", "add", NS_S], check=True)
    sh(["ip", "link", "add", "eg-ul", "type", "veth", "peer", "name", "eg-ul-p"], check=True)
    sh(["ip", "link", "add", "eg-ts", "type", "veth", "peer", "name", "eg-ts-p"], check=True)
    sh(["ip", "link", "set", "eg-ul", "netns", NS_S], check=True)
    sh(["ip", "link", "set", "eg-ul-p", "netns", NS_P], check=True)
    sh(["ip", "link", "set", "eg-ts", "netns", NS_S], check=True)
    sh(["ip", "link", "set", "eg-ts-p", "netns", NS_P], check=True)
    sh(["ip", "-n", NS_S, "link", "set", "eg-ul", "name", "enp0s3"], check=True)
    sh(["ip", "-n", NS_S, "link", "set", "eg-ts", "name", "tailscale0"], check=True)
    sh(["ip", "-n", NS_P, "link", "set", "eg-ul-p", "name", "peer-ul"], check=True)
    sh(["ip", "-n", NS_P, "link", "set", "eg-ts-p", "name", "peer-ts"], check=True)
    for dev in ("enp0s3", "tailscale0", "lo"):
        sh(["ip", "-n", NS_S, "link", "set", dev, "up"], check=True)
    for dev in ("peer-ul", "peer-ts", "lo"):
        sh(["ip", "-n", NS_P, "link", "set", dev, "up"], check=True)
    sh(["ip", "-n", NS_S, "addr", "add", "10.99.0.2/24", "dev", "enp0s3"], check=True)
    sh(["ip", "-n", NS_S, "addr", "add", "100.64.0.2/24", "dev", "tailscale0"], check=True)
    sh(["ip", "-n", NS_P, "addr", "add", "10.99.0.1/24", "dev", "peer-ul"], check=True)
    sh(["ip", "-n", NS_P, "addr", "add", "100.64.0.1/24", "dev", "peer-ts"], check=True)
    sh(["ip", "-n", NS_S, "addr", "add", "fd00:99::2/64", "dev", "enp0s3", "nodad"], check=True)
    sh(["ip", "-n", NS_S, "addr", "add", "fd00:64::2/64", "dev", "tailscale0", "nodad"], check=True)
    sh(["ip", "-n", NS_P, "addr", "add", "fd00:99::1/64", "dev", "peer-ul", "nodad"], check=True)
    sh(["ip", "-n", NS_P, "addr", "add", "fd00:64::1/64", "dev", "peer-ts", "nodad"], check=True)
    sh(["ip", "-n", NS_S, "route", "add", "default", "via", "10.99.0.1", "dev", "enp0s3"], check=True)
    sh(["ip", "-n", NS_S, "-6", "route", "add", "default", "via", "fd00:99::1", "dev", "enp0s3"], check=True)
    # Static neighbors: avoid kernel-generated ARP/NS noise in packet evidence.
    mac_ul = re.search(r"link/ether ([0-9a-f:]+)", sh(["ip", "-n", NS_P, "link", "show", "peer-ul"]).stdout).group(1)
    mac_ts = re.search(r"link/ether ([0-9a-f:]+)", sh(["ip", "-n", NS_P, "link", "show", "peer-ts"]).stdout).group(1)
    sh(["ip", "-n", NS_S, "neigh", "replace", "10.99.0.1", "lladdr", mac_ul, "dev", "enp0s3"], check=True)
    sh(["ip", "-n", NS_S, "neigh", "replace", "100.64.0.1", "lladdr", mac_ts, "dev", "tailscale0"], check=True)
    sh(["ip", "-n", NS_S, "neigh", "replace", "fd00:99::1", "lladdr", mac_ul, "dev", "enp0s3"], check=True)
    sh(["ip", "-n", NS_S, "neigh", "replace", "fd00:64::1", "lladdr", mac_ts, "dev", "tailscale0"], check=True)


def start_daemons():
    global PEER_PID, SSHD_PID
    with open(PEER_LOG, "w", encoding="utf-8"):
        pass
    PEER_PID = subprocess.Popen(["nsenter", "--net=/run/netns/" + NS_P, "--", "python3", os.path.join(WORK, "peer.py"),
                                 PEER_LOG, "peer-ul", "peer-ts"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not wait_peer_ready():
        raise RuntimeError("peer daemon did not become ready")
    SSHD_PID = subprocess.Popen(["nsenter", "--net=/run/netns/" + NS_S, "--", "python3", os.path.join(WORK, "sshd_sim.py")],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)


def cleanup():
    for p in (PEER_PID, SSHD_PID):
        if p and p.poll() is None:
            p.terminate()
    for ns in (NS_S, NS_P):
        sh(["ip", "netns", "del", ns])
    for cg in (CGROUP_TEST, CGROUP_OTHER):
        try:
            os.rmdir("/sys/fs/cgroup/" + cg)
        except OSError:
            pass


# ---------------------------------------------------------------- test helpers
def fresh():
    """Reload the test ruleset so every case starts with zeroed counters.

    After reload, wait until the counters stop moving so packets still in
    flight from the previous case (e.g. TCP teardown) do not pollute the
    next case's evidence.
    """
    rollback_guard()
    p = load_rules(TEST_RULES)
    if p.returncode != 0:
        raise RuntimeError("test ruleset reload failed: " + p.stderr)
    fill_chain()
    last = None
    stable = 0
    deadline = time.time() + 4.0
    while time.time() < deadline:
        time.sleep(0.2)
        cur = counters()
        stable = stable + 1 if cur == last else 0
        if stable >= 3:
            break
        last = cur


def record(name, passed, expected, observed, evidence):
    RESULTS.append({"name": name, "pass": bool(passed), "expected": expected,
                    "observed": observed, "evidence": evidence})
    print("[%s] %s | %s" % ("PASS" if passed else "FAIL", name, observed))


def run_matrix():
    # ---- T0: pre-existing underlay connection must not survive guard load
    rollback_guard()
    state = os.path.join(WORK, "longconn.state")
    go = os.path.join(WORK, "longconn.go")
    for f in (state, state + ".final", go):
        if os.path.exists(f):
            os.remove(f)
    mark = peer_mark()
    lp = subprocess.Popen(["nsenter", "--net=/run/netns/" + NS_S, "--", "python3", os.path.join(WORK, "long_conn_probe.py"),
                           state, go, "10.99.0.1", "9002"])
    deadline = time.time() + 5
    while time.time() < deadline and not os.path.exists(state):
        time.sleep(0.05)
    pre = json.load(open(state)) if os.path.exists(state) else {}
    lp_load = load_rules(TEST_RULES)
    if lp_load.returncode != 0:
        raise RuntimeError("test ruleset load failed: " + lp_load.stderr)
    fill_chain()
    with open(go, "w", encoding="utf-8") as f:
        f.write("go")
    lp.wait(timeout=15)
    time.sleep(0.3)
    fin = json.load(open(state + ".final")) if os.path.exists(state + ".final") else {}
    pkts = peer_since(mark)
    data_after = [r for r in pkts if r.get("kind") == "tcp_data" and "AFTER-LOAD-MARKER" in r.get("data", "")]
    drop_after = counters().get("guard:drop-everything-else", 0)
    ok = pre.get("connected") is True and fin.get("connected") is True and not data_after and drop_after >= 1
    record("pre-existing-underlay-connection-cut",
           ok,
           "connected before load; marker sent after load is dropped (no tcp_data, drop counter >= 1)",
           "pre_connected=%s sent_after_load=%s data_seen=%s drop_counter=%s" % (
               pre.get("connected"), fin.get("sent_after_load"), bool(data_after), drop_after),
           {"peer": [r for r in pkts if r.get("kind") in ("tcp_accept", "tcp_data")],
            "final": fin})

    # ---- T1 loopback
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp4", "lo", "127.0.0.1", 9001)
    a = counters(); d = cdelta(b, a)
    ok = r.get("ok") and d.get("guard:allow-loopback", 0) >= 1 and d.get("guard:drop-everything-else", 0) == 0
    record("loopback-allowed", ok, "allow-loopback +1, drop +0", "probe=%s delta=%s" % (r, d), {})

    # ---- T2 tunnel tcp4
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("tcp4", "tailscale0", "100.64.0.1", 9002)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "tcp_accept" and p.get("addr") == "100.64.0.1" for p in pkts)
    ok = r.get("connected") is True and r.get("banner", "").startswith("PONG") and seen and d.get("guard:allow-tunnel", 0) >= 1
    record("tunnel-tcp4-ordinary-app", ok, "TCP connected via tailscale0, peer accepted, allow-tunnel +1",
           "connected=%s banner=%r peer_accept=%s delta=%s" % (r.get("connected"), r.get("banner"), seen, d), {})

    # ---- T3 tunnel udp4
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp4", "tailscale0", "100.64.0.1", 9001)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ts" and p.get("dport") == 9001 and p.get("proto") == 17 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-tunnel", 0) >= 1
    record("tunnel-udp4-ordinary-app", ok, "UDP datagram on peer-ts:9001, allow-tunnel +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T4 tunnel udp6
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp6", "tailscale0", "fd00:64::1", 9001)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ts" and p.get("dport") == 9001 and p.get("ipver") == 6 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-tunnel", 0) >= 1
    record("tunnel-udp6-ordinary-app", ok, "UDPv6 datagram on peer-ts:9001, allow-tunnel +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T5 tunnel tcp6
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("tcp6", "tailscale0", "fd00:64::1", 9002)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "tcp_accept" and p.get("addr") == "fd00:64::1" for p in pkts)
    ok = r.get("connected") is True and seen and d.get("guard:allow-tunnel", 0) >= 1
    record("tunnel-tcp6-ordinary-app", ok, "TCPv6 connected via tailscale0, peer accepted, allow-tunnel +1",
           "connected=%s banner=%r peer_accept=%s delta=%s" % (r.get("connected"), r.get("banner"), seen, d), {})

    # ---- T6 underlay unauthorized tcp4
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("tcp4", "enp0s3", "10.99.0.1", 9002)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "tcp_accept" or (p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 9002) for p in pkts)
    ok = r.get("connected") is False and not seen and d.get("guard:drop-everything-else", 0) >= 1
    record("underlay-unauth-tcp4-dropped", ok, "not connected, no peer packet, drop +1",
           "connected=%s peer_seen=%s delta=%s" % (r.get("connected"), seen, d), {})

    # ---- T7 underlay unauthorized udp4
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp4", "enp0s3", "10.99.0.1", 9001)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 9001 for p in pkts)
    ok = not seen and d.get("guard:drop-everything-else", 0) >= 1
    record("underlay-unauth-udp4-dropped", ok, "no peer packet, drop +1",
           "peer_seen=%s delta=%s" % (seen, d), {})

    # ---- T8 underlay unauthorized udp6
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp6", "enp0s3", "fd00:99::1", 9001)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 9001 for p in pkts)
    ok = not seen and d.get("guard:drop-everything-else", 0) >= 1
    record("underlay-unauth-udp6-dropped", ok, "no peer packet, drop +1",
           "peer_seen=%s delta=%s" % (seen, d), {})

    # ---- T9 authorized cgroup tcp4
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("tcp4", "enp0s3", "10.99.0.1", 9002, cgroup=CGROUP_TEST)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "tcp_accept" and p.get("addr") == "10.99.0.1" for p in pkts)
    ok = r.get("connected") is True and seen and d.get("guard:allow-tailscaled-underlay", 0) >= 1
    record("underlay-authorized-cgroup-tcp4-allowed", ok,
           "test scope cgroup TCP connected via enp0s3, peer accepted, allow-tailscaled-underlay +1",
           "connected=%s banner=%r peer_accept=%s delta=%s" % (r.get("connected"), r.get("banner"), seen, d), {})

    # ---- T10 authorized cgroup udp4
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp4", "enp0s3", "10.99.0.1", 9001, cgroup=CGROUP_TEST)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 9001 and p.get("proto") == 17 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-tailscaled-underlay", 0) >= 1
    record("underlay-authorized-cgroup-udp4-allowed", ok,
           "test scope cgroup UDP reached peer-ul:9001, allow-tailscaled-underlay +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T11 authorized cgroup udp6
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp6", "enp0s3", "fd00:99::1", 9001, cgroup=CGROUP_TEST)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 9001 and p.get("ipver") == 6 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-tailscaled-underlay", 0) >= 1
    record("underlay-authorized-cgroup-udp6-allowed", ok,
           "test scope cgroup UDPv6 reached peer-ul:9001, allow-tailscaled-underlay +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T12 sibling cgroup denied
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("tcp4", "enp0s3", "10.99.0.1", 9002, cgroup=CGROUP_OTHER)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "tcp_accept" or (p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 9002) for p in pkts)
    ok = r.get("connected") is False and not seen and d.get("guard:drop-everything-else", 0) >= 1 and d.get("guard:allow-tailscaled-underlay", 0) == 0
    record("underlay-other-cgroup-denied", ok, "unrelated cgroup not connected, no peer packet, drop +1, allow-tailscaled +0",
           "connected=%s peer_seen=%s delta=%s" % (r.get("connected"), seen, d), {})

    # ---- T13 DNS via tunnel
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp4", "tailscale0", "100.64.0.1", 53)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ts" and p.get("dport") == 53 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-tunnel", 0) >= 1
    record("dns-sim-tunnel-allowed", ok, "UDP/53 to simulated Tailscale resolver via tailscale0 allowed",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T14 DNS via underlay dropped
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp4", "enp0s3", "10.99.0.1", 53)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 53 for p in pkts)
    ok = not seen and d.get("guard:drop-everything-else", 0) >= 1
    record("dns-sim-underlay-dropped", ok, "UDP/53 via enp0s3 dropped, no peer packet, drop +1",
           "peer_seen=%s delta=%s" % (seen, d), {})

    # ---- T15 SSH reply via tunnel allowed
    fresh()
    b = counters(); mark = peer_mark()
    rf = os.path.join(WORK, "tcpclient.json")
    sh(["nsenter", "--net=/run/netns/" + NS_P, "--", "python3", os.path.join(WORK, "tcpclient.py"), rf, "100.64.0.2", "22"], timeout=10)
    r = json.load(open(rf)) if os.path.exists(rf) else {}
    a = counters(); d = cdelta(b, a)
    ok = r.get("connected") is True and r.get("banner", "").startswith("SSH-2.0") and d.get("guard:allow-tunnel", 0) >= 1
    record("ssh-sim-reply-tailscale0-allowed", ok, "SSH server reply (sport 22) via tailscale0 reaches peer, allow-tunnel +1",
           "connected=%s banner=%r delta=%s" % (r.get("connected"), r.get("banner"), d), {})

    # ---- T16 SSH reply via underlay dropped
    fresh()
    b = counters(); mark = peer_mark()
    if os.path.exists(rf):
        os.remove(rf)
    sh(["nsenter", "--net=/run/netns/" + NS_P, "--", "python3", os.path.join(WORK, "tcpclient.py"), rf, "10.99.0.2", "22"], timeout=10)
    r = json.load(open(rf)) if os.path.exists(rf) else {}
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    syn = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") == 22 for p in pkts)
    ok = r.get("connected") is False and d.get("guard:drop-everything-else", 0) >= 1
    record("ssh-sim-reply-underlay-dropped", ok, "peer SYN reaches sut but SYN-ACK via enp0s3 is dropped; client cannot connect; drop +1",
           "connected=%s syn_seen=%s delta=%s" % (r.get("connected"), syn, d), {})

    # ---- T17 DHCP allowed
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("udp4", "enp0s3", "10.99.0.1", 67, 68)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("sport") == 68 and p.get("dport") == 67 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-dhcpv4", 0) >= 1
    record("dhcpv4-68-to-67-allowed", ok, "UDP 68->67 on enp0s3 reaches peer, allow-dhcpv4 +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T18 DHCP wrong tuples dropped
    fresh()
    b = counters(); mark = peer_mark()
    r1 = probe("udp4", "enp0s3", "10.99.0.1", 67, 69)
    r2 = probe("udp4", "enp0s3", "10.99.0.1", 68, 68)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("dport") in (67, 68) for p in pkts)
    ok = not seen and d.get("guard:allow-dhcpv4", 0) == 0 and d.get("guard:drop-everything-else", 0) >= 2
    record("dhcpv4-other-tuples-dropped", ok, "sport 69->67 and 68->68 dropped, allow-dhcpv4 +0, drop +2",
           "peer_seen=%s delta=%s" % (seen, d), {})

    # ---- T19 ND NS allowed
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("icmp6", "enp0s3", "fd00:99::1", 135, 255)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("icmp6type") == 135 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-ipv6-nd", 0) >= 1
    record("ipv6-nd-neighbor-solicit-allowed", ok, "ICMPv6 NS (135, hop limit 255) on enp0s3 reaches peer, allow-ipv6-nd +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T20 ND RS allowed
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("icmp6", "enp0s3", "fd00:99::1", 133, 255)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("icmp6type") == 133 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-ipv6-nd", 0) >= 1
    record("ipv6-nd-router-solicit-allowed", ok, "ICMPv6 RS (133, hop limit 255) on enp0s3 reaches peer, allow-ipv6-nd +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T21 ND NA allowed
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("icmp6", "enp0s3", "fd00:99::1", 136, 255)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("icmp6type") == 136 for p in pkts)
    ok = r.get("ok") and seen and d.get("guard:allow-ipv6-nd", 0) >= 1
    record("ipv6-nd-neighbor-advert-allowed", ok, "ICMPv6 NA (136, hop limit 255) on enp0s3 reaches peer, allow-ipv6-nd +1",
           "sent=%s peer_seen=%s delta=%s" % (r.get("ok"), seen, d), {})

    # ---- T22 ICMPv6 echo dropped
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("icmp6", "enp0s3", "fd00:99::1", 128, 255)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("icmp6type") == 128 for p in pkts)
    ok = not seen and d.get("guard:drop-everything-else", 0) >= 1 and d.get("guard:allow-ipv6-nd", 0) == 0
    record("ipv6-icmp-echo-underlay-dropped", ok, "ICMPv6 echo request (128) via enp0s3 dropped, no peer packet, drop +1",
           "peer_seen=%s delta=%s" % (seen, d), {})

    # ---- T23 ND with bad hop limit dropped
    fresh()
    b = counters(); mark = peer_mark()
    r = probe("icmp6", "enp0s3", "fd00:99::1", 135, 64)
    a = counters(); d = cdelta(b, a); pkts = peer_since(mark)
    seen = any(p.get("kind") == "pkt" and p.get("if") == "peer-ul" and p.get("icmp6type") == 135 for p in pkts)
    ok = not seen and d.get("guard:drop-everything-else", 0) >= 1 and d.get("guard:allow-ipv6-nd", 0) == 0
    record("ipv6-nd-bad-hoplimit-dropped", ok, "NS with hop limit 64 dropped, no peer packet, drop +1",
           "peer_seen=%s delta=%s" % (seen, d), {})


def run_reload_and_rollback():
    rollback_guard()
    ns_sh(NS_S, ["nft", "delete", "table", "inet", "eg_unrelated"])
    ns_sh(NS_S, ["nft", "add", "table", "inet", "eg_unrelated"], check=True)
    ns_sh(NS_S, ["nft", "add", "chain", "inet", "eg_unrelated", "c"], check=True)
    ns_sh(NS_S, ["nft", "add", "rule", "inet", "eg_unrelated", "c", "counter", "accept"], check=True)
    unrelated_before = ns_sh(NS_S, ["nft", "list", "table", "inet", "eg_unrelated"]).stdout

    p1 = load_rules(PROD_RULES)
    out1 = ns_sh(NS_S, ["nft", "list", "table", "inet", "egress_guard"]).stdout
    p2 = load_rules(PROD_RULES)
    out2 = ns_sh(NS_S, ["nft", "list", "table", "inet", "egress_guard"]).stdout
    rules_lines = [l for l in out2.splitlines() if "guard:" in l]
    chains = len(re.findall(r"^\s*chain \w+ \{", out2, re.M))
    ok = (p1.returncode == 0 and p2.returncode == 0 and out1 == out2
          and len(rules_lines) == 6 and chains == 2 and "underlay_tailscaled" in out2)
    record("production-ruleset-first-load-and-repeat-load", ok,
           "first load rc=0, second load rc=0, identical listing, 2 chains, 6 guard rules, empty underlay_tailscaled chain",
           "rc1=%s rc2=%s identical=%s chains=%s guard_rules=%s" % (p1.returncode, p2.returncode, out1 == out2, chains, len(rules_lines)),
           {"load1_stderr": p1.stderr, "load2_stderr": p2.stderr})

    # allow-tailscaled fills the chain; a reload must empty it again (fail-closed until refill)
    fill_chain()
    out_filled = ns_sh(NS_S, ["nft", "list", "table", "inet", "egress_guard"]).stdout
    filled_once = out_filled.count("guard:allow-tailscaled-underlay") == 1
    p3 = load_rules(PROD_RULES)
    out_reload = ns_sh(NS_S, ["nft", "list", "table", "inet", "egress_guard"]).stdout
    emptied = "guard:allow-tailscaled-underlay" not in out_reload and "underlay_tailscaled" in out_reload
    ok = filled_once and p3.returncode == 0 and emptied
    record("allow-tailscaled-fill-and-reload-empties-chain", ok,
           "fill adds exactly one cgroup rule; reload rc=0 and leaves underlay_tailscaled empty again",
           "filled_once=%s reload_rc=%s chain_emptied=%s" % (filled_once, p3.returncode, emptied), {})

    # allow-tailscaled with a cgroup path that does not exist must fail atomically
    fill_chain()
    absent = os.path.join(WORK, "allow-tailscaled.absent")
    with open(ALLOW_SCRIPT, encoding="utf-8") as f:
        allow_text = f.read()
    with open(absent, "w", encoding="utf-8") as f:
        f.write(allow_text.replace(CGROUP_PROD, "system.slice/egress-absent.scope"))
    p4 = ns_sh(NS_S, ["sh", absent])
    out_after_fail = ns_sh(NS_S, ["nft", "list", "table", "inet", "egress_guard"]).stdout
    kept = out_after_fail.count("guard:allow-tailscaled-underlay") == 1
    ok = p4.returncode != 0 and "cgroupv2 path fails" in p4.stderr and kept
    record("allow-tailscaled-absent-cgroup-fails-atomically", ok,
           "absent cgroup path -> non-zero exit with cgroupv2 path error; existing chain rule unchanged",
           "rc=%s err_has_cgroupv2=%s existing_rule_kept=%s" % (p4.returncode, "cgroupv2 path fails" in p4.stderr, kept),
           {"stderr": p4.stderr.strip()})

    # rollback
    rb = ns_sh(NS_S, ["nft", "delete", "table", "inet", "egress_guard"])
    tables = ns_sh(NS_S, ["nft", "list", "tables"]).stdout
    unrelated_after = ns_sh(NS_S, ["nft", "list", "table", "inet", "eg_unrelated"]).stdout
    guard_gone = ns_sh(NS_S, ["nft", "list", "table", "inet", "egress_guard"]).returncode != 0
    ok = rb.returncode == 0 and guard_gone and "table inet eg_unrelated" in tables and "egress_guard" not in tables and unrelated_before == unrelated_after
    record("rollback-removes-only-guard-table", ok,
           "egress_guard removed, unrelated table unchanged, no other tables left in namespace",
           "rb_rc=%s guard_gone=%s tables=%r unrelated_same=%s" % (rb.returncode, guard_gone, tables.strip(), unrelated_before == unrelated_after), {})


def live_cgroup_check():
    # read-only check of the live tailscaled cgroup path (host namespace, no changes)
    p = sh(["pgrep", "-x", "tailscaled"])
    pid = p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
    cg = ""
    if pid:
        try:
            with open("/proc/%s/cgroup" % pid) as f:
                cg = f.read().strip()
        except OSError:
            pass
    with open(ALLOW_SCRIPT, encoding="utf-8") as f:
        allow_text = f.read()
    with open(PROD_RULES, encoding="utf-8") as f:
        rules_text = f.read()
    path = "/" + CGROUP_PROD
    ok = path in cg and ('"%s"' % CGROUP_PROD) in allow_text and "underlay_tailscaled" in rules_text
    record("production-cgroup-path-matches-live-tailscaled", ok,
           "live tailscaled cgroup == /system.slice/tailscaled.service, allow script uses same level-2 path, ruleset jumps to underlay_tailscaled",
           "tailscaled_pid=%s cgroup=%r allow_contains=%s ruleset_chain=%s" % (
               pid, cg, ('"%s"' % CGROUP_PROD) in allow_text, "underlay_tailscaled" in rules_text), {})


def write_results():
    passed = sum(1 for r in RESULTS if r["pass"])
    total = len(RESULTS)
    with open(RESULTS_JSON, "w", encoding="utf-8") as f:
        json.dump({"passed": passed, "total": total, "results": RESULTS}, f, ensure_ascii=False, indent=2)
    lines = ["# egress_guard v2 — isolated acceptance results", "",
             "Passed %d/%d" % (passed, total), "",
             "| # | Test | Result | Observed |", "|---|---|---|---|"]
    for i, r in enumerate(RESULTS, 1):
        lines.append("| %d | %s | %s | %s |" % (i, r["name"], "PASS" if r["pass"] else "FAIL", r["observed"].replace("|", "\\|")))
    with open(RESULTS_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n%d/%d passed" % (passed, total))


def main():
    if os.geteuid() != 0:
        print("must run as root", file=sys.stderr)
        return 1
    os.makedirs(WORK, exist_ok=True)
    for name in ("peer.py", "probe.py", "sshd_sim.py", "tcpclient.py", "long_conn_probe.py", "run_tests.py"):
        src, dst = os.path.join(BASE, name), os.path.join(WORK, name)
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copy2(src, dst)
    rules_dst = os.path.join(WORK, "egress-guard.nft")
    if os.path.abspath(PROD_RULES) != os.path.abspath(rules_dst):
        shutil.copy2(PROD_RULES, rules_dst)
    with open(PROD_RULES, encoding="utf-8") as f:
        prod = f.read()
    if CGROUP_PROD in prod:
        print("main ruleset must not contain the cgroup path (boot-safe dynamic chain)", file=sys.stderr)
        return 1
    with open(ALLOW_SCRIPT, encoding="utf-8") as f:
        allow = f.read()
    if allow.count(CGROUP_PROD) != 1:
        print("unexpected cgroup path occurrences in allow script", file=sys.stderr)
        return 1
    with open(TEST_RULES, "w", encoding="utf-8") as f:
        f.write(prod)
    with open(TEST_ALLOW, "w", encoding="utf-8") as f:
        f.write(allow.replace(CGROUP_PROD, CGROUP_TEST))
    try:
        setup()
        start_daemons()
        run_matrix()
        run_reload_and_rollback()
        live_cgroup_check()
    finally:
        write_results()
        cleanup()
    return 0


if __name__ == "__main__":
    sys.exit(main())
