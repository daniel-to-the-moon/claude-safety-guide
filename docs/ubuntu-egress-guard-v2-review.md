# Ubuntu VM Egress Guard v2 — Compatibility Review

## Scope and source of truth

This review is based on read-only observations from the Windows 10 host's VirtualBox Ubuntu 24.04 VM. The Git repository's local working copy is on a separate Mac; Mac network settings are not deployment inputs.

No firewall rules, systemd units, DNS settings, or AWS Exit Node configuration were changed during this review.

## Observed deployment facts

- The VM has `lo`, `enp0s3`, and `tailscale0` interfaces.
- IPv4 and IPv6 policy-routing lookups select table 52 and `tailscale0`.
- `tailscaled` runs as root in the cgroup-v2 path `/system.slice/tailscaled.service`.
- `tailscaled` and SSH are active.
- No independent `inet egress_guard` table is currently installed.
- Existing filter rules are Tailscale/iptables-nft managed. The `ts-input` and `ts-forward` chains must not be flushed or rewritten.
- A fresh DNS query was captured on `tailscale0` to the Tailscale resolver over IPv4 UDP/53. No DNS packet was observed on `enp0s3` during that capture. This proves only the observed test query, not every application's DNS behavior.
- The test query used a deliberately non-existent name and therefore returned no A/AAAA records; that is not evidence of resolver failure.

## Findings in the current implementation

### 1. DNS allow-list does not match the VM's observed resolver

`egress-guard.nft` allows DNS to `1.1.1.1` on `tailscale0`, then drops other DNS/DoT traffic on that interface. The VM's captured DNS request instead went to the Tailscale resolver. The current ordering would therefore reject the observed resolver traffic.

The `tunnel-dns` helper also overwrites the Tailscale link DNS configuration with `1.1.1.1`, and sets every non-loopback/non-Tailscale link's DNS default-route flag to `no`. This is not a safe assumption for a VM whose active DNS routing is managed by Tailscale/systemd-resolved.

### 2. Rollback does not restore all DNS state

The helper changes default-route state on physical links, but rollback only calls `resolvectl revert tailscale0`. It does not record and restore each link's prior DNS servers, domains, and default-route state. A rollback must restore exact prior state or avoid changing it.

### 3. UDP sendto is not a reliable DROP test

`check-guard` treats a successful UDP `sendto()` as proof that a packet was not blocked. Netfilter DROP is normally silent, so local send success does not prove that a packet left the interface. Conversely, a route/address error is not proof of firewall enforcement.

The test must use independent evidence, such as a dedicated nftables probe counter plus interface capture, and must distinguish route-unavailable from firewall-blocked.

### 4. First-load and reload behavior require an actual nftables test

The current ruleset declares and deletes the table in the same batch. Do not assume first-load behavior or nftables-version compatibility from inspection alone. Validate first install, repeat load, malformed batch atomicity, and rollback in a disposable Linux network namespace/VM with the target Ubuntu nftables version.

### 5. Preserve Tailscale underlay access

The observed cgroup-v2 path supports a narrowly scoped `tailscaled` socket-cgroup exception at level 2. Keep this exception limited to the exact service cgroup; do not permit all processes on `enp0s3`. Preserve Tailscale-managed `ts-*` chains.

## v2 design requirements

1. Use a separate `inet egress_guard` table and an OUTPUT base chain; do not edit or flush Tailscale-managed tables/chains.
2. Permit loopback.
3. Permit IPv4 traffic on `tailscale0` as required for the configured Exit Node and observed Tailscale DNS path.
4. Permit only the `tailscaled` service cgroup to use the physical underlay, with the cgroup path verified at runtime.
5. Keep ordinary application traffic off `enp0s3`; default-drop other output.
6. Default-drop IPv6 until a separate, explicit IPv6 policy and test plan is approved. Do not claim that an IPv6 timeout proves leak protection.
7. Do not overwrite systemd-resolved/Tailscale DNS settings. If a DNS setting must change, capture and restore the complete prior per-link state.
8. Make install/reload idempotent and test the exact nftables syntax on Ubuntu 24.04's nftables version.
9. Make rollback restore every changed file, unit, DNS setting, and enabled state. Verify both manual and timed rollback.
10. Replace the UDP `sendto()` pass/fail test with observable packet-counter and interface-capture checks.
11. Do not apply rules over the only SSH path. Require VirtualBox console access and a tested recovery path before any live test.
12. Keep AWS Exit Node firewall, forwarding, services, and IPv6 settings out of scope.

## Required isolated test matrix

