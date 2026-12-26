# Windows 10 + VirtualBox Ubuntu + Tailscale Exit Node：实际部署记录

本文记录一套已实际操作的远程 Linux 环境，供后续维护和复现参考。它是**特定环境的部署案例**，不是通用安装脚本，也不代表仓库现有 Ubuntu 防护脚本已在该环境部署。

> **隐私与安全：**本文刻意不记录真实公网 IP、Tailscale 地址、设备名、用户名、邮箱、节点 ID、AWS 实例标识、密钥或授权链接。命令中的尖括号内容均为使用者应在本机确认后替换的占位符。不要把真实配置、完整诊断输出或截图直接提交到公开仓库。

## 1. 目标架构

- **Windows 宿主机：**Windows 10 Pro，x64，Build 19044；安装 Tailscale，作为远程管理入口。
- **虚拟化：**VirtualBox 7.2.24。
- **Linux 虚拟机：**Ubuntu 24.04；运行 Tailscale 和 OpenSSH Server。
- **出口节点：**Amazon Lightsail 上的 Amazon Linux 2023 实例，部署于 Malaysia 区域，作为 Tailscale Exit Node。
- **远程管理路径：**Windows 宿主机 → Tailscale → Ubuntu VM 的 Tailscale 地址 → SSH。
- **VM 出网路径：**Ubuntu VM → Tailscale Exit Node → AWS 出口。

Windows 宿主机与 Ubuntu VM 是两个独立的 Tailnet 设备。VM 选择 Exit Node 不等于 Windows 宿主机也选择该 Exit Node；VM 的防护也不保护 Windows 宿主机自身流量。

## 2. 已完成的安装与配置

### 2.1 Windows 宿主机

环境为 Windows 10 Pro x64，OS Build 19044。

初次安装 Tailscale MSI 时，安装未能正常完成。检查发现 Windows 的 IP Helper 服务 `iphlpsvc` 被禁用。经管理员 PowerShell 将其设为自动启动并启动服务后，Tailscale 安装成功：

```powershell
Set-Service -Name iphlpsvc -StartupType Automatic
Start-Service -Name iphlpsvc
Get-Service -Name iphlpsvc
```

验收记录：
- `iphlpsvc` 状态为 Running，启动类型为 Automatic。
- Windows 的 Tailscale 服务状态为 Running。
- Windows 设备成功加入原有 Tailnet，并能看到其他节点。
- Tailscale CLI 可通过安装目录下的绝对路径调用；当前案例没有把它加入 PATH。不要假设 `tailscale` 命令已能在任意 PowerShell 目录直接使用。

如果需要检查安装路径，可在本机执行只读命令：

```powershell
Get-ChildItem "C:\Program Files\Tailscale"
Get-Service -Name Tailscale
```

### 2.2 Ubuntu VM 与 SSH

Ubuntu 24.04 VM 已安装 Tailscale，并加入同一 Tailnet。OpenSSH Server 已安装、启用并运行，监听 TCP 22。

启用 SSH 服务的参考命令：

```bash
sudo systemctl enable --now ssh
systemctl is-active ssh
systemctl is-enabled ssh
sudo ss -tlnp | grep ':22'
```

Windows PowerShell 成功通过 Ubuntu VM 的 Tailscale 地址登录：

```powershell
ssh <Ubuntu 用户名>@<Ubuntu VM 的 Tailscale IPv4>
```

这证明当时 Windows 到 Ubuntu 的 Tailscale SSH 管理路径可用。它不代表公网 SSH 已开放；本案例没有要求把 SSH 端口映射到公网。

曾观察到 Windows 到 Ubuntu 的 Tailscale Ping 先经过 DERP 中继，之后出现 direct 连接。DERP 的地理位置或延迟不等于 Exit Node 的公网出口位置，也不能代替出口验证。

### 2.3 Ubuntu VM 选择 AWS Exit Node

Ubuntu VM 选择已授权的 AWS Malaysia Exit Node。示例命令如下，必须替换为当前 Tailnet 中实际授权的节点地址：

```bash
sudo tailscale set --exit-node=<Exit Node 的 Tailscale IPv4>
tailscale status
```

本案例已验证：
- `ip route get 1.1.1.1` 显示该 IPv4 目标使用 `tailscale0`，并命中 Tailscale 策略路由表。
- `tailscale status` 中可见 Exit Node。
- 从 Ubuntu VM 发起的 IPv4 公网查询返回 AWS Exit Node 的公网出口；两个 GeoIP 查询服务均将该出口识别为 Malaysia，ASN 归属 Amazon。
- 该结果只证明当时该 VM、该 IPv4 请求的路径。GeoIP 数据库可能不同，不能保证所有网站、账户风控系统或服务都将出口识别为 Malaysia，也不代表真实所在地发生变化。

