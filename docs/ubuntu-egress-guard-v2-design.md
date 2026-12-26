# Ubuntu VM Egress Guard v2 — Design Proposal

Status: **Proposed; awaiting review. No implementation or live deployment is authorized by this document.**

## 1. Intent

Provide a fail-closed outbound policy for the Windows-hosted VirtualBox Ubuntu VM. Ordinary application traffic must use the configured Tailscale tunnel and must not fall back to the VirtualBox underlay (`enp0s3`) if Tailscale routing disappears or changes.

The Windows host and this Ubuntu VM are the deployment source of truth. The repository working copy is on a separate Mac; Mac network configuration is not part of this design.

## 2. Goals

- Keep ordinary IPv4 and IPv6 application traffic on `tailscale0`.
- Permit only the Tailscale daemon's required underlay traffic on `enp0s3`.
- Preserve the existing Tailscale SSH management path.
- Preserve only explicitly required host-network maintenance traffic, initially IPv4 DHCP if runtime tests show it is needed.
- Use an independent `inet egress_guard` table; never flush or rewrite Tailscale-managed `ts-*` chains or iptables-nft tables.
- Make load, reload, daemon restart, manual rollback, timed rollback, and reboot behavior testable and idempotent.
- Avoid changing DNS configuration; use the resolver state already managed by Tailscale and systemd-resolved.

## 3. Non-goals and anti-goals

- No changes to the AWS Exit Node, its firewall, forwarding, services, or IPv6 configuration.
- No changes to Windows networking, VirtualBox NAT configuration, Tailscale preferences, DNS servers, or policy-routing tables as part of this work.
- No global TCP/443 or UDP/41641 allow rule.
- No reliance on a failed ping, route lookup, or successful UDP `sendto()` as proof that a firewall drop works.
- No live application over the only SSH management path.
- No claim of protection until independent packet-counter and packet-capture evidence exists for both address families.

## 4. Approaches considered

### A. Service-cgroup-scoped underlay exception — recommended

Match the exact socket cgroup path `system.slice/tailscaled.service` at cgroup-v2 level 2, and allow that service's output only when the egress interface is `enp0s3`. Keep all other underlay output denied by default. Permit ordinary traffic on `tailscale0` for both IPv4 and IPv6.

Why this fits the observed VM:
- The daemon's cgroup path was read from the live system.
- Positive and negative cgroup-v2 socket-match tests passed in disposable namespaces.
- Actual underlay captures showed TCP/443 and UDP/41641 traffic, while the daemon owns the local UDP/41641 sockets.
- Tailscale peer/control endpoints can change, so a fixed remote-IP allow-list would be brittle.

Trade-off: this trusts the Tailscale daemon to use the underlay for any destination/protocol. It is process-scoped, not destination-scoped. The isolated tests must prove that an unrelated process cannot match this exception.

### B. Fixed endpoint and port allow-list

Permit only observed remote IPs and ports.

Rejected as the primary policy because observed peers may change, DERP/control infrastructure and direct peer paths are dynamic, and the current captures do not establish a complete endpoint inventory. A stale list could silently break Tailscale or encourage broad emergency exceptions.

### C. Mark-based underlay exception

Permit packets carrying mark `0x80000`.

Rejected as the primary authorization boundary because a packet mark is a routing hint, not by itself a trustworthy process identity. The mark's ownership and setting path would need additional proof before it could be used as an authorization signal.

## 5. Proposed packet-policy model

Use a dedicated `inet egress_guard` OUTPUT base chain with default policy DROP. Keep the rule table independent from Tailscale-managed tables.

The intended logical order is:

1. Accept loopback output.
2. Accept output through `tailscale0` for IPv4 and IPv6. This includes the observed Tailscale DNS path; do not hard-code public DNS such as `1.1.1.1`.
3. Accept output through `enp0s3` only when the socket cgroup matches `system.slice/tailscaled.service`.
4. Add a narrowly specified DHCPv4 client exception only if isolated runtime tests confirm it is needed for lease maintenance. Candidate tuple: UDP source port 68 to destination port 67 on `enp0s3`; verify the NetworkManager socket/process context and packet direction before finalizing.
5. Add only the ICMPv6 control messages proven necessary for link maintenance (for example, Neighbor Discovery / Router Solicitation) if the namespace tests show they traverse OUTPUT and are required. Do not broadly allow all ICMPv6 underlay traffic.
6. Count and drop all remaining output.

Important constraints:
- Do not put a broad `ct state established,related accept` rule ahead of interface/process authorization. That could preserve an old underlay connection that should be cut off.
- Do not add a global SSH source-port exception. The observed management connection routes over `tailscale0`; verify established and new SSH sessions through that interface.
- Do not rewrite resolver state. The live VM's observed resolver addresses are Tailscale-managed; all ordinary resolver traffic should remain routed through `tailscale0`.
- The cgroup exception applies to both address families only when the actual daemon socket uses that family. The current IPv6 underlay capture observed no packets; this is not proof that future IPv6 underlay traffic cannot occur.
- Underlay IPv6 from ordinary applications remains denied by default. IPv6 traffic routed through `tailscale0` remains permitted.

