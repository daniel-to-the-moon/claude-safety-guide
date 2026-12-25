#!/bin/bash
# 用法（root）：install.sh apply | confirm | rollback
#   apply     临时加载防护，5 分钟内没有 confirm 就自动撤销；此时重启也会恢复原状
#   confirm   从新的 SSH 会话确认一切正常后运行：取消自动撤销，并设为开机生效
#   rollback  撤销全部改动
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="${EGRESS_GUARD_ROOT:-}"   # 仅供测试
dir="$root/etc/egress-guard"
units="$root/etc/systemd/system"
timer=egress-guard-rollback
stop() { printf '停止：%s\n' "$1" >&2; exit 1; }
[[ $EUID -eq 0 ]] || stop '需要 root'

rollback() {
  systemctl disable --now tunnel-dns.timer 2>/dev/null || true
  systemctl disable egress-guard.service 2>/dev/null || true
  rm -f "$units"/egress-guard.service "$units"/tunnel-dns.{service,timer}
  rm -f "$units"/{tailscaled,NetworkManager,systemd-networkd}.service.d/60-egress-guard.conf
  systemctl daemon-reload
  nft delete table inet egress_guard 2>/dev/null || true
  resolvectl revert tailscale0 2>/dev/null || true
  printf '已撤销防护。流量现在可能直连，不要使用 Claude。\n'
}

case "${1:-}" in
  apply)
    for tool in nft tailscale resolvectl python3 systemd-run; do
      command -v "$tool" >/dev/null || stop "缺少 $tool"
    done
    tailscale status --json | python3 -c '
import json, sys
state = json.load(sys.stdin)
sys.exit(0 if (state.get("ExitNodeStatus") or {}).get("Online") is True else 1)' || stop '没有选中在线的出口节点，先完成 Tailscale 配置'
    install -d -m 755 "$dir"
    install -m 644 "$here/egress-guard.nft" "$dir/"
    install -m 755 "$here"/{allow-tailscaled,tunnel-dns,check-guard,install.sh} "$dir/"
    systemctl stop "$timer.timer" 2>/dev/null || true
    # 先安排自动撤销，再加载规则。
    systemd-run --collect --unit="$timer" --on-active=5min "$dir/install.sh" rollback
    nft -f "$dir/egress-guard.nft"
    "$dir/allow-tailscaled"
    "$dir/tunnel-dns"
    "$dir/check-guard" || { rollback; stop '防护检查未通过，已撤销'; }
    printf '防护已临时生效。5 分钟内从新的 SSH 会话检查，再运行 confirm；否则自动撤销。\n'
    ;;
  confirm)
    nft list table inet egress_guard >/dev/null 2>&1 || stop '防护没有加载，先运行 apply'
    "$dir/check-guard" || stop '防护检查未通过'
    install -d "$units"/{tailscaled,NetworkManager,systemd-networkd}.service.d
    install -m 644 "$here"/{egress-guard.service,tunnel-dns.service,tunnel-dns.timer} "$units/"
    for unit in NetworkManager systemd-networkd; do
      printf '[Unit]\nRequires=egress-guard.service\nAfter=egress-guard.service\n' > "$units/$unit.service.d/60-egress-guard.conf"
    done
    printf '[Unit]\nRequires=egress-guard.service\nAfter=egress-guard.service\n[Service]\nExecStartPre=/etc/egress-guard/allow-tailscaled\n' \
      > "$units/tailscaled.service.d/60-egress-guard.conf"
    systemctl daemon-reload
    systemctl enable egress-guard.service tunnel-dns.timer
    # 启动服务会重新加载规则并清空 tailscaled 的放行，所以必须先启动、再放行、最后启动定时器。
    systemctl start egress-guard.service
    "$dir/allow-tailscaled"
    systemctl start tunnel-dns.timer
    "$dir/check-guard" || stop '防护检查未通过；自动撤销仍然有效'
    systemctl stop "$timer.timer"
    printf '已设为开机生效。请重启一次，再运行 %s/check-guard。\n' "$dir"
    ;;
  rollback)
    # 由定时器触发时不能停掉自己；手动撤销时取消定时器。
    systemctl stop "$timer.timer" 2>/dev/null || true
    rollback
    ;;
  *) stop '用法：install.sh apply | confirm | rollback' ;;
esac
