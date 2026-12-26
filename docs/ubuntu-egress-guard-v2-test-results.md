# Ubuntu VM Egress Guard v2 — Isolated Acceptance Test Results

Date: 2026-12-27. Target: the Windows-hosted VirtualBox VM `Ubuntu 24.04 LTS` (Ubuntu 24.04.5 LTS, kernel 7.0.0-56-generic, nftables 1.0.9, systemd 255).

Status: **isolated evidence only. No rules were loaded into the live VM namespace; live deployment remains unauthorized.**

## Method

- Candidate under test: `host/ubuntu/egress-guard.v2.nft` plus `host/ubuntu/allow-tailscaled.v2` (dynamic `underlay_tailscaled` chain).
- Harness: `host/ubuntu/tests/run_tests.py` plus `peer.py`, `probe.py`, `sshd_sim.py`, `tcpclient.py`, `long_conn_probe.py`.
- Topology: two disposable network namespaces. `eg-sut` contains veth ends renamed `enp0s3` and `tailscale0` plus `lo`; `eg-peer` holds the far ends (`peer-ul`, `peer-ts`) and runs a packet sniffer (AF_PACKET) and TCP servers on both sides.
- Addresses: underlay `10.99.0.2/24` / `fd00:99::2/64`, tunnel `100.64.0.2/24` / `fd00:64::2/64`. Static neighbors avoid kernel ARP/ND noise.
- The harness enters namespaces with `nsenter --net=...` (network namespace only, mount namespace unchanged) so `/sys/fs/cgroup` stays visible for `socket cgroupv2` path resolution.
- Every rule carries a `guard:*` comment and an anonymous counter. For each case the ruleset is reloaded, the `underlay_tailscaled` chain is refilled (mirroring `allow-tailscaled.v2`), and the harness waits until counters stop moving before taking the baseline. Pass/fail requires the specific guard counter delta **and** peer-side capture evidence (for negatives: no packet on the peer; for positives: packet observed at the peer).
- Authorized-cgroup cases substitute the production cgroup path `system.slice/tailscaled.service` with the transient `system.slice/egress-test.scope` (created only for the run, removed afterwards) in the test copy of the allow script, so the probe process can be placed in an exact cgroup without touching the running `tailscaled.service` cgroup. The unmodified production files are loaded and reloaded separately (cases 25-27), and the production cgroup path is checked read-only against the live daemon (case 29).
- The harness runs as root over SSH, deletes its two namespaces and transient cgroup directories on exit, and never calls `nft` in the host namespace.

## Results

29/29 passed.

Passed 29/29

| # | Test | Result | Observed |
|---|---|---|---|
| 1 | pre-existing-underlay-connection-cut | PASS | pre_connected=True sent_after_load=True data_seen=False drop_counter=4 |
| 2 | loopback-allowed | PASS | probe={'case': 'udp4', 'args': ['lo', '127.0.0.1', '9001'], 'ok': True, 'sent': 17} delta={'guard:allow-loopback': 2, 'guard:jump-tailscaled-underlay': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 3 | tunnel-tcp4-ordinary-app | PASS | connected=True banner='PONG\n' peer_accept=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 5} |
| 4 | tunnel-udp4-ordinary-app | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 1} |
| 5 | tunnel-udp6-ordinary-app | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 2} |
| 6 | tunnel-tcp6-ordinary-app | PASS | connected=True banner='PONG\n' peer_accept=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 5} |
| 7 | underlay-unauth-tcp4-dropped | PASS | connected=False peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 2, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 2, 'guard:allow-tunnel': 0} |
| 8 | underlay-unauth-udp4-dropped | PASS | peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 1, 'guard:allow-tunnel': 0} |
| 9 | underlay-unauth-udp6-dropped | PASS | peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 1, 'guard:allow-tunnel': 0} |
| 10 | underlay-authorized-cgroup-tcp4-allowed | PASS | connected=True banner='PONG\n' peer_accept=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 5, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 5, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 11 | underlay-authorized-cgroup-udp4-allowed | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 1, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 12 | underlay-authorized-cgroup-udp6-allowed | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 2, 'guard:allow-ipv6-nd': 1, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 1, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 13 | underlay-other-cgroup-denied | PASS | connected=False peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 2, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 2, 'guard:allow-tunnel': 0} |
| 14 | dns-sim-tunnel-allowed | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 1} |
| 15 | dns-sim-underlay-dropped | PASS | peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 1, 'guard:allow-tunnel': 0} |
| 16 | ssh-sim-reply-tailscale0-allowed | PASS | connected=True banner='SSH-2.0-egress-sim\r\n' delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 0, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 3} |
| 17 | ssh-sim-reply-underlay-dropped | PASS | connected=False syn_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 3, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 3, 'guard:allow-tunnel': 0} |
| 18 | dhcpv4-68-to-67-allowed | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 1, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 19 | dhcpv4-other-tuples-dropped | PASS | peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 2, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 2, 'guard:allow-tunnel': 0} |
| 20 | ipv6-nd-neighbor-solicit-allowed | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 1, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 21 | ipv6-nd-router-solicit-allowed | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 1, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 22 | ipv6-nd-neighbor-advert-allowed | PASS | sent=True peer_seen=True delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 1, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 0, 'guard:allow-tunnel': 0} |
| 23 | ipv6-icmp-echo-underlay-dropped | PASS | peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 1, 'guard:allow-tunnel': 0} |
| 24 | ipv6-nd-bad-hoplimit-dropped | PASS | peer_seen=False delta={'guard:allow-loopback': 0, 'guard:jump-tailscaled-underlay': 1, 'guard:allow-ipv6-nd': 0, 'guard:allow-dhcpv4': 0, 'guard:allow-tailscaled-underlay': 0, 'guard:drop-everything-else': 1, 'guard:allow-tunnel': 0} |
| 25 | production-ruleset-first-load-and-repeat-load | PASS | rc1=0 rc2=0 identical=True chains=2 guard_rules=6 |
| 26 | allow-tailscaled-fill-and-reload-empties-chain | PASS | filled_once=True reload_rc=0 chain_emptied=True |
| 27 | allow-tailscaled-absent-cgroup-fails-atomically | PASS | rc=1 err_has_cgroupv2=True existing_rule_kept=True |
| 28 | rollback-removes-only-guard-table | PASS | rb_rc=0 guard_gone=True tables='table inet eg_unrelated' unrelated_same=True |
| 29 | production-cgroup-path-matches-live-tailscaled | PASS | tailscaled_pid=3864 cgroup='0::/system.slice/tailscaled.service' allow_contains=True ruleset_chain=True |

