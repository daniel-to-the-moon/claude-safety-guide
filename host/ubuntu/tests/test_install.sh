#!/bin/bash
# Logic test for host/ubuntu/install.sh (v2).
#
# Runs apply / confirm / rollback against a temporary EGRESS_GUARD_ROOT with
# stubbed nft, systemctl, systemd-run, tailscale and a stubbed check-guard.
# It never touches the real nftables ruleset, systemd units, DNS or routes.
set -uo pipefail
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK=$(mktemp -d /tmp/egress-install-test.XXXXXX)
STUB="$WORK/bin"
mkdir -p "$STUB" "$WORK/root" "$WORK/src"
cp -a "$SRC"/. "$WORK/src"/
LOG="$WORK/calls.log"
: > "$LOG"
export INSTALL_TEST_LOG="$LOG"
export INSTALL_TEST_ROOT="$WORK/root"

# --- stubs -------------------------------------------------------------
cat > "$STUB/nft" <<'EOF'
#!/bin/bash
echo "nft $*" >> "$INSTALL_TEST_LOG"
STATE="$INSTALL_TEST_ROOT/table.state"
case "${1:-}" in
  -f)
    if [ "${2:-}" = "-" ]; then
      cat >/dev/null
      echo "allow-rule" >> "$STATE"
      echo "nft-fill-allow" >> "$INSTALL_TEST_LOG"
    else
      echo "loaded" >> "$STATE"
    fi
    ;;
  list)
    [ -f "$STATE" ] || exit 1
    ;;
  delete)
    rm -f "$STATE"
    ;;
esac
exit 0
EOF
cat > "$STUB/tailscale" <<'EOF'
#!/bin/bash
echo "tailscale $*" >> "$INSTALL_TEST_LOG"
if [ "${1:-}" = "status" ] && [ "${2:-}" = "--json" ]; then
  echo '{"ExitNodeStatus":{"Online":true}}'
