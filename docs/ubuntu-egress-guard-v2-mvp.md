# Ubuntu VM Egress Guard v2 — Minimal Viable Path for Safe Claude Code Use

Status: **live trial executed on 2026-12-27 with explicit user authorization; applied, confirmed, reboot-verified and authenticated end-to-end (`claude -p` -> `GUARD_OK`) on the target VM** (see "Live trial record" below).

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

## Live trial record (2026-12-27, authorized)

The user authorized `apply` with the 5-minute automatic rollback window and accepted that existing SSH sessions stay up during the trial. All times are VM local time.

1. `install.sh apply` at 02:08:58 loaded `inet egress_guard`, scheduled the `egress-guard-rollback` timer, filled `underlay_tailscaled` and `check-guard` passed (all three underlay probes blocked).
2. From a new SSH session: existing sessions (`pts/2`, `pts/3`) intact; `getent hosts api.anthropic.com` resolved; `curl https://api.anthropic.com/` returned HTTP 404 from `160.79.104.10` (transport via tunnel); `ip route get 1.1.1.1` resolved to `dev tailscale0 table 52` (exit node); the `tailscaled` cgroup rule counter was increasing.
3. `install.sh confirm` at 02:09:10 installed the three `ExecStartPre=/etc/egress-guard/allow-tailscaled` drop-ins, enabled and started `egress-guard.service`, refilled the exception, re-ran `check-guard` (passed) and stopped the rollback timer (no timers listed afterwards).
4. Reboot test: the first `systemctl reboot` (02:09:43) hung during boot; see "Boot-hang incident" below. After recovery and a second boot (02:21), the VM came up in 27.064 s (`systemd-analyze`) and SSH was reachable within ~20 s.

Post-reboot verification (02:21-02:25, fresh SSH session):

- `egress-guard.service` `enabled` and `active`; `tailscaled` and `NetworkManager` active; no `egress*` timers.
- Boot ordering from `journalctl -o short-monotonic`: `egress-guard.service` started 4.555 s, finished 4.641 s, `network-pre.target` reached 4.643 s, `NetworkManager` started 5.019 s, `tailscaled` started 5.737 s and finished 5.943 s.
- `nft list table inet egress_guard`: `underlay_tailscaled` contains `socket cgroupv2 level 2 "system.slice/tailscaled.service" counter packets 510 bytes 90050 accept` (proves `tailscaled.service` `ExecStartPre` ran after boot); output chain has the full v2 rule set with the drop rule.
- `check-guard`: `通过` (tailscaled exception installed; IPv4 443 drop +3, IPv4 DNS drop +1, IPv6 link-local drop +1).
- `getent hosts api.anthropic.com` resolved (`2607:6bc0::10`); `curl https://api.anthropic.com/` returned HTTP 404 from `160.79.104.10`; `ip route get 1.1.1.1` -> `dev tailscale0 table 52 src <vm-tailnet-ip>`.
- `tailscale status`: this node plus peers `<windows-host>`, `<exit-node>` (exit node, direct) and another node active.
- Unprivileged checks as `daniel`:
  - default path (through the exit node over `tailscale0`): `curl https://example.com/` -> HTTP 200 from a CDN address, `ping 8.8.8.8` succeeds (~324 ms round trip, exit-node latency);
  - forced onto the physical underlay via source address: `curl --interface <enp0s3-ip> https://example.com/` and `curl --interface <enp0s3-ip> http://9.9.9.9/` both time out (exit 28) with no bytes returned, while `guard:drop-everything-else` rose from 237 to 286 packets.
- Claude Code toolchain (02:52-02:56): Node.js `v26.15.1` LTS installed from the official tarball with SHA-256 verification into `/usr/local/lib/nodejs/node-v26.15.1-linux-x64` (symlinks `node`/`npm`/`npx`/`corepack` in `/usr/local/bin`); Claude Code `2.1.358` installed as `daniel` with the official native installer (`curl -fsSL https://claude.ai/install.sh | bash`) at `/home/daniel/.local/bin/claude`, and `~/.local/bin` added to `daniel`'s `~/.bashrc`.
  - `claude -p ...` without login prints `Not logged in · Please run /login`; `ANTHROPIC_API_KEY=sk-ant-invalid-acceptance-test claude -p ...` prints `Invalid API key · Fix external API key`; `curl -X POST https://api.anthropic.com/v1/messages` (no key) returns HTTP 401 `authentication_error` with a `request_id` from `160.79.104.10`.
  - During these probes `guard:allow-tunnel` kept rising (30746 -> 30952 packets) while `guard:drop-everything-else` stayed at 530, i.e. Claude Code's traffic leaves through `tailscale0`/exit node and nothing hits the underlay drop rule.
  - Remaining step: a real Claude account login (`claude` -> `/login` on the VM desktop, `claude setup-token`, or an `ANTHROPIC_API_KEY` for `daniel`); no credentials were provided, so no authenticated completion has been run yet.
