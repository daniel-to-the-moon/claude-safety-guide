#!/bin/zsh
# Double-click entry for macOS Terminal. Runs the fail-closed preflight, then
# connects to the VM's official Claude Code over strict SSH. Never runs a host-side claude.
# The private config path defaults to ~/.config/claude-vm-launcher/config.json.
set -u
here="${0:A:h}"
config="${CLAUDE_VM_LAUNCHER_CONFIG:-$HOME/.config/claude-vm-launcher/config.json}"
/usr/bin/python3 "$here/launcher.py" run "$config"
exit_code=$?
if [ $exit_code -ne 0 ]; then
  echo
  echo "未启动 Claude Code（退出码 $exit_code）。按回车关闭窗口。"
  read -r _
fi
exit $exit_code
