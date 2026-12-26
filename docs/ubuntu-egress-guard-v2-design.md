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

## 11. v2 candidate ruleset (draft, isolated-tested only)

Files: `host/ubuntu/egress-guard.nft`, `host/ubuntu/allow-tailscaled`, `host/ubuntu/install.sh`, `host/ubuntu/check-guard`, `host/ubuntu/egress-guard.service`. They are isolated-tested only: nothing has been loaded into the live VM and no live deployment is authorized by this document. The v1 `tunnel-dns` helper and its units were removed because v2 does not modify DNS.

```nft
table inet egress_guard
delete table inet egress_guard

table inet egress_guard {
    chain underlay_tailscaled {
    }

    chain output {
        type filter hook output priority 5; policy drop;

        oifname "lo" counter accept comment "guard:allow-loopback"
        oifname "tailscale0" counter accept comment "guard:allow-tunnel"
        oifname "enp0s3" counter jump underlay_tailscaled comment "guard:jump-tailscaled-underlay"
        oifname "enp0s3" meta l4proto udp udp sport 68 udp dport 67 counter accept comment "guard:allow-dhcpv4"
        oifname "enp0s3" icmpv6 type { nd-router-solicit, nd-neighbor-solicit, nd-neighbor-advert } icmpv6 code 0 ip6 hoplimit 255 counter accept comment "guard:allow-ipv6-nd"
        counter drop comment "guard:drop-everything-else"
    }
}
```

`allow-tailscaled` (run after the ruleset is loaded, once the service cgroup exists):

```sh
nft -f - <<'RULES'
flush chain inet egress_guard underlay_tailscaled
add rule inet egress_guard underlay_tailscaled socket cgroupv2 level 2 "system.slice/tailscaled.service" counter accept comment "guard:allow-tailscaled-underlay"
RULES
```

### Rule order

| Priority | Match | Verdict | Rationale |
|---|---|---|---|
| 1 | `oifname "lo"` | accept | Local stub DNS and other loopback services. |
| 2 | `oifname "tailscale0"` | accept | All ordinary IPv4 and IPv6 traffic through the tunnel, including the Tailscale DNS path. No hard-coded resolver. |
| 3 | `oifname "enp0s3"` -> `jump underlay_tailscaled` | accept only on cgroup match | Only sockets in the tailscaled service cgroup may use the underlay, for both address families and any TCP/UDP port. Process-scoped, not port-scoped. The rule lives in `underlay_tailscaled` and is installed by `allow-tailscaled`. |
| 4 | `oifname "enp0s3"` + UDP 68 to 67 | accept | Exact DHCPv4 client renewal tuple for NetworkManager. |
| 5 | `oifname "enp0s3"` + ICMPv6 `nd-router-solicit` / `nd-neighbor-solicit` / `nd-neighbor-advert`, code 0, hop limit 255 | accept | Minimal IPv6 link maintenance (SLAAC, DAD, neighbor discovery). |
| 6 | everything else | count and drop | Default-deny for any other underlay egress, both IPv4 and IPv6. |

### Design notes