- Authenticated acceptance (03:08-03:12):
  - Login IP consistency: the OAuth authorization was deliberately performed in **Firefox inside the VM** (opened on the VM desktop, traffic via `tailscale0`/exit node), not in the Windows host browser. Windows host egress is `<windows-host-ip>` (Los Angeles, US) and its Tailscale exit node is off, whereas the VM egress is `<exit-node-ip>` (Kuala Lumpur, Malaysia, supported region); using the host browser would have recorded a US login IP for a session whose API calls come from Malaysia. VM timezone `Asia/Shanghai` (+0800) matches Kuala Lumpur's offset.
  - `claude setup-token` in a tmux session as `daniel` produced a 1-year OAuth token; stored at `/home/daniel/.claude/oauth_token` (mode 600, owner `daniel`) and exported as `CLAUDE_CODE_OAUTH_TOKEN` from `~/.bashrc` and `~/.profile`; the tmux session was then closed.
  - `claude -p "Reply with exactly: GUARD_OK"` -> `GUARD_OK` (exit 0); `claude -p "Reply with exactly: SECOND_OK"` -> `SECOND_OK`. Across the second call `guard:allow-tunnel` rose 83286 -> 83403 packets while `guard:drop-everything-else` stayed at 745 (unchanged), and `check-guard` still prints `通过`.

### Boot-hang incident (not caused by the guard)

The first reboot after `confirm` never reached multi-user: the console stayed on the Ubuntu splash and SSH did not return. Recovery used the VirtualBox GUI: UEFI Boot Manager -> Ubuntu -> GRUB `c`/command line -> `linux (hd0,gpt2)/boot/vmlinuz-7.0.0-56-generic root=/dev/sda2 ro init=/bin/bash`, `initrd .../initrd.img-7.0.0-56-generic`, `boot`; `fsck` recovered the journal (clean afterwards), then `mount -o remount,rw /`, diagnostics, `sync; reboot -f`.

Findings from the persistent journal (`journalctl -D /var/log/journal -b 0`, i.e. the hung boot):

- At 02:09:44 the kernel raised `WARNING: kernel/rcu/tree_plugin.h:823 at rcu_sched_clock_irq` on CPU#1 in `(udev-worker)/430`, followed by `WARNING: kernel/rcu/tree_exp.h:803 at rcu_exp_handler` and `rcu: INFO: rcu_preempt detected expedited stalls on CPUs/tasks: { 1-...D } 62328 jiffies`.
- The stack of the stalled `udev-worker` is a block-device read (`blkdev_read_iter` -> `filemap_read` -> `copy_page_to_iter` -> `rep_movs_alternative` -> page fault -> `__handle_mm_fault`/`do_anonymous_page`); it never left that path, so every `synchronize_rcu_expedited()` waiter blocked in D state: `umount` (snapd, processes 1076/1423), `e2scrub_all`, `polkitd`, `(s-daemon)`, `(control)`, `(d-logind)`, `(kManager)`. `snapd.service` then failed with `result 'timeout'`, and `org.freedesktop.login1`/`PolicyKit1` D-Bus activation timed out.
- `egress-guard.service` started and finished normally at 02:09:44; no guard, nftables or tailscaled error appears in that boot, and the stalled task never touched the network stack.

The same RCU warning pattern (`rcu_sched_clock_irq` on a `udev-worker`/`modprobe` CPU) is present in earlier boots of this VM from 2026-12-26 21:22/21:23, i.e. **before the guard existed**, and it also appeared once in the successful 02:21 boot (CPU#2, `udev-worker/406`) without any ill effect. Conclusion: this is a pre-existing, intermittent kernel/VirtualBox boot issue of the VM's 7.0.0-56-generic kernel during early udev coldplug block-device reads, not a property of the egress guard. If a boot hangs again, the same GRUB `init=/bin/bash` path recovers it; a kernel change or VM update is the real fix.

## Recovery

- Immediate stopgap (SSH or VirtualBox console): `sudo nft delete table inet egress_guard`. This removes only the guard table; Tailscale and existing connections continue.
- Full cleanup: `sudo /tmp/egress-guard/install.sh rollback` (disables the unit, removes drop-ins, deletes the guard table).
- After a manual `nft -f /etc/egress-guard/egress-guard.nft`, always run `sudo /etc/egress-guard/allow-tailscaled` again, otherwise tailscaled underlay traffic is dropped (fail-closed).

## Residual risks and limits

- Live trial done: real DNS, SSH continuity (existing and new sessions), reboot ordering, `tailscaled` underlay exception and unprivileged-user drop/tunnel paths are verified. A real DHCPv4 broadcast renewal under live rules was not explicitly observed, and the VM's intermittent boot-time RCU stall (see "Boot-hang incident") is independent of the guard but can still hang a boot.
- The exit node is what makes ordinary traffic work (everything from `daniel` defaults to `tailscale0`); the guard's job is to keep `enp0s3` usable only by `tailscaled`, DHCPv4 and IPv6 ND, so that a Tailscale/exit-node outage fails closed rather than leaking through the NAT underlay.
- `check-guard` proves drops and exception presence; it does not prove Anthropic API reachability, hence the explicit `curl` step.
- If Tailscale or the exit node is down, Claude Code will lose connectivity by design (fail-closed); restore Tailscale rather than weakening the guard.
- IPv6 underlay is denied except ND; DHCPv6 and MLD are not allowed. If live observation shows either is required, add narrowly scoped rules and repeat the isolated tests.
- The guard is process-scoped for `tailscaled` (any destination/port from that service cgroup), not destination-scoped.