| Test | Expected result |
|---|---|
| First install with no guard table | Loads successfully |
| Repeated load | Idempotent; no duplicate chains/rules |
| Invalid ruleset batch | No partial/unsafe ruleset |
| Ordinary IPv4 application bound to underlay | Counter proves drop; no packet on underlay |
| Ordinary IPv4 application via Tailscale | Allowed through `tailscale0` |
| Fresh DNS lookup using observed Tailscale resolver | DNS packet only on `tailscale0` |
| tailscaled underlay control traffic | Allowed for the service cgroup only |
| Ordinary process using underlay | Dropped |
| IPv6 application traffic | Dropped under the initial IPv6-deny policy |
| SSH over Tailscale | Existing session and a new session remain usable |
| tailscaled restart | Underlay exception is restored before daemon traffic |
| Manual rollback | Original state restored |
| Timed rollback | Original state restored after timeout |
| Reboot after confirm | Guard loads before ordinary network traffic |

## Current status

This is a compatibility review and test specification, not an implementation or deployment approval. No live firewall changes have been made. The next code change must address DNS handling, exact-state rollback, nftables first-load/reload semantics, and observable DROP verification before a live VM trial is considered.


## Target-platform syntax check (2026-12-27)

The user ran the following read-only checks in the actual VirtualBox Ubuntu VM:

- Kernel: `7.0.0-56-generic`
- nftables userspace: `nftables v1.0.9 (Old Doc Yak #3)`
- systemd: `255 (255.4-1ubuntu8.18)`
- OS: `Ubuntu 24.04.5 LTS`

A `sudo nft --check -f -` batch containing an `inet` OUTPUT chain, the proposed `socket cgroupv2 level 2 "system.slice/tailscaled.service"` expression, counters, and default-drop policy completed with no error output.

This confirms that the supplied ruleset passed the local nftables check path on this target. It does **not** demonstrate packet filtering, counter behavior, cgroup socket matching at runtime, first-load/reload idempotency, rollback, or SSH continuity. No rules were loaded and no live firewall state was changed.


## Network namespace isolation check (2026-12-27)

The user ran `sudo unshare --net` successfully. Inside the new namespace, only the loopback interface was present (initially DOWN), and `nft list ruleset` returned an empty ruleset. This confirms a disposable network-namespace test area is available. The namespace exited immediately after the command, so these observations did not alter the host namespace or its live firewall.


## Isolated first-load/reload check (2026-12-27)

Inside a disposable `unshare --net` namespace, the user tested the existing batch pattern (`table inet egress_guard`, `delete table inet egress_guard`, then recreate the table with an OUTPUT chain). Both reported nft command exit codes were 0, and the final listed table contained exactly one OUTPUT chain with the expected loopback accept and counter/drop rule.

The terminal echo around the second heredoc appears visually garbled in the pasted transcript, so this is provisional evidence that the tested batch succeeded, not a full validation of the repository's complete ruleset or installer. Repeat-load behavior of the exact production file, malformed-batch atomicity, packet/counter behavior, cgroup runtime matching, and rollback remain untested. The namespace exited after the test; the live host firewall was not changed.


## Invalid-batch atomicity check (2026-12-27)

Inside a disposable network namespace, the user submitted a batch that created an `inet atomicity_test` table and then contained an invalid rule. nftables returned exit code 1 with a syntax error. A subsequent `nft list table inet atomicity_test` found no table. This confirms that this tested invalid batch did not leave the partially declared table behind. It does not replace tests of runtime packet filtering or rollback.


## Additional live-VM observations (2026-12-27; read-only)

### Underlay TCP and UDP traffic

A 15-second capture on `enp0s3` with filter `tcp port 443 or udp port 41641` observed bidirectional TCP/443 traffic for the previously listed `tailscaled` TCP peers and bidirectional UDP traffic involving local UDP/41641. One inbound UDP datagram had remote source port 3478 and local destination port 41641. These observations establish that TCP/443 and UDP/41641 traffic was present on the underlay during this capture; they do not prove that every packet in the capture belongs to a particular Tailscale subsystem or that these are the only required ports.

A subsequent `ss -uapn` showed the wildcard IPv4 and IPv6 UDP/41641 sockets owned by `tailscaled`. It also showed the local DNS stub sockets owned by `systemd-resolved`, DHCPv4 client traffic owned by NetworkManager (local UDP/68 to gateway UDP/67), and mDNS sockets owned by `avahi-daemon`. Do not infer that the observed remote UDP source port 3478 is a local listening port or authorize it globally.

### DHCP and underlay link

`enp0s3` was connected with IPv4 address `10.0.2.15/24`, gateway `10.0.2.2`, and configured DNS servers `198.18.0.2` and the LAN gateway. These are link configuration facts; they do not prove that application DNS queries use those resolvers. No DHCP configuration was changed.

### IPv6 route selection and reachability

