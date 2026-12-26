#!/bin/bash
# 用法（root）：install.sh apply | confirm | rollback
#   apply     临时加载防护，5 分钟内没有 confirm 就自动撤销；此时重启也会恢复原状
#   confirm   从新的 SSH 会话确认一切正常后运行：取消自动撤销，并设为开机生效
#   rollback  撤销全部改动
#
# v2 说明：
# - 规则表 egress_guard 不包含 tailscaled 的 cgroup 规则（nft 1.0.9 在加载时
#   校验 cgroup 路径，开机早期该 cgroup 可能还不存在），加载后由
#   allow-tailscaled 写入 underlay_tailscaled 链；tailscaled.service 的
#   ExecStartPre 也会在每次启动时重新写入。
# - v2 不修改 DNS（不再使用 tunnel-dns / resolvectl）。
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="${EGRESS_GUARD_ROOT:-}"   # 仅供测试
dir="$root/etc/egress-guard"
units="$root/etc/systemd/system"
timer=egress-guard-rollback
stop() { printf '停止：%s\n' "$1" >&2; exit 1; }
[[ $EUID -eq 0 ]] || stop '需要 root'

rollback() {
  systemctl disable --now egress-guard.service 2>/dev/null || true
  rm -f "$units"/egress-guard.service
  rm -f "$units"/{tailscaled,NetworkManager,systemd-networkd}.service.d/60-egress-guard.conf
  systemctl daemon-reload
  nft delete table inet egress_guard 2>/dev/null || true
  printf '已撤销防护。流量现在可能直连，不要使用 Claude。\n'
}

case "${1:-}" in
  apply)
    for tool in nft tailscale python3 systemd-run; do
      command -v "$tool" >/dev/null || stop "缺少 $tool"
    done
    tailscale status --json | python3 -c '
import json, sys
state = json.load(sys.stdin)
sys.exit(0 if (state.get("ExitNodeStatus") or {}).get("Online") is True else 1)' || stop '没有选中在线的出口节点，先完成 Tailscale 配置'
    install -d -m 755 "$dir"
    install -m 644 "$here/egress-guard.nft" "$dir/"
    install -m 755 "$here"/{allow-tailscaled,check-guard,install.sh} "$dir/"
    systemctl stop "$timer.timer" 2>/dev/null || true
    # 先安排自动撤销，再加载规则。
    systemd-run --collect --unit="$timer" --on-active=5min "$dir/install.sh" rollback
    nft -f "$dir/egress-guard.nft"
    # 主规则加载后 underlay_tailscaled 链为空；这里写入 tailscaled 例外。
    "$dir/allow-tailscaled"
    "$dir/check-guard" || { rollback; stop '防护检查未通过，已撤销'; }
    printf '防护已临时生效。5 分钟内从新的 SSH 会话检查，再运行 confirm；否则自动撤销。\n'
    ;;
  confirm)
    nft list table inet egress_guard >/dev/null 2>&1 || stop '防护没有加载，先运行 apply'
    "$dir/check-guard" || stop '防护检查未通过'
    install -d "$units"/{tailscaled,NetworkManager,systemd-networkd}.service.d
    install -m 644 "$here/egress-guard.service" "$units/"
    for unit in NetworkManager systemd-networkd; do
      printf '[Unit]\nRequires=egress-guard.service\nAfter=egress-guard.service\n' > "$units/$unit.service.d/60-egress-guard.conf"
    done
    # tailscaled 启动时在自己的 cgroup 内重新写入例外（此时 cgroup 路径已存在）。
    printf '[Unit]\nRequires=egress-guard.service\nAfter=egress-guard.service\n[Service]\nExecStartPre=/etc/egress-guard/allow-tailscaled\n' \
      > "$units/tailscaled.service.d/60-egress-guard.conf"
    systemctl daemon-reload
    systemctl enable egress-guard.service
    # 启动服务会重新加载规则并清空 underlay_tailscaled，所以必须先启动、再放行、最后检查。
    systemctl start egress-guard.service
    "$dir/allow-tailscaled"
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