fi
exit 0
EOF
cat > "$STUB/systemctl" <<'EOF'
#!/bin/bash
echo "systemctl $*" >> "$INSTALL_TEST_LOG"
exit 0
EOF
cat > "$STUB/systemd-run" <<'EOF'
#!/bin/bash
echo "systemd-run $*" >> "$INSTALL_TEST_LOG"
exit 0
EOF
cat > "$STUB/resolvectl" <<'EOF'
#!/bin/bash
echo "resolvectl $*" >> "$INSTALL_TEST_LOG"
exit 0
EOF
chmod +x "$STUB"/*
export PATH="$STUB:$PATH"

# stub check-guard in the copied source tree (install.sh installs and runs it)
cat > "$WORK/src/check-guard" <<'EOF'
#!/bin/bash
echo "check-guard called" >> "$INSTALL_TEST_LOG"
exit 0
EOF
chmod +x "$WORK/src/check-guard"

fail=0
check() { if eval "$2"; then echo "[PASS] $1"; else echo "[FAIL] $1"; fail=1; fi; }

# --- apply -------------------------------------------------------------
EGRESS_GUARD_ROOT="$WORK/root" "$WORK/src/install.sh" apply > "$WORK/apply.out" 2>&1
rc=$?
check "apply exits 0" "[ $rc -eq 0 ]"
check "apply installs 4 files" "[ -f '$WORK/root/etc/egress-guard/egress-guard.nft' ] && [ -x '$WORK/root/etc/egress-guard/allow-tailscaled' ] && [ -x '$WORK/root/etc/egress-guard/check-guard' ] && [ -x '$WORK/root/etc/egress-guard/install.sh' ]"
check "installed main ruleset has no active cgroup rule" "! grep -v '^[[:space:]]*#' '$WORK/root/etc/egress-guard/egress-guard.nft' | grep -q 'socket cgroupv2'"
check "installed allow script has cgroup path" "grep -q 'socket cgroupv2 level 2 \"system.slice/tailscaled.service\"' '$WORK/root/etc/egress-guard/allow-tailscaled'"
timer_line=$(grep -n '^systemd-run ' "$LOG" | head -1 | cut -d: -f1)
load_line=$(grep -n '^nft -f .*egress-guard.nft' "$LOG" | head -1 | cut -d: -f1)
fill_line=$(grep -n '^nft-fill-allow' "$LOG" | head -1 | cut -d: -f1)
cg_line=$(grep -n '^check-guard called' "$LOG" | head -1 | cut -d: -f1)
check "apply order: timer before load before fill before check-guard" "[ -n '$timer_line' ] && [ -n '$load_line' ] && [ -n '$fill_line' ] && [ -n '$cg_line' ] && [ $timer_line -lt $load_line ] && [ $load_line -lt $fill_line ] && [ $fill_line -lt $cg_line ]"
check "timer scheduled for 5min rollback" "grep -q 'systemd-run --collect --unit=egress-guard-rollback --on-active=5min .*install.sh rollback' '$LOG'"
check "apply never calls resolvectl" "! grep -q '^resolvectl' '$LOG'"

# --- confirm -----------------------------------------------------------
EGRESS_GUARD_ROOT="$WORK/root" "$WORK/src/install.sh" confirm > "$WORK/confirm.out" 2>&1
rc=$?
check "confirm exits 0" "[ $rc -eq 0 ]"
U="$WORK/root/etc/systemd/system"
check "confirm installs egress-guard.service and drop-ins" "[ -f '$U/egress-guard.service' ] && [ -f '$U/NetworkManager.service.d/60-egress-guard.conf' ] && [ -f '$U/systemd-networkd.service.d/60-egress-guard.conf' ] && [ -f '$U/tailscaled.service.d/60-egress-guard.conf' ]"
check "tailscaled drop-in runs allow-tailscaled as ExecStartPre" "grep -q 'ExecStartPre=/etc/egress-guard/allow-tailscaled' '$U/tailscaled.service.d/60-egress-guard.conf'"
check "no tunnel-dns units installed or referenced" "! ls '$U'/tunnel-dns* >/dev/null 2>&1 && ! grep -q 'tunnel-dns' '$LOG'"
en=$(grep -n '^systemctl enable egress-guard.service' "$LOG" | tail -1 | cut -d: -f1)
st=$(grep -n '^systemctl start egress-guard.service' "$LOG" | tail -1 | cut -d: -f1)
refill=$(grep -n '^nft-fill-allow' "$LOG" | tail -1 | cut -d: -f1)
chk2=$(grep -n '^check-guard called' "$LOG" | tail -1 | cut -d: -f1)
stp=$(grep -n '^systemctl stop egress-guard-rollback.timer' "$LOG" | tail -1 | cut -d: -f1)
check "confirm order: enable, start, refill, check, stop timer" "[ -n '$en' ] && [ -n '$st' ] && [ -n '$refill' ] && [ -n '$chk2' ] && [ -n '$stp' ] && [ $en -lt $st ] && [ $st -lt $refill ] && [ $refill -lt $chk2 ] && [ $chk2 -lt $stp ]"
check "confirm never calls resolvectl" "! grep -q '^resolvectl' '$LOG'"

# --- rollback ----------------------------------------------------------
EGRESS_GUARD_ROOT="$WORK/root" "$WORK/src/install.sh" rollback > "$WORK/rollback.out" 2>&1
rc=$?
check "rollback exits 0" "[ $rc -eq 0 ]"
check "rollback removes units and drop-ins" "[ ! -e '$U/egress-guard.service' ] && [ ! -e '$U/tailscaled.service.d/60-egress-guard.conf' ] && [ ! -e '$U/NetworkManager.service.d/60-egress-guard.conf' ] && [ ! -e '$U/systemd-networkd.service.d/60-egress-guard.conf' ]"
check "rollback deletes only the guard table" "grep -q '^nft delete table inet egress_guard' '$LOG'"
check "rollback never calls resolvectl" "! grep -q '^resolvectl' '$LOG'"
check "rollback output warns traffic may be direct" "grep -q '已撤销防护' '$WORK/rollback.out'"

echo
if [ $fail -eq 0 ]; then echo "install.sh logic test: ALL PASSED"; else echo "install.sh logic test: FAILURES"; fi
rm -rf "$WORK"
exit $fail
