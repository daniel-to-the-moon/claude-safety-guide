# Claude Code 隔离启动器（阶段 2：预检与失败关闭）

**通用启动器状态：已有单元测试，尚未在真实 VM 上验证。** 它在宿主终端里运行一组只读预检，全部通过后用严格 SSH 连接 Lima VM，在 VM 内启动官方 Claude Code。任何一项失败、超时或状态未知都会阻止启动。预检是**启动时快照**，不是运行期强制保护；DNS、断线不回落和数据面默认阻断必须由 VM 内防火墙保证，并按 [验收清单](../docs/claude-code-launcher-requirements.md) 单独实测（阶段 3、4）。

**使用前提：使用者本人实际位于 [Claude 支持地区](https://www.anthropic.com/supported-countries)。** 本工具不用于、也不能绕过服务条款或地区限制。

只需 macOS 自带的 `/usr/bin/python3`（3.6+ 标准库）、`ssh`、`ssh-keygen` 和 `limactl`。不需要 Xcode。

## 两个启动入口怎么选

| | 桌面快捷方式 | 通用启动器 |
| --- | --- | --- |
| 文件 | [`虚拟Claude终端.command.example`](虚拟Claude终端.command.example) | [`launcher.py`](launcher.py) 和 [`Claude Code (VM).command`](Claude%20Code%20(VM).command) |
| 适合 | 日常使用 | 需要更严格的启动前检查 |
| VM 没开或 SSH 卡住 | 说明原因，同意后启动或重启 | 停止，由你自行处理 |
| 出口没有响应 | 重试约 2 分钟 | 立即停止 |
| 防护检查 | 服务状态，并实测 IPv4 直连会被拦住 | 只看服务状态 |
| 出口检查 | 一个服务，核对 IPv4 和地区 | 两个服务核对 IPv4，并检查选中的出口节点和 IPv6 |
| SSH 主机密钥 | 沿用 Lima 生成的配置，不强制核对 | 强制核对 |
| 共享目录检查 | 没有 | 有 |
| 验证情况 | 16 项模拟测试，一台真实 Mac 上用过 | 42 项模拟测试，未在真实 VM 上验证 |

两者都只检查启动那一刻，都不能证明使用中断线时流量不会绕过出口，见 [#15](https://github.com/daniel-to-the-moon/claude-safety-guide/issues/15)。桌面快捷方式的配置和用法见 [Lima 操作案例](../docs/lima-claude-code.md#2-打开终端快捷方式)。以下内容只针对通用启动器。

## 预检顺序

| 阶段 | 检查内容 | 不通过时 |
| --- | --- | --- |
| host-key | 启动器专用 known_hosts 存在、非他人可写、含该 VM 主机密钥 | 阻止；不会自动接受新密钥 |
| vm | `limactl list --json` 中该 VM 唯一存在且为 Running | 阻止；**不会**自动启动 VM |
| ssh | 严格 SSH（`-F /dev/null`、`StrictHostKeyChecking=yes`、`BatchMode`、无转发）能连上 | 阻止 |
| mounts | VM 内没有 virtiofs/9p/sshfs/nfs/cifs 挂载 | 阻止；默认不共享宿主文件 |
| protection | 配置的 systemd 保护服务为 active | 阻止；这只是自报状态 |
| tailscale | Tailscale 运行中，选中的出口节点在线且是预期节点 | 阻止 |
| ipv4-exit | 两个独立查询服务返回的 IPv4 出口都等于预期地址 | 阻止；不打印实际地址 |
| ipv6-exit | VM 内 IPv6 连接无法建立（curl 7/28 且没有连上任何对端） | 阻止；DNS、TLS、HTTP 或 SSH 错误等无法判断的结果同样阻止 |
| claude | VM 内能找到官方 `claude` | 阻止 |

所有远程命令都是代码里的常量，配置值不会拼进远程命令。宿主上永远不会执行 `claude`。

## 配置

在仓库之外创建本机私有配置 `~/.config/claude-vm-launcher/config.json`，权限 600。字段全部必填，不能有多余或重复字段。以下均为虚构示例值：

```json
{
  "vm": "example-vm",
  "ssh_host": "192.0.2.2",
  "ssh_user": "example",
  "ssh_port": 22,
  "expected_exit_ip": "<预期公网 IPv4 字面量>",
  "exit_node_ip": "100.64.0.1",
  "known_hosts": "/Users/<你>/.config/claude-vm-launcher/known_hosts",
  "identity_file": "/Users/<你>/.lima/_config/user",
  "protection_unit": "egress-guard.service",
  "user_in_supported_region": true
}
```

- `ssh_host`、`exit_node_ip`、`expected_exit_ip` 只接受 IP 字面量，不做 DNS 解析；`expected_exit_ip` 必须是公网 IPv4。
- `identity_file` 是登录 VM 用的私钥路径。Lima 默认把自己的密钥放在 `~/.lima/_config/user`；启动器只用这一把（`IdentitiesOnly=yes`），不读取 ssh-agent 或 `~/.ssh/config`。
- `protection_unit` 是 VM 内实现默认阻断的 systemd 服务名，由你自行建立和验证。
- `user_in_supported_region` 必须是 `true`，表示你确认上面的使用前提。

### 固定 VM 主机密钥

Lima 生成的 ssh 配置默认关闭主机密钥校验，所以启动器不使用 `limactl shell`，而是用自己的 known_hosts。首次固定时，请在 VM **内部**查看主机密钥指纹（`ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`），与宿主上 `ssh-keyscan -t ed25519 -p <端口> <地址>` 得到的指纹核对一致后，再写入该 known_hosts 并 `chmod 600`。之后密钥变化一律阻止启动。

### 宿主目录挂载

Lima 默认模板会把宿主家目录只读挂进 VM。启动器检测到任何共享挂载都会阻止。移除挂载需要修改 VM 配置并重启 VM，请在确认影响后自行操作。

## 使用

```sh
python3 launcher.py check ~/.config/claude-vm-launcher/config.json   # 只预检，不启动
python3 launcher.py run   ~/.config/claude-vm-launcher/config.json   # 预检通过后进入 VM 内 Claude Code
python3 -m unittest discover -s tests -v                              # 单元测试
```

也可以双击 `Claude Code (VM).command`，它在系统终端里执行 `run`。配置路径可用环境变量 `CLAUDE_VM_LAUNCHER_CONFIG` 覆盖。首次运行若被 Gatekeeper 拦截，可在 Finder 中右键选择“打开”。

退出码：0 预检通过（check 模式），1 已阻止，2 参数错误。`run` 通过后进程被 `ssh` 取代，退出码即会话退出码。断线后不会自动重连或重放请求。

登录 Claude Code 时会出现授权链接。如果在宿主浏览器里打开，这一步走的是宿主网络，请先确认该浏览器的出口。启动器不读取、不打印任何账号信息或凭据。

## 测试覆盖与未覆盖

单元测试用假命令执行器覆盖：配置缺失、FIFO、重复字段、注入字符串、缺少地区确认；known_hosts 缺失、权限过宽、无条目；VM 不存在、停止、输出异常、`limactl` 未安装；SSH 失败与超时；存在共享挂载；保护服务未运行；Tailscale 停止、未选出口、出口离线、出口不符、输出异常；IPv4 出口不符、查询失败、返回非 IP；IPv6 有出口、连上后报错、结果无法判断；VM 内无 Claude Code；意外异常。每种情况都断言没有发起启动。

**未覆盖**：真实 Lima VM、真实 SSH 和 Tailscale、DNS 泄漏、断线不回落、预检与连接之间的网络变化（TOCTOU）、真实 Claude 登录与请求。这些属于阶段 3（隔离集成测试）和阶段 4（经授权的真实环境实测）。

## 卸载

删除本目录、私有配置目录 `~/.config/claude-vm-launcher/` 即可。启动器不修改任何系统、SSH、VM 或网络配置。