For `2606:4700:4700::1111`, an unmarked IPv6 route lookup selected `tailscale0` in table 52 with the Tailscale IPv6 source address. The same lookup with mark `0x80000` selected the underlay interface `enp0s3`, gateway `fe80::2`, and the VM's underlay IPv6 source address. The main IPv6 table retains a router-advertised default route through `fe80::2`, while table 52 has a default route through `tailscale0`.

A 12-second passive capture of IPv6 traffic on `enp0s3` observed zero packets. A three-probe IPv6 ping to `2606:4700:4700::1111` received no replies. During a separate ICMPv6 capture, two ICMPv6 Destination Unreachable / unreachable-route messages from `fe80::2` were observed, quoting destinations `2600:3c18::2000:3fff:fe80:3ebd` and `2403:2500:8000:1::e9a`. Those quoted destinations differ from the ping target, so the messages must not be attributed to that ping without further packet-level correlation.

These observations establish a potential underlay IPv6 route and an observed gateway unreachable response for other quoted destinations. They do **not** establish successful IPv6 public egress, universal IPv6 blocking, or IPv6 leak protection. The v2 rules must explicitly define and test IPv6 behavior rather than relying on current gateway reachability.

### Guard state and safety boundary

The live VM still has no independent `inet egress_guard` table. All of the observations above were read-only or packet captures. No live firewall rules, DNS settings, routes, systemd units, Tailscale settings, or AWS Exit Node settings were changed. Live deployment remains unauthorized.

## Isolated v2 ruleset test results (2026-12-27)

The v2 ruleset (`host/ubuntu/egress-guard.nft` plus `host/ubuntu/allow-tailscaled`) was tested with the harness in `host/ubuntu/tests/` on the target VM. Full case-by-case evidence is in `docs/ubuntu-egress-guard-v2-test-results.md`.

Result: **29/29 isolated cases passed**. No live firewall, DNS, route, systemd, Tailscale or AWS changes were made.

What the isolated run established:

- An underlay TCP connection opened before the guard was loaded is cut off after load (no early conntrack accept).
- An authorized cgroup can send TCP and UDP over the underlay, including IPv6 UDP; a sibling cgroup cannot.
- Ordinary-cgroup IPv4 and IPv6 traffic bound to the underlay is dropped with the drop counter increasing and no packet observed at the peer.
- Ordinary-cgroup IPv4/IPv6 traffic through the tunnel interface, including UDP/53 to a simulated tunnel-only resolver, is accepted.
- Simulated SSH replies from port 22 are accepted via the tunnel and dropped via the underlay.
- DHCPv4 UDP 68 to 67 is accepted; other tuples are dropped.
- IPv6 RS/NS/NA with hop limit 255 are accepted; ICMPv6 echo and NS with a wrong hop limit are dropped.
- Loading the unmodified production ruleset twice is idempotent (two chains, six rules in `output`, empty `underlay_tailscaled`, identical listing).
- Running the `allow-tailscaled` fill step adds exactly one cgroup rule; reloading the ruleset empties the chain again, so the fill step must run after every load (fail-closed in between).
- Running the fill step with a non-existent cgroup path fails atomically with `cgroupv2 path fails: No such file or directory` and leaves the existing chain rule intact.
- Deleting `inet egress_guard` removes only the guard table; an unrelated table is unchanged.
- The production cgroup path matches the live `tailscaled` cgroup (`/system.slice/tailscaled.service`).

Boot-ordering issue addressed: nftables 1.0.9 validates the `socket cgroupv2` path when the rule is loaded. The main ruleset no longer contains that path, so it can load before `tailscaled.service` creates its cgroup; the cgroup rule is installed into the `underlay_tailscaled` chain by `allow-tailscaled` when the unit's cgroup exists. The installer, systemd unit wiring and self-check were adapted in the repository and covered by a stubbed installer-logic test (`host/ubuntu/tests/test_install.sh`, 18/18 checks: apply order, timer before load, refill after reload, drop-in contents, rollback cleanup, no resolvectl/tunnel-dns).

Pre-deployment read-only checks on the live VM (no rules loaded): no `inet egress_guard` table, no prior `/etc/egress-guard` installation, `tailscaled` active with its cgroup present, exit node online, SSH management sessions on Tailscale addresses, VirtualBox GUI console with GDM autologin for `daniel`, and `sudo nft delete table inet egress_guard` available as the rollback command. Details are in `docs/ubuntu-egress-guard-v2-design.md` section 13.

Known limitations and unfinished items are listed in `docs/ubuntu-egress-guard-v2-design.md` section 14. In short: the tests are namespace simulations (substituted cgroup scope for traffic cases, simulated DNS/DHCP/SSH), installer, units and `check-guard` are adapted and logic-tested but never run live, and the live deployment gate (VirtualBox console recovery end to end, real SSH continuity, timed rollback, explicit approval) is still open.