隐私安全的复测方式：

```bash
curl -4 --fail --silent --show-error --max-time 15 https://api.ipify.org
```

输出会包含真实公网 IP，不要将结果贴到公开 Issue、PR、日志或截图中。

## 3. AWS Exit Node 侧的现状与边界

AWS 节点为 Amazon Linux 2023，运行 Tailscale，并作为 Exit Node 提供 IPv4 出口。

当前实例上已有独立的 nftables 转发保护表（名称和规则细节不在公开文档中）。该规则集的 FORWARD 链采用默认拒绝策略，并已按授权为这台 Ubuntu VM 增加 IPv4 转发及回程许可；规则文件已持久化，并有本地备份。

**维护边界：**
- 本案例只记录已完成的 Ubuntu VM IPv4 转发授权。
- 不要因为阅读本文而重启、停止、禁用或重建 AWS 防火墙服务。
- 不要执行 AWS 节点上的通用 apply 脚本，也不要清空现有 nftables/iptables 规则。
- AWS 实例的 IPv6 forwarding 必须保持关闭；本案例没有配置 IPv6 Exit Node。
- AWS 节点上的 FORWARD 防护与 Ubuntu VM 本机 OUTPUT Kill Switch 是两种不同的控制点，不能互相替代。

如需后续变更 AWS 规则，应先检查当前规则、备份、维护窗口、独立救援入口和回滚步骤，并取得明确授权。

## 4. Ubuntu VM 当前网络观测

### 4.1 IPv4 路由

Ubuntu VM 的 IPv4 公网目标通过 Tailscale 策略路由表，接口为 `tailscale0`。普通网络接口是 VirtualBox NAT 网卡（本案例接口名为 `enp0s3`）。

可用以下只读命令复核：

```bash
ip -4 rule
ip -4 route show table 52
ip -4 route get 1.1.1.1
```

路由输出可能包含设备地址和 Tailnet 信息，公开分享前必须脱敏。

### 4.2 IPv6

当前 Ubuntu VM 的 IPv6 公网连通性**未通过验收**。执行 IPv6 公网地址查询时连接超时：

```bash
curl -6 --connect-timeout 5 https://api64.ipify.org
```

当时的策略路由查询显示 IPv6 公网目标选择 `tailscale0`；但普通主路由表仍存在 VirtualBox NAT 网卡的 IPv6 默认路由。VM 的 `enp0s3` 有 ULA 和 link-local IPv6 地址，没有观察到 global 公网 IPv6 地址。

因此：
- 只能记录为“本次 IPv6 公网查询超时 / IPv6 公网出口未验证”。
- 不得把超时解释为已经证明 IPv6 无泄漏或断线时 IPv6 一定被阻断。
- 不要为了让 IPv6 查询成功而开启 AWS IPv6 forwarding，或自行配置 IPv6 Exit Node。
- 需要单独设计和验证 IPv6 断线保护。

### 4.3 DNS

当时 `resolvectl status` 显示：
- `tailscale0` 使用 Tailscale DNS 地址。
- VirtualBox NAT 接口 `enp0s3` 也保留 DNS 服务器配置。
- 对示例域名的 `resolvectl query` 结果显示查询数据来自 `tailscale0`。

这说明该次系统解析查询经 Tailscale 链路取得结果，但不足以证明所有应用、浏览器、DoH、直接 DNS 请求或故障状态都不会绕过隧道。DNS 全面防泄漏尚未验收。

## 5. 当前尚未部署的 Ubuntu 本机 Kill Switch

**Ubuntu VM 当前没有独立的 OUTPUT 默认拒绝 Kill Switch。**

已检查的 nftables 规则主要包含 Tailscale 自动管理的 `ts-input`、`ts-forward` 等链；未发现已部署的独立 OUTPUT 默认拒绝保护链。不能把 Tailscale 已连接、Exit Node 可用或路由表指向 `tailscale0` 当作 Kill Switch 验收。

