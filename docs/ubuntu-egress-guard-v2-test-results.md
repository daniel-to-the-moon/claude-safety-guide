# Ubuntu VM Egress Guard v2 — Isolated Acceptance Test Results

Date: 2026-12-27. Target: the Windows-hosted VirtualBox VM `Ubuntu 24.04 LTS` (Ubuntu 24.04.5 LTS, kernel 7.0.0-56-generic, nftables 1.0.9, systemd 255).

Status: **isolated evidence only. No rules were loaded into the live VM namespace; live deployment remains unauthorized.**

## Method

- Harness: `host/ubuntu/tests/run_tests.py` plus `peer.py`, `probe.py`, `sshd_sim.py`, `tcpclient.py`, `long_conn_probe.py`.
- Topology: two disposable network namespaces. `eg-sut` contains veth ends renamed `enp0s3` and `tailscale0` plus `lo`; `eg-peer` holds the far ends (`peer-ul`, `peer-ts`) and runs a packet sniffer (AF_PACKET) and TCP servers on both sides.
- Addresses: underlay `10.99.0.2/24` / `fd00:99::2/64`, tunnel `100.64.0.2/24` / `fd00:64::2/64`. Static neighbors avoid kernel ARP/ND noise.
- The harness enters namespaces with `nsenter --net=...` (network namespace only, mount namespace unchanged) so `/sys/fs/cgroup` stays visible for `socket cgroupv2` path resolution.
- Every rule carries a `guard:*` comment and an anonymous counter. For each case the ruleset is reloaded to zero the counters, then the harness waits until counters stop moving before taking the baseline. Pass/fail requires the specific guard counter delta **and** peer-side capture evidence (for negatives: no packet on the peer; for positives: packet observed at the peer).
- Authorized-cgroup cases substitute the production cgroup path `system.slice/tailscaled.service` with the transient `system.slice/egress-test.scope` (created only for the run, removed afterwards) so the probe process can be placed in an exact cgroup without touching the running `tailscaled.service` cgroup. The unmodified production file is loaded and reloaded separately (case 25), and its cgroup path is checked read-only against the live daemon (case 27).
- The harness runs as root over SSH, deletes its two namespaces and transient cgroup directories on exit, and never calls `nft` in the host namespace.

## Results

27/27 passed.

Passed 27/27