- **No conntrack acceptance anywhere.** The ruleset contains no `ct state` expression. Interface and process authorization are evaluated before any connection state, so an underlay connection opened before the table was loaded is cut off at load time rather than preserved (verified in isolated test 1).
- **Boot-safe cgroup exception (dynamic chain).** nftables 1.0.9 validates a `socket cgroupv2` path when the rule is loaded and fails with `cgroupv2 path fails: No such file or directory` if the cgroup does not exist yet. At boot, `system.slice/tailscaled.service` may not exist when `egress-guard.service` runs. The main ruleset therefore does not contain the cgroup path: it creates an empty `underlay_tailscaled` chain and jumps to it at priority 3. `tailscaled.service` `ExecStartPre` (or the installer immediately after loading the ruleset) runs `allow-tailscaled`, which executes inside the unit's own cgroup where the path exists. Until the chain is filled, tailscaled underlay traffic is dropped (fail-closed), never allowed.
- **Refill after reload.** A guard reload recreates the table and empties `underlay_tailscaled`, so `allow-tailscaled` must run again after every reload (verified in isolated test 26). The cgroup match itself is evaluated per packet, so no refresh is needed merely because the daemon restarts.
- **IPv4 and IPv6 are handled separately.** `tailscale0` accepts both families. On `enp0s3`, IPv4 is limited to the tailscaled cgroup and DHCPv4; IPv6 is limited to the tailscaled cgroup and the ND types above. Protection never depends on the current IPv6 gateway being unreachable.
- **DNS is untouched.** No `resolvectl` call and no hard-coded DNS server. Tunnel DNS traffic is covered by rule 2; any underlay DNS is dropped by rule 6.
- **Idempotent load and single-command rollback.** `table` + `delete table` + re-create in one transaction makes reload idempotent with no duplicate chains or rules. Rollback is `nft delete table inet egress_guard`; no other table is touched.
- **Observability.** Every rule has an explicit counter and a `guard:*` comment. `guard:jump-tailscaled-underlay` counts all underlay packets entering the exception branch; `guard:allow-tailscaled-underlay` counts those accepted for the authorized cgroup.

## 12. Isolated test results

See `docs/ubuntu-egress-guard-v2-test-results.md`. 29/29 isolated checks passed in a disposable two-namespace topology on the target VM (Ubuntu 24.04.5, kernel 7.0.0-56-generic, nftables 1.0.9, systemd 255). No live rules were loaded. The 29 cases include the two added for this design revision: filling `underlay_tailscaled` and confirming a reload empties it again, and confirming that `allow-tailscaled` with a non-existent cgroup path fails atomically while keeping the previous chain rule.

## 13. Pre-deployment gate (read-only checks, 2026-12-27)

These checks were performed on the live VM without loading rules or changing any configuration:

| Gate item | Observed | Status |
|---|---|---|
| Live nftables state clean | Only iptables-nft tables (`ip`/`ip6` filter, nat, mangle) present; `inet egress_guard` absent | pass |
| No prior guard installation | `/etc/egress-guard`, `/etc/systemd/system/egress-guard.service`, `tailscaled.service.d` absent | pass |
| `tailscaled` service and cgroup | active; `/sys/fs/cgroup/system.slice/tailscaled.service` exists | pass |
| Exit node | `ExitNodeStatus.Online=True` | pass |
| Existing SSH sessions | `pts/2` from `<windows-host-tailnet-ip>`, `pts/3` from `<vm-tailnet-ip>`; established sshd sessions on `<vm-tailnet-ip>:22` (Tailscale addresses) | pass (current path uses tailscale0) |
| VirtualBox GUI console | VM window running; GDM autologin as `daniel` on `tty2` (`seat0` active) | pass (local terminal available for recovery) |
| Recovery command available | `nft`, `ip`, `resolvectl` present; rollback is `sudo nft delete table inet egress_guard` | pass |
| Timed rollback, live apply/confirm, reboot ordering, real DNS/DHCP/SSH under live rules | not executed | open, requires explicit approval |

## 14. Known limitations and unfinished items

Known limitations of the evidence:

