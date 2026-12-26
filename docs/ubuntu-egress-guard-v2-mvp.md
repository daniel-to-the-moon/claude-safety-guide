# Ubuntu VM Egress Guard v2 — Minimal Viable Path for Safe Claude Code Use

Status: **ready for an authorized live trial. Nothing here has been applied to the live VM.**

## Goal

Run Claude Code on the Windows-hosted Ubuntu VM so that:

- all ordinary outbound traffic (including Claude Code's HTTPS to the API and DNS lookups) leaves through `tailscale0` and the configured exit node;
- the physical underlay `enp0s3` is usable only by `tailscaled` itself, DHCPv4 renewal and IPv6 neighbor discovery;
- if Tailscale or the exit node fails, outbound traffic fails closed instead of leaking through the VirtualBox NAT underlay;
- the change can be undone in one command from either SSH or the VirtualBox GUI console.

## Minimal component set

| File | Role |
|---|---|
| `host/ubuntu/egress-guard.nft` | Default-deny `inet egress_guard` OUTPUT table: lo, tailscale0, jump to `underlay_tailscaled`, DHCPv4 68->67, IPv6 ND (RS/NS/NA, hop limit 255), counter drop. No conntrack accept. Boot-safe: contains no cgroup path. |
| `host/ubuntu/allow-tailscaled` | Fills `underlay_tailscaled` with the single `socket cgroupv2 level 2 "system.slice/tailscaled.service"` accept rule. Must run after every guard load, once the service cgroup exists. |
| `host/ubuntu/egress-guard.service` | systemd oneshot that loads the ruleset before network services. |
| `host/ubuntu/install.sh` | `apply` (load + schedule 5-minute auto-rollback + fill + self-check), `confirm` (persist units, enable at boot, refill, re-check, cancel timer), `rollback` (remove units/drop-ins and delete only `inet egress_guard`). |
| `host/ubuntu/check-guard` | Self-check: guard table present, tailscaled exception installed, direct underlay probes from an ordinary process increment the drop counter. |
| `host/ubuntu/tests/` | `run_tests.py` (29 isolated namespace cases) and `test_install.sh` (18 installer-logic checks with stubbed tools). |

DNS is intentionally untouched: no `resolvectl` calls, no hard-coded resolver. `tunnel-dns` and its units are removed in v2.

## Evidence already collected (no live changes)

- 29/29 isolated namespace cases passed on the target VM (Ubuntu 24.04.5, kernel 7.0.0-56-generic, nftables 1.0.9, systemd 255): pre-existing connection cut, authorized cgroup TCP/UDP/IPv6, ordinary IPv4/IPv6 underlay drop, tunnel IPv4/IPv6, simulated DNS, SSH reply paths, DHCP, IPv6 ND, repeat load, fill/reload, atomic failure on missing cgroup, rollback isolation, live cgroup path match.
- 18/18 installer-logic checks passed with stubbed `nft`/`systemctl`/`systemd-run`/`tailscale` and a temporary `EGRESS_GUARD_ROOT`: apply ordering (timer -> load -> fill -> check), confirm ordering (enable -> start -> refill -> check -> stop timer), drop-in contents, rollback cleanup, no `resolvectl` or `tunnel-dns` references.
- Read-only live checks: no `inet egress_guard` table, no prior `/etc/egress-guard` install, `tailscaled` active with cgroup present, exit node online, SSH management sessions on Tailscale addresses, VirtualBox GUI console with GDM autologin for `daniel`.

## Live trial procedure (requires explicit authorization)

Preconditions: keep the current SSH session open; confirm the VirtualBox GUI console is reachable (autologin `daniel`, `tty2`); have a second terminal ready for a new SSH session.

1. Copy `host/ubuntu` to the VM, e.g. `scp -r host/ubuntu daniel@<vm-tailnet-ip>:/tmp/egress-guard`.
2. On the VM as root: `cd /tmp/egress-guard && ./install.sh apply`.
   This loads the rules, schedules automatic rollback in 5 minutes, fills the tailscaled exception and runs `check-guard`.
3. Immediately verify from a second SSH session to `<vm-tailnet-ip>`:
   - the new SSH session works;
   - `sudo /etc/egress-guard/check-guard` prints `通过`;
   - `getent hosts api.anthropic.com` resolves (DNS via Tailscale);
   - `curl -sS -o /dev/null -w '%{http_code}\n' https://api.anthropic.com/` returns an HTTP status (connectivity via the exit node; a 404/401/403 is fine, it proves transport).
4. If anything fails, do nothing and wait for the 5-minute auto-rollback, or run `sudo /tmp/egress-guard/install.sh rollback` from the existing session or the VirtualBox console.
5. Within the window, as root: `cd /tmp/egress-guard && ./install.sh confirm`.
6. Reboot test: `sudo reboot`; after boot run `sudo /etc/egress-guard/check-guard`, verify a fresh SSH session and the same DNS/curl checks, and confirm `nft list chain inet egress_guard underlay_tailscaled` shows the cgroup rule (proves `tailscaled.service` `ExecStartPre` ran).
7. Only after all of the above: start Claude Code as `daniel` and use it normally.

## Recovery

- Immediate stopgap (SSH or VirtualBox console): `sudo nft delete table inet egress_guard`. This removes only the guard table; Tailscale and existing connections continue.
- Full cleanup: `sudo /tmp/egress-guard/install.sh rollback` (disables the unit, removes drop-ins, deletes the guard table).
- After a manual `nft -f /etc/egress-guard/egress-guard.nft`, always run `sudo /etc/egress-guard/allow-tailscaled` again, otherwise tailscaled underlay traffic is dropped (fail-closed).

## Residual risks and limits

- No live apply has been performed; real DNS, DHCP renewal, SSH continuity under live rules and reboot ordering are still unverified until the trial above.
- `check-guard` proves drops and exception presence; it does not prove Anthropic API reachability, hence the explicit `curl` step.
- If Tailscale or the exit node is down, Claude Code will lose connectivity by design (fail-closed); restore Tailscale rather than weakening the guard.
- IPv6 underlay is denied except ND; DHCPv6 and MLD are not allowed. If live observation shows either is required, add narrowly scoped rules and repeat the isolated tests.
- The guard is process-scoped for `tailscaled` (any destination/port from that service cgroup), not destination-scoped.
