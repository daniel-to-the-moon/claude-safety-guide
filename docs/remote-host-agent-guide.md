# 用 Mac 远程操作另一台电脑上的 Claude Code：给 agent 的部署流程

目标：Mac 只负责显示和输入，Claude Code 在另一台电脑（现为 Windows 10）上运行。

**状态：方案和脚本，尚未在真实的独立主机上完整部署过。** 防护脚本只在隔离的网络环境里测过加载、确认和撤销；路线 B、C 的 Windows 命令没有实际运行过；真实结果要按[验收](#5-验收)逐项记录。

> 仅供本人实际位于 [Claude 支持地区](https://support.claude.com/en/articles/8461763-where-can-i-access-claude)、使用本人账户和已授权网络的用户。固定出口不改变实际所在地。

## 选哪条路

| | A. 清空后装 Ubuntu | B. 直接用 Windows | C. Windows 里的 Ubuntu 虚拟机 |
| --- | --- | --- | --- |
| 适合 | 电脑专门给 Claude Code 用（首选） | 只要远程操作，不要求出口防护 | **Windows 要照常使用**，又需要出口防护 |
| 远程 | SSH，不受 Windows 更新影响 | 可以，但官方说明 Windows 远程主机测试较少 | SSH 直接进虚拟机；Windows 睡眠或重启时断开 |
| 出口防护 | 用本仓库的[防护脚本](../host/ubuntu/) | **本仓库没有可用的防护**；不要当作已隔离 | 同一套脚本，只保护虚拟机，不保护 Windows |
| 代价 | **清空整块硬盘** | 可能因更新、休眠而断开 | 占用内存和磁盘；Hyper-V 可能影响其他虚拟机软件 |

不建议双系统：远程时没法选择进入哪个系统。也不建议先用 WSL2：远程访问、开机自启和防护都要另外设计。

## 给 agent 的规则

1. 每一步先说明要做什么，做完给出检查结果。失败就停，不要换办法绕过。
2. 遇到 **【必须问人】**，停下来等使用者明确同意。之前的同意不能沿用到新的步骤。
3. 不索取、读取、显示或保存密码、验证码、令牌、私钥和登录链接。登录由使用者本人完成。
4. 不关闭 Windows Defender、系统防火墙、BitLocker 或安全启动来“解决”问题。
5. 不把 SSH 端口映射到公网。
6. 不把真实 IP、主机名、用户名、账号写进公开仓库。
7. 防护检查没通过之前，不在新主机上登录或运行 Claude Code。

## 路线 A：装 Ubuntu

### 1. 在 Windows 上准备（Windows 上的 agent）

先做只读检查，把结果告诉使用者：

```powershell
Get-ComputerInfo -Property OsName,OsVersion,CsTotalPhysicalMemory,CsProcessors,BiosFirmwareType
Get-PSDrive -PSProvider FileSystem
Get-PhysicalDisk | Select-Object MediaType,Size,HealthStatus
Get-NetAdapter -Physical | Select-Object InterfaceDescription,Status
manage-bde -status   # 需要管理员；失败就请使用者自己确认
```

- 官方要求 4 GB 以上内存。有 8 GB 以上装 Ubuntu 桌面版，方便在主机上登录授权；只有 4 GB 装服务器版。
- 优先用有线网络。

然后：

1. **【必须问人】** 列出需要备份的内容（文档、照片、浏览器书签和密码、软件授权、BitLocker 恢复密钥），请使用者自己确认**已经备份并能在另一台设备上打开**。agent 不能代替判断。
2. 从 [Ubuntu 官网](https://ubuntu.com/download)下载 Ubuntu 24.04 LTS 的 AMD64 镜像，并从 <https://releases.ubuntu.com/noble/> 取得 `SHA256SUMS`，核对 `Get-FileHash <文件> -Algorithm SHA256` 的结果。不一致就删除重下，不要继续。
3. **【必须问人】** 制作安装 U 盘会清空 U 盘。说出 U 盘的名称和容量，得到确认后再做。
4. 告诉使用者怎样从 U 盘启动：设置 → 恢复 → 高级启动，或开机时按该品牌的启动键。

**Windows 上的 agent 到此结束。** 它不能给自己所在的系统重装，也不要尝试用命令删除分区。

### 2. 安装系统（使用者在那台电脑前操作）

1. **【最后确认】** 从 U 盘启动，选“试用”可先检查网络和硬件。确认备份无误后再选“清除磁盘并安装”。
2. 如果要沿用旧环境的对话记录，用户名和家目录最好与原来的虚拟机一致。
3. 安装后更新系统，并安装所需软件：

   ```sh
   sudo apt update && sudo apt full-upgrade -y
   sudo apt install -y openssh-server git curl nftables tmux python3 rsync
   ```

4. 按 [Tailscale 官方说明](https://tailscale.com/download/linux)安装 Tailscale，由本人登录并选择已授权的出口节点：

   ```sh
   sudo tailscale up --accept-dns=false
   sudo tailscale set --exit-node=<出口节点的 Tailscale 地址> --exit-node-allow-lan-access=true
   tailscale status
   ```

   `allow-lan-access` 让局域网 SSH 的回复不进隧道；没有它，从局域网连不上。

**这时还没有防护，不要登录 Claude。**

### 3. 设置 SSH

1. 在 Mac 上生成专用密钥，私钥只留在 Mac：

   ```sh
   ssh-keygen -t ed25519 -f ~/.ssh/claude_host
   ```

2. 把 `claude_host.pub` 的内容加到主机的 `~/.ssh/authorized_keys`，权限 600。
3. 在**主机屏幕上**运行 `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`，与 Mac 首次连接时显示的指纹核对，一致才接受。
4. 在 Mac 的 `~/.ssh/config` 加入（地址用局域网地址或主机的 Tailscale 地址）：

   ```text
   Host claude-host
     HostName <主机地址>
     User <主机用户名>
     IdentityFile ~/.ssh/claude_host
     IdentitiesOnly yes
     ServerAliveInterval 15
     ServerAliveCountMax 4
   ```

5. 确认 `ssh claude-host` 能用密钥登录，**保持这个窗口不关**，再在主机上关闭密码登录：

   ```sh
   printf 'PasswordAuthentication no\nKbdInteractiveAuthentication no\nPermitRootLogin no\n' |
     sudo tee /etc/ssh/sshd_config.d/00-claude-host.conf
   sudo sshd -t && sudo systemctl reload ssh
   ```

   另开窗口确认还能登录。登录不了，就用没关的窗口删掉这个文件并重新加载。

6. 关闭自动休眠，并在 BIOS 中设置断电恢复后自动开机（如果有）：

   ```sh
   sudo systemctl mask sleep.target suspend.target hibernate.target hybrid-sleep.target
   ```

从这里起，使用者可以让另一台已受保护的电脑上的 agent 通过 SSH 继续操作，不必在新主机上先登录 Claude。

### 4. 加载出口防护

防护会拒绝所有不经过出口的流量：普通网卡只放行 Tailscale、SSH 回复和 DHCP，IPv6 全部拦截。**主机也不能再主动访问局域网里的打印机、NAS 等设备。**

**【必须问人】** 确认使用者能接触到那台电脑的屏幕和键盘，并且没有正在运行的任务。然后在主机上：

```sh
git clone https://github.com/daniel-to-the-moon/claude-safety-guide.git
cd claude-safety-guide/host/ubuntu
sudo ./install.sh apply
```

`apply` 只临时生效，5 分钟内不确认就自动撤销。在这 5 分钟内，从 Mac **新开**一个 SSH 窗口检查：

```sh
ssh claude-host '/etc/egress-guard/check-guard && curl -4fsS --max-time 10 https://1.1.1.1/cdn-cgi/trace | grep -E "^(ip|loc)="'
```

- 新 SSH 能连上、防护检查显示“通过”、出口地址和地区符合预期：运行 `sudo ./install.sh confirm`，设为开机生效。
- 任何一项不对：不要 `confirm`，等它自动撤销，或运行 `sudo ./install.sh rollback`。

`rollback` 之后流量可能直连，必须先停止使用 Claude。

### 5. 验收

重启主机，再逐项记录“通过 / 不通过 / 未验证”：

- [ ] 重启后不用登录桌面，Mac 就能通过 SSH 连上。
- [ ] `/etc/egress-guard/check-guard` 通过。
- [ ] 连续 3 次出口地址和地区符合预期。
- [ ] `apt update` 和 DNS 解析正常。
- [ ] `systemctl is-active egress-guard tailscaled tunnel-dns.timer` 都是 `active`。
- [ ] 断开出口、停止 Tailscale、换网络时是否直连：按 [#15](https://github.com/daniel-to-the-moon/claude-safety-guide/issues/15) 另行测试。没测就写“未验证”。

### 6. 安装和使用 Claude Code

1. 按[官方说明](https://code.claude.com/docs/en/setup)安装，再由本人登录。需要浏览器授权时，用主机桌面里的浏览器，它也走同一个出口。

   ```sh
   curl -fsSL https://claude.ai/install.sh | bash
   ```

2. **终端方式（推荐，Claude 的流量都走主机的出口）**。先检查防护，再进入 tmux；Mac 断线或合上盖子，任务会继续：

   ```sh
   ssh -t claude-host '/etc/egress-guard/check-guard && tmux new -A -s claude "$HOME/.local/bin/claude"'
   ```

3. **桌面版方式**：在 Mac 的 Claude 桌面版里选 Code → 环境选择 → Add SSH connection，填 `claude-host`，见[官方说明](https://code.claude.com/docs/en/desktop-ssh)。主机上的 Claude Code 走主机出口，但**桌面版自己的登录和聊天走 Mac 的网络**，而且不会先运行防护检查。

现有的 Mac 快捷方式只适用于 Lima 虚拟机，还不支持独立主机。

### 7. 迁移和退回

- 项目优先用 Git 迁移。对话记录在 `~/.claude/projects/`，可用 `rsync` 复制；它按目录路径对应，家目录或项目路径变了就接不上原对话。
- **不要复制 `~/.claude/.credentials.json`**，在新主机上重新登录。
- 新主机稳定使用一两周之前，保留原来的虚拟机，出问题随时退回。
- **【必须问人】** 删除旧虚拟机前，再次确认数据都已迁移。

## 路线 B：保留 Windows

只解决“从 Mac 远程操作”，**没有出口防护**。需要出口防护就走路线 A。

1. 确认 Windows 10 是 1809 或更新版本，并已登记[延长安全更新](https://www.microsoft.com/en-us/windows/extended-security-updates)；个人版到 2027-10-12 为止。
2. **【必须问人】** 用管理员 PowerShell 安装 SSH 服务，见[微软说明](https://learn.microsoft.com/en-us/windows-server/administration/openssh/openssh_install_firstuse)：

   ```powershell
   Get-WindowsCapability -Online | Where-Object Name -like 'OpenSSH.Server*'
   Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
   Start-Service sshd
   Set-Service -Name sshd -StartupType Automatic
   Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' | Select-Object Enabled,Profile
   ```

   只在“专用”网络上允许连接，不做路由器端口映射。
3. 按路线 A 第 3 步的方法生成密钥、核对指纹。公钥位置不同：普通用户放在 `%USERPROFILE%\.ssh\authorized_keys`；管理员账户放在 `C:\ProgramData\ssh\administrators_authorized_keys`，并且只允许 Administrators 和 SYSTEM 访问。确认密钥能登录后，再在 `C:\ProgramData\ssh\sshd_config` 关闭密码登录并重启 `sshd`。
4. 在 PowerShell 中安装 Claude Code，由本人登录：

   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```

   建议同时安装 [Git for Windows](https://git-scm.com/downloads/win)。
5. **【必须问人】** 接通电源时不休眠：`powercfg /change standby-timeout-ac 0`。
6. 从 Mac 使用：`ssh -t <Windows 主机> claude`，或用桌面版的 SSH 连接。桌面版连接 Windows 远程主机需要 v2.31226.0 或更新版本。
7. 验收：重启 Windows 后**不登录桌面**，从 Mac 仍能连上并打开 Claude Code。终端方式断线后任务会中断，重新连接后用 `claude --continue` 接着聊。

## 路线 C：保留 Windows，在虚拟机里运行

Claude Code、Tailscale 和防护都只装在虚拟机里。**不在 Windows 上登录或运行 Claude**，那里的流量不受保护。

> **实际部署案例：** 仓库另有一份 [Windows 10 + VirtualBox + Ubuntu + Tailscale Exit Node 实际部署记录](windows-virtualbox-ubuntu-case.md)，记录了 Windows 宿主机也安装 Tailscale、通过 Tailnet SSH 管理 Ubuntu VM 的做法。该案例是路线 C 的一种管理通道变体，不是本节通用步骤的默认前提。Windows 宿主机加入 Tailnet 不会让 Windows 自身流量自动经过 VM 的 Exit Node，也不会让 VM 的出站防护覆盖 Windows。案例中的 IPv4 出口已验证，但 IPv6、完整 DNS 防泄漏和 Ubuntu 本机 Kill Switch 尚未验收。

### 不得影响 Windows 正常使用

- 不清空或格式化任何磁盘，不改分区和启动项。虚拟机文件只放在使用者指定的盘（下面以 D 盘为例）。
- 不在 Windows 上装 Tailscale 或 SSH 服务，不改它的网络、DNS、代理和防火墙。 若使用者明确需要从 Windows 宿主机通过 Tailnet 管理 VM，可另行安装 Tailscale；这只是管理通道，不会保护 Windows 自身流量，也不是本路线默认步骤。
- 重启、开启 Windows 功能、改电源或 BIOS 设置前，都要先问人。

### C1. 只读检查（Windows 上的 agent）

用管理员 PowerShell：

```powershell
Get-ComputerInfo -Property OsName,OsVersion,CsTotalPhysicalMemory,HyperV*
Get-Volume | Select-Object DriveLetter,FileSystem,Size,SizeRemaining
Get-Partition | Select-Object DiskNumber,DriveLetter,Size
Get-PhysicalDisk | Select-Object DeviceId,MediaType,Size,HealthStatus
```

`HyperVisorPresent` 为 `True` 时，其他 `HyperV*` 项为空是正常的。

- 内存建议 16 GB 以上；8 GB 时两边都可能变慢，先告诉使用者。
- D 盘建议空出 60 GB 以上，格式为 NTFS，最好是固态硬盘。
- 专业版、企业版可用 [Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/get-started/install-hyper-v)；**家庭版不能装 Hyper-V**，改用 [VirtualBox](https://www.virtualbox.org/)。不要用非官方办法给家庭版安装 Hyper-V。
- 问清是否在用安卓模拟器、其他虚拟机软件或带反作弊的游戏。在用就先停下，和使用者商量是否改用 VirtualBox。

**到这里停下，报告结果，等使用者决定。**

### C2. 创建虚拟机

以下是 Hyper-V 的做法。VirtualBox 在图形界面中创建，内存、磁盘和位置相同；随 Windows 开机启动需要另外设置，本流程还没有覆盖。

1. 按路线 A 第 1 步的方法下载并核对 Ubuntu 24.04 镜像，这里用**服务器版**，不需要 U 盘。
2. 如果要在 BIOS 里开启 CPU 虚拟化，**【必须问人】** 并先确认使用者手上有 BitLocker 恢复密钥（如果启用了 BitLocker）。
3. **【必须问人】** 开启 Hyper-V，需要重启一次。先请使用者保存工作：

   ```powershell
   Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All
   ```

4. **【必须问人】** 说明内存、磁盘和位置，同意后创建。16 GB 内存的电脑先分 4 GB，不够再加：

   ```powershell
   $iso = 'D:\ISO\<核对过的镜像文件名>.iso'
   New-VM -Name claude-host -Generation 2 -MemoryStartupBytes 4GB -Path 'D:\VM' `
     -NewVHDPath 'D:\VM\claude-host\disk.vhdx' -NewVHDSizeBytes 60GB -SwitchName 'Default Switch'
   Set-VM -Name claude-host -StaticMemory -ProcessorCount 2 -AutomaticCheckpointsEnabled $false `
     -AutomaticStartAction Start -AutomaticStopAction ShutDown
   $dvd = Add-VMDvdDrive -VMName claude-host -Path $iso -Passthru
   (Get-VMHost).SecureBootTemplates | Select-Object Name
   Set-VMFirmware -VMName claude-host -SecureBootTemplate MicrosoftUEFICertificateAuthority -FirstBootDevice $dvd
   Start-VM -Name claude-host
   vmconnect.exe localhost claude-host
   ```

   如果列出的模板里没有 `MicrosoftUEFICertificateAuthority`，停下来报告，不要关闭安全启动。磁盘文件按实际用量增长，最多 60 GB。
5. 由使用者在虚拟机窗口里安装 Ubuntu 并设置密码。安装程序里的“使用整个磁盘”指的是**虚拟磁盘**；先核对容量约为 60 GB，再继续。

### C3. 远程、防护和安装

在虚拟机里按路线 A 执行，“主机”都指这台虚拟机：

**注意防护脚本的适用边界：** 路线 A 第 4 步的 `sudo ./install.sh apply` 会修改 Ubuntu VM 本机出站防护；它不是 AWS Exit Node 的 FORWARD 规则。本案例尚未部署该本机 OUTPUT Kill Switch，因此不得把“Exit Node IPv4 可用”当作“VM 已有断线阻断”。若采用上述实际案例的 AWS Exit Node 架构，先阅读案例文档并逐项审查接口、DNS、IPv6、SSH 管理回路及 Tailscale 底层连接；未经适配和明确确认，不要直接运行 `install.sh apply`。不得清空或改动 Tailscale 自动管理的 `ts-*` 规则，也不得擅自修改 AWS 节点防火墙或启用 AWS IPv6 forwarding。

1. 从第 2 步第 3 项开始：更新系统、安装软件、装 Tailscale 并选出口。
2. 第 3 步配置 SSH。默认网络下，Mac 不能用局域网地址连虚拟机，所以 `HostName` 填**虚拟机的 Tailscale 地址**。Mac 也要由本人登录同一个 Tailscale 网络；Mac 不需要选出口节点。
3. 第 4、5 步加载防护并验收。`apply` 前确认虚拟机窗口能打开，万一 SSH 断了可以从那里恢复。
4. 验收通过后，按第 6 步安装和登录。服务器版没有浏览器：登录授权页会在别的设备上打开，那台设备的网络**不受**虚拟机防护，由使用者决定用哪台。

### C4. 电源和额外验收

**【必须问人】** 接通电源时不自动睡眠：`powercfg /change standby-timeout-ac 0`。先记下原来的设置，方便改回。不改也可以，但电脑睡眠时远程会断。

- [ ] Windows 重启后**不登录桌面**，虚拟机自动启动，Mac 能通过 SSH 连上。
- [ ] 虚拟机里的防护检查通过，出口符合预期。
- [ ] Windows 的上网、打印机、NAS 和常用软件与之前一样。
- [ ] 虚拟机运行时，Windows 日常使用没有明显变慢。
- [ ] 电脑睡眠再唤醒后，虚拟机的 SSH、出口和防护检查恢复正常。

### C5. 退回

**【必须问人】** 删除前确认数据已迁移。关闭并移除虚拟机后，它的磁盘文件仍会留在 `D:\VM`，需要核对路径后另行删除。不再需要 Hyper-V 时，在“启用或关闭 Windows 功能”里关掉并重启。

## 怎样让 agent 开始

在 Windows 电脑的 agent 里粘贴。

Windows 要照常使用（路线 C）：

```text
阅读 https://github.com/daniel-to-the-moon/claude-safety-guide/blob/main/docs/remote-host-agent-guide.md
按“给 agent 的规则”执行，走路线 C，只做 C1 的只读检查。
Windows 要照常使用，虚拟机只能放在 D 盘。
把结果和建议告诉我，然后停下来。不要安装软件、改设置、重启或改分区。
```

电脑可以清空（路线 A）：

```text
阅读 https://github.com/daniel-to-the-moon/claude-safety-guide/blob/main/docs/remote-host-agent-guide.md
按“给 agent 的规则”执行，走路线 A，只做第 1 步。
先运行只读检查，把结果和你的建议告诉我。
遇到“必须问人”就停下来等我回答。不要重装系统，不要删除分区。
```