- Traffic tests ran in network namespaces with veth interfaces named `enp0s3` and `tailscale0`, not on the live underlay or tunnel. The live VM's interfaces, Tailscale routes and DNS were not exercised under the guard.
- Authorized-cgroup traffic cases used a transient test cgroup path `system.slice/egress-test.scope` substituted for `system.slice/tailscaled.service`, because moving a probe process into the live `tailscaled.service` cgroup would touch the running daemon. The unmodified production ruleset was separately loaded and reloaded in the namespace, and the production `allow-tailscaled` path was matched read-only against the live `tailscaled` cgroup (`/system.slice/tailscaled.service`).
- DNS was tested as UDP/53 to a simulated resolver reachable only through the tunnel interface; real systemd-resolved/Tailscale resolution under the guard is untested.
- DHCP was tested as a unicast UDP 68 to 67 packet; a real NetworkManager broadcast renewal was not exercised. DHCPv6 and MLD are not allowed on the underlay by this draft.
- SSH was simulated with a TCP server bound to port 22 on the tunnel and underlay addresses; existing or new real SSH sessions under live rules were not tested.
- Counter deltas are per-case (rules are reloaded, chain refilled and quiesced before each case), but kernel-generated packets can still add to unrelated counters; pass/fail relies on the specific guard counter plus peer-side packet capture.
- Timed rollback via systemd timer was not tested; only manual table deletion in the namespace was.
- The boot-safe design relies on `allow-tailscaled` running after every load and after the service cgroup exists; the installer and systemd unit wiring for that is not yet written.

Unfinished items before any live trial:

1. ~~Adapt `install.sh`, `egress-guard.service`, `check-guard` and `tunnel-dns` to v2.~~ Done in the repository: `install.sh` (apply/confirm/rollback, 5-minute auto-rollback, refill after reload), `egress-guard.service` unchanged, `check-guard` rewritten to counter-based evidence plus tailscaled-exception presence, `tunnel-dns` and its units removed. Installer logic is covered by `host/ubuntu/tests/test_install.sh` with stubbed system tools (18/18 checks passed); no live execution yet.
2. Replace `check-guard`'s UDP `sendto()` heuristic with counter plus interface-capture evidence. Done in the repository (counter delta on `guard:drop-everything-else` plus exception-rule presence check); live run still pending.
3. Partly done in the 2026-12-27 live trial: real SSH continuity (existing sessions survived `apply`; new session after `confirm` and after reboot) and the VirtualBox GUI console recovery path (UEFI -> GRUB -> `init=/bin/bash`) were exercised. Still untested on the live VM: the 5-minute timer actually firing (it was cancelled by `confirm`) and a live `rollback` run (it would remove the active guard).
4. Decide whether DHCPv6, MLD or additional ICMPv6 types are needed based on live observation, and add narrowly scoped rules only if proven necessary.

## 15. Minimal viable path for safe Claude Code use

See `docs/ubuntu-egress-guard-v2-mvp.md` for the minimal deployment procedure, acceptance steps and the **live trial record (2026-12-27)**. Summary: the repository contains the complete v2 set (rules, fill helper, service unit, installer, self-check) and the isolated evidence (29/29 netns cases, 18/18 installer-logic checks). The authorized live trial was executed on 2026-12-27: `apply` with the 5-minute automatic rollback window, verification from a second SSH session, `confirm`, and a reboot test that passed on the second boot (the first boot hung in a pre-existing, guard-independent kernel RCU stall during udev coldplug; see the MVP doc "Boot-hang incident"). Post-reboot the guard loads at 4.6 s before `network-pre.target`, the `tailscaled` underlay exception is re-installed by `ExecStartPre`, `check-guard` passes, DNS and HTTPS via the exit node work, and unprivileged traffic forced onto `enp0s3` is dropped.

Node.js v26.15.1 LTS and Claude Code 2.1.358 were then installed on the VM; a headless `claude -p` call reaches the Anthropic API through the exit node and fails only on missing login (`Not logged in · Please run /login`). Login was then completed with `claude setup-token`, with the OAuth browser step deliberately run in the VM's own Firefox so the recorded login IP equals the CLI egress IP (`<exit-node-ip>`, Kuala Lumpur, a supported region); the token is stored at `/home/daniel/.claude/oauth_token` (mode 600) and exported as `CLAUDE_CODE_OAUTH_TOKEN`. Authenticated `claude -p "Reply with exactly: GUARD_OK"` returned `GUARD_OK` with the drop counter unchanged.

Nothing in this section authorizes further live changes (kernel/VM update, DHCPv6/MLD rules, or account login).