后续如设计 Ubuntu 本机出站保护，必须：
1. 使用独立 nftables table，避免修改或清空 Tailscale 自动管理的表和链。
2. 明确区分普通应用流量与 `tailscaled` 的底层控制/DERP 连接。守护进程通过普通 NAT 网卡建立底层连接是隧道工作的必要部分，不能简单封锁该网卡全部出站流量。
3. 审查 DNS、DHCP、回环、已建立连接、SSH 管理会话、接口变化和启动时序。
4. 先提供规则审查、语法检查、临时加载、独立本地恢复和自动回滚方案；在可接触 VM 控制台的前提下分阶段验收。
5. 只有在 IPv4、IPv6、DNS、SSH、Tailscale 重连及故障状态均按定义完成测试后，才可描述已覆盖的保护范围。

### 与仓库现有脚本的区别

`host/ubuntu/install.sh`、`egress-guard.nft`、`allow-tailscaled`、`egress-guard.service` 和 `tunnel-dns.*` 属于仓库现有的 Ubuntu 本机出站保护方案。它们不是 AWS Exit Node 的 FORWARD 规则。

本次实际部署**没有运行** `sudo ./install.sh apply`，也没有安装或启用仓库中的 egress-guard / tunnel-dns 服务。该脚本可能更改 Ubuntu 本机 OUTPUT 防火墙、DNS 和 systemd 配置，不能未经适配、审查和明确授权就直接套用到本案例。

## 6. 远程连接与电源状态

已验证 Windows 宿主机可通过 Tailscale SSH 登录 Ubuntu VM。以下状态需要区分：

- Ubuntu 锁屏、用户退出登录或关闭 SSH 客户端，不会自动停止仍在运行的 VM。
- Ubuntu VM suspend、关机，或 Windows 宿主机睡眠、关机、重启时，远程连接会中断。
- 本案例尚未确认已禁用 Ubuntu 自动睡眠；也尚未确认 Windows 宿主机已设置为接通电源时永不睡眠。
- 尚未验收 Windows 重启后 VirtualBox VM 是否自动启动、是否无需登录 Windows 桌面即可恢复 SSH。

曾建议在 Ubuntu 上禁用 sleep/suspend/hibernate targets，但这只是建议，不应记为已执行：

```bash
sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
```

执行电源设置前应确认使用者需要的行为，并记录如何恢复原设置。

## 7. 已验证 / 未验证状态表

| 项目 | 当前记录 |
| --- | --- |
| Windows 10 Tailscale 安装及服务 | 已验证 |
| Windows 与 Ubuntu VM 加入同一 Tailnet | 已验证 |
| Windows → Ubuntu VM Tailscale SSH | 已验证 |
| Ubuntu VM 选择 AWS Exit Node | 已验证 |
| Ubuntu VM 的 IPv4 出口经 AWS，GeoIP 识别为 Malaysia | 已验证（仅当时 IPv4 请求） |
| IPv4 公网目标策略路由 | 已验证 |
| 单次系统 DNS 查询经 `tailscale0` | 已观察；不代表全面无泄漏 |
| IPv6 公网出口 | 未验证；查询超时 |
| IPv6 断线保护 | 未验证 |
| 所有应用的 DNS 防泄漏 | 未验证 |
| Ubuntu 本机 OUTPUT Kill Switch | 尚未配置 |
| Tailscale 断开、Exit Node 故障时 fail-closed | 未验证 |
| Windows 重启后 VM 自动启动及远程恢复 | 未验证 |
| Ubuntu / Windows 自动睡眠设置 | 未确认完成 |
| Claude Code 安装与登录 | 尚未开始 |

## 8. 后续建议顺序

1. 保持现有 AWS IPv4 转发规则不变，先归档当前脱敏配置与只读检查结果。
2. 为 Ubuntu VM 设计独立的本机出站保护；在实施前审查规则与回滚路径，不直接运行未经适配的仓库脚本。
3. 在本地 VirtualBox 控制台可用的情况下，先临时加载并测试 IPv4、IPv6、DNS、SSH、Tailscale 底层连接和断线行为。
4. 验收通过后再决定是否持久化规则，并测试 VM 重启后的启动顺序。
5. 单独确认 Windows 宿主机和 Ubuntu VM 的电源、自动启动策略。
6. 网络保护范围和实际使用环境验收完成后，再安装 Claude Code，并由使用者本人完成登录。

**当前结论：** Windows → Ubuntu 的远程管理路径和 Ubuntu → AWS Exit Node 的 IPv4 出口已经有实际成功证据；IPv6、全面 DNS 防泄漏和 Ubuntu 本机 Kill Switch 仍未验收。不要将这套环境描述为已经实现全面防泄漏。