| # | Test | Result | Observed |
|---|---|---|---|
| 1 | pre-existing-underlay-connection-cut | PASS | pre_connected=True sent_after_load=True data_seen=False drop_counter=4 |
| 2 | loopback-allowed | PASS | probe={'case': 'udp4', 'args': ['lo', '127.0.0.1', '9001'], 'ok': True, 'sent': 17} delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 2} |
| 3 | tunnel-tcp4-ordinary-app | PASS | connected=True banner='PONG\n' peer_accept=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 5, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 4 | tunnel-udp4-ordinary-app | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 1, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 5 | tunnel-udp6-ordinary-app | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 2, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 6 | tunnel-tcp6-ordinary-app | PASS | connected=True banner='PONG\n' peer_accept=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 5, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 7 | underlay-unauth-tcp4-dropped | PASS | connected=False peer_seen=False delta={'guard:drop-everything-else': 2, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 8 | underlay-unauth-udp4-dropped | PASS | peer_seen=False delta={'guard:drop-everything-else': 1, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 9 | underlay-unauth-udp6-dropped | PASS | peer_seen=False delta={'guard:drop-everything-else': 1, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 10 | underlay-authorized-cgroup-tcp4-allowed | PASS | connected=True banner='PONG\n' peer_accept=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 5, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 11 | underlay-authorized-cgroup-udp4-allowed | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 1, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 12 | underlay-authorized-cgroup-udp6-allowed | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 1, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 1, 'guard:allow-loopback': 0} |
| 13 | underlay-other-cgroup-denied | PASS | connected=False peer_seen=False delta={'guard:drop-everything-else': 2, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 14 | dns-sim-tunnel-allowed | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 1, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 15 | dns-sim-underlay-dropped | PASS | peer_seen=False delta={'guard:drop-everything-else': 1, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 16 | ssh-sim-reply-tailscale0-allowed | PASS | connected=True banner='SSH-2.0-egress-sim\r\n' delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 3, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 17 | ssh-sim-reply-underlay-dropped | PASS | connected=False syn_seen=False delta={'guard:drop-everything-else': 3, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 1, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 18 | dhcpv4-68-to-67-allowed | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 19 | dhcpv4-other-tuples-dropped | PASS | peer_seen=False delta={'guard:drop-everything-else': 2, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 20 | ipv6-nd-neighbor-solicit-allowed | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 1, 'guard:allow-loopback': 0} |
| 21 | ipv6-nd-router-solicit-allowed | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 1, 'guard:allow-loopback': 0} |
| 22 | ipv6-nd-neighbor-advert-allowed | PASS | sent=True peer_seen=True delta={'guard:drop-everything-else': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 1, 'guard:allow-loopback': 0} |
| 23 | ipv6-icmp-echo-underlay-dropped | PASS | peer_seen=False delta={'guard:drop-everything-else': 1, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 24 | ipv6-nd-bad-hoplimit-dropped | PASS | peer_seen=False delta={'guard:drop-everything-else': 1, 'guard:allow-tailscaled-underlay': 0, 'guard:allow-tunnel': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-loopback': 0} |
| 25 | production-ruleset-first-load-and-repeat-load | PASS | rc1=0 rc2=0 identical=True chains=1 guard_rules=6 |
| 26 | rollback-removes-only-guard-table | PASS | rb_rc=0 guard_gone=True tables='table inet eg_unrelated' unrelated_same=True |
| 27 | production-rule-cgroup-path-matches-live-tailscaled | PASS | tailscaled_pid=3864 cgroup='0::/system.slice/tailscaled.service' rule_contains=True |

## Key evidence notes

- **Pre-existing connection cut (case 1).** A TCP connection through `enp0s3` was established before the guard was loaded. After load, the marker sent on that socket never reached the peer (`data_seen=False`) while the drop counter increased. This confirms the absence of an early `ct state established,accept` bypass.
- **Authorized cgroup TCP/UDP (cases 10-12).** TCP handshake/data packets and UDP datagrams from the test cgroup were accepted on `enp0s3` and observed at the peer; `guard:allow-tailscaled-underlay` increased by the expected packet counts. IPv6 UDP from the same cgroup was also accepted, as the rule is family-agnostic.
- **Unauthorized processes (cases 7-9, 13).** Ordinary-cgroup TCP/UDP over IPv4 and IPv6, and a sibling test cgroup, were dropped with peer capture showing nothing.
- **SSH simulation (cases 16-17).** A TCP server on port 22 in `eg-sut` replied over `tailscale0` successfully (banner received). The same server on the underlay address could not complete a handshake from the peer: the SYN-ACK packets were dropped (drop counter +3), so no SSH over `enp0s3` is preserved.
- **DHCP (cases 18-19).** Only UDP 68 to 67 was accepted; 69 to 67 and 68 to 68 were dropped.
- **IPv6 ND (cases 20-24).** RS/NS/NA with hop limit 255 were accepted; echo request and NS with hop limit 64 were dropped.
- **Reload and rollback (cases 25-26).** Loading the unmodified production ruleset twice produced identical listings (1 chain, 6 guard rules, no duplicates). Deleting `inet egress_guard` removed only the guard table; a pre-existing unrelated table and its rule were unchanged.

## Limitations

- Namespace simulation, not the live VM: real `enp0s3`/`tailscale0`, Tailscale daemon traffic, systemd-resolved DNS, NetworkManager DHCP renewal and real SSH sessions were not exercised under the guard.
- The live cgroup path is validated read-only; traffic cases used the substituted test scope as described above.
- A kernel-generated IPv6 packet added one to `guard:allow-ipv6-nd` during case 12; assertions still rely on the targeted counter and peer capture. Rules are reloaded per case to keep deltas attributable.
- Timed rollback (systemd timer) and boot ordering were not tested.
- No live rules, DNS, routes, systemd units, Tailscale settings or AWS Exit Node settings were changed.