## 6. DNS, DHCP, mDNS, and SSH

### DNS

The live VM uses systemd-resolved's local stub and Tailscale-provided DNS. A test query was observed leaving `tailscale0` toward the Tailscale resolver; no matching DNS packet was observed on `enp0s3` during that capture.

The v2 guard must not call `resolvectl dns`, `resolvectl domain`, `resolvectl default-route`, or `resolvectl revert` as part of normal apply/rollback. If a future design genuinely needs DNS changes, it must snapshot and restore all affected per-link servers, domains, and default-route flags.

### DHCP

NetworkManager owns a DHCPv4 client socket (local UDP/68 to gateway UDP/67). Determine in the disposable test whether DHCP renewal is needed for the VM's intended operating mode and whether the exact output exception is required. Do not allow arbitrary UDP or all NetworkManager traffic.

### mDNS

Avahi owns UDP/5353 sockets. No requirement has been established for mDNS across the underlay. Leave it denied by default unless the user explicitly requires local discovery and a separate narrow policy is designed.

### SSH

The management session observed in the VM uses Tailscale addressing and `tailscale0`. The test must prove both an existing and a newly established SSH session over the tunnel remain usable. Do not preserve underlay SSH by a global TCP source-port rule.

## 7. Isolation and acceptance tests

Run only in a disposable network namespace or disposable VM. The test harness must not load rules into the host namespace.

Required cases:

| Case | Expected evidence |
|---|---|
| Empty namespace, first load | One guard table and one OUTPUT chain |
| Repeated load | Same final ruleset; no duplicate chains/rules |
| Invalid batch | Non-zero exit; no partial guard table |
| Authorized cgroup IPv4 TCP underlay probe | ACCEPT counter increases; peer capture sees packet |
| Authorized cgroup IPv4 UDP underlay probe | ACCEPT counter increases; peer capture sees packet |
| Unrelated cgroup underlay TCP/UDP | DROP counter increases; peer capture sees no packet |
| Ordinary IPv4/IPv6 underlay probe | DROP counter increases; peer capture sees no packet |
| Ordinary IPv4/IPv6 tunnel-interface probe | Accepted on the tunnel-side test interface |
| DNS simulation | Resolver-bound traffic uses the tunnel interface; no underlay DNS packet |
| DHCPv4 simulation | Exact DHCP packet is allowed only if the exception is included |
| ICMPv6 control simulation | Only explicitly selected types are allowed; unrelated IPv6 output drops |
| SSH path simulation | Tunnel path accepted; underlay path denied |
| Daemon-cgroup refresh | Rebuild exception without exposing an unguarded interval |
| Manual rollback | Guard table removed; no unrelated table or rule changed |
| Timed rollback | Same result after timeout |
| Reboot ordering review | Guard is loaded before ordinary network services can emit traffic |

For every negative case, require both an nftables counter increase and absence of the packet on the receiving veth peer. A local UDP `sendto()` result is not sufficient evidence.

## 8. Rollback and live-deployment gate

Before any live test:
- Confirm the user can open the VirtualBox GUI console and log in locally.
- Test manual and timed rollback in isolation.
- Confirm the installer does not alter DNS or unrelated service configuration.
- Confirm the guard does not touch Tailscale-managed tables.
- Prepare a recovery command that deletes only `inet egress_guard`.
- Use a timed rollback before any live apply.
- Keep the existing SSH session open and verify a second SSH session before considering confirmation.
- Obtain explicit user approval for the live test as a separate decision.

No live apply, systemd enablement, DNS change, route change, or AWS change is authorized by this proposal.

## 9. Evidence already available

- Target: Ubuntu 24.04.5 LTS, kernel 7.0.0-56-generic, nftables 1.0.9, systemd 255.
- cgroup v2 is active; `tailscaled` uses `/system.slice/tailscaled.service`.
- Positive and negative cgroup-v2 socket-match probes passed in disposable network namespaces.
- The live VM's ordinary IPv4 and IPv6 route lookups select Tailscale table 52.
- IPv4 and IPv6 lookups with mark `0x80000` select `enp0s3`; the mark is not used as the authorization boundary in this proposal.
- Underlay captures observed bidirectional TCP/443 and UDP/41641 traffic.
- The live VM's Tailscale DNS query was observed on `tailscale0`.
- IPv6 underlay default route exists, but passive capture observed zero packets during the sample; a test ping received no reply; the gateway emitted unreachable messages quoting other destinations. This is inconclusive for general IPv6 reachability.
- The live VM currently has no independent `inet egress_guard` table.

## 10. Approval requested

Review the recommended service-cgroup-scoped underlay exception and the packet-policy model above. Approval of this document will authorize preparation and isolated testing of a candidate ruleset only. It will **not** authorize applying rules to the live VM.