## Key evidence notes

- **Pre-existing connection cut (case 1).** A TCP connection through `enp0s3` was established before the guard was loaded. After load, the marker sent on that socket never reached the peer (`data_seen=False`) while the drop counter increased. This confirms the absence of an early `ct state established,accept` bypass.
- **Authorized cgroup TCP/UDP (cases 10-12).** TCP handshake/data packets and UDP datagrams from the test cgroup were accepted on `enp0s3` and observed at the peer; `guard:allow-tailscaled-underlay` increased by the expected packet counts, and `guard:jump-tailscaled-underlay` counted the packets entering the underlay branch. IPv6 UDP from the same cgroup was also accepted.
- **Unauthorized processes (cases 7-9, 13).** Ordinary-cgroup TCP/UDP over IPv4 and IPv6, and a sibling test cgroup, were dropped with peer capture showing nothing.
- **SSH simulation (cases 16-17).** A TCP server on port 22 in `eg-sut` replied over `tailscale0` successfully (banner received). The same server on the underlay address could not complete a handshake from the peer: the SYN-ACK packets were dropped (drop counter +3), so no SSH over `enp0s3` is preserved.
- **DHCP (cases 18-19).** Only UDP 68 to 67 was accepted; 69 to 67 and 68 to 68 were dropped.
- **IPv6 ND (cases 20-24).** RS/NS/NA with hop limit 255 were accepted; echo request and NS with hop limit 64 were dropped.
- **Reload, fill and rollback (cases 25-28).** Loading the unmodified production ruleset twice produced identical listings (2 chains, 6 guard rules, empty `underlay_tailscaled`, no duplicates). Running the fill step added exactly one cgroup rule; reloading the ruleset again left the chain empty (fail-closed until refill). Running the fill step with a non-existent cgroup path failed atomically (`cgroupv2 path fails: No such file or directory`) and kept the previous chain rule. Deleting `inet egress_guard` removed only the guard table; a pre-existing unrelated table and its rule were unchanged.

## Limitations

- Namespace simulation, not the live VM: real `enp0s3`/`tailscale0`, Tailscale daemon traffic, systemd-resolved DNS, NetworkManager DHCP renewal and real SSH sessions were not exercised under the guard.
- The live cgroup path is validated read-only; traffic cases used the substituted test scope as described above.
- A kernel-generated IPv6 packet added one to `guard:allow-ipv6-nd` during case 12; assertions still rely on the targeted counter and peer capture. Rules are reloaded and refilled per case to keep deltas attributable.
- Timed rollback (systemd timer) and boot ordering on a real reboot were not tested.
- No live rules, DNS, routes, systemd units, Tailscale settings or AWS Exit Node settings were changed.

## check-guard behaviour check (2026-12-27)

`host/ubuntu/check-guard` was run inside a temporary namespace with the production ruleset and production `allow-tailscaled` (the live `tailscaled.service` cgroup path exists, so the fill rule loaded there):

| Scenario | Output | Exit |
|---|---|---|
| Guard loaded, `underlay_tailscaled` filled | `tailscaled 底层例外：已安装`; `enp0s3 IPv4 443：已拦截（drop 计数 +1）`; `enp0s3 IPv4 DNS：已拦截（drop 计数 +1）`; `通过` | 0 |
| Guard loaded, `underlay_tailscaled` emptied | `tailscaled 例外未安装：underlay_tailscaled 链为空（allow-tailscaled 未运行？）` | 1 |
| Guard table deleted | `防护未加载：找不到 inet egress_guard 表` | 1 |

The IPv6 probe reported `没有 IPv6，跳过` because the temporary namespace had no IPv6 address on its veth.
