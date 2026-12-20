# 在 Mac 上使用隔离虚拟浏览器

本文是供读者自行操作的示例，不会自动配置设备。目标是在 Lima Linux 虚拟机（VM）中运行浏览器，并通过仅本机可访问的 VNC 和 SSH 隧道查看桌面。VM 内单独配置 Tailscale 出口节点；**浏览器实际出口验证通过后再登录账号**。

## 先了解边界

- VM 不是匿名工具或绝对安全的沙箱：虚拟化漏洞、恶意扩展、浏览器指纹、账号关联和下载文件都可能带来风险。不要把私钥、密码库或工作目录共享给 VM；保持 Mac、Lima、Linux 和浏览器更新。主机管理员及可控制主机的恶意软件仍可能访问 VM。
- 本文使用 Lima 的 `--plain`，不挂载主机文件，不使用动态自动端口转发；仍保留 Lima 管理 SSH。静态转发规则如果被另行配置仍可能生效，因此不要添加额外规则，并自行核对。[2][3] 默认 Lima 配置本身可能共享文件及自动转发，不能假设它已经隔离。[1]
- Tailscale 连接不等于使用出口节点。选出口节点也不等于 **kill switch（断线阻断）**：本文没有配置或测试防火墙级 fail-closed。重启、休眠唤醒、网络切换或 VPN 故障后可能产生不符合预期的流量；敏感操作前重新验证，不满足要求就停止使用。若必须保证断线绝不直连，需要另外设计并独立测试 IPv4、IPv6、DNS 和启动阶段的防泄漏防火墙。
- 示例中的名称、地址和端口仅作演示。不要把真实公网 IP、Tailscale 地址、登录链接、密钥、截图或诊断输出提交到公开仓库。

## 1. Mac 架构和 Lima

在 **Mac 终端**查看架构：

```sh
uname -m
```

`arm64` 是 Apple 芯片，`x86_64` 是 Intel。建议使用与主机同架构的 Linux 镜像：Apple 芯片使用 ARM64，Intel 使用 AMD64；Ubuntu 模板会按主机架构选择镜像。跨架构模拟更慢，也可能遇到兼容问题，不必为了运行 Linux 浏览器安装 Rosetta。以下命令适用于两种架构；请先安装 [Homebrew](https://brew.sh/) 并按其说明设置 PATH，然后安装 Lima：[1]

```sh
brew install lima
limactl --version
limactl start --name=virtual-browser --plain template:ubuntu-24.04
limactl list
limactl shell virtual-browser
```

首次创建如出现配置确认界面，选择继续，不增加共享目录或静态端口转发。`template:ubuntu-24.04` 是 Ubuntu 24.04 模板；不同 Lima 版本的模板和参数可能有差异，失败时先查 `limactl start --help` 和官方文档。[1] 创建完成后，最后一条命令进入 **VM 终端**。以下标注“VM”的命令都在其中运行；`exit` 返回 Mac。

## 2. 安装桌面、浏览器和中文字体

**VM 终端**：

```sh
sudo apt update
sudo apt install -y xfce4 dbus-x11 xauth tigervnc-standalone-server tigervnc-tools firefox fonts-noto-cjk
fc-list :lang=zh family | sort -u | sed -n '1,10p'
```

各软件包的用途：

| 软件包 | 用途 |
| --- | --- |
| `xfce4` | 轻量桌面环境 |
| `dbus-x11` | 提供 `dbus-launch`，供桌面会话启动 D-Bus |
| `xauth` | 管理 X 显示的访问授权（`~/.Xauthority`） |
| `tigervnc-standalone-server`、`tigervnc-tools` | VNC 桌面服务，以及设置密码的 `vncpasswd` |
| `firefox`、`fonts-noto-cjk` | 浏览器和中文字体 |

案例中的 VM 已有 TigerVNC 和 Firefox，只补装了 `xfce4 dbus-x11 xauth`，当次约下载 86 MB；实际大小取决于已安装的软件包。`apt update` 连不上 HTTP 源时，见 [APT 排查](vm-troubleshooting.md#apt-连不上-http-软件源)。

Ubuntu 的 Firefox 可能由 Snap 安装；如果安装或启动失败，先按该 Ubuntu 版本和架构的官方说明处理，不要从不明来源下载浏览器。字体列表应显示中文字体；字体不等于中文输入法。首次启动浏览器时不要导入主机浏览器资料、同步数据或安装不可信扩展。

## 3. 配置 Tailscale 出口节点

准备一个你有权限使用、已启用并获 tailnet 管理员批准的出口节点。它的 **Tailscale 地址**和该节点的**公网出口地址**是不同的；从管理员处分别确认。VM 中按照 [Tailscale Linux 安装说明](https://tailscale.com/download/linux) 选择 Ubuntu 24.04、对应架构安装客户端；不要将登录链接或认证信息发到公开场所。

在 **VM 终端**登录并选择出口节点，将尖括号和内容整体替换为自己的值，不要原样执行。注意：选择出口节点可能中断 Lima 管理 SSH；先准备可用的备用控制台或经测试的限时回滚机制，不能恢复时不要切换。

```sh
sudo tailscale up
tailscale status
sudo tailscale set --exit-node=<出口节点的Tailscale地址>
tailscale status
```

按登录提示完成授权，确认 `status` 中目标节点可用且已选为出口节点。单纯运行 `tailscale up` 只是加入网络，不会自动选择出口节点；官方说明要求客户端单独选择。[7] 默认不要开启本地网络访问例外；如需访问本地网络，了解该例外可能暴露于不可信设备。[7] 终端命令的状态或公网 IP 查询只能作为辅助，不能代替下面在浏览器中的检查。

## 4. 启动只监听回环的桌面

在 **VM 终端**设置 VNC 独立密码，交互输入，不要把密码写入命令或提交到仓库。以下步骤只用于首次配置：如果已有 `~/.vnc/passwd` 或 `~/.vnc/xstartup`，不要覆盖，先自行检查和备份。VNC 密码不同于 VM、Mac 和 Tailscale 密码；传统 VNC 密码机制较弱，不能取代 SSH 身份验证和加密。[4][6]

```sh
mkdir -p ~/.vnc
vncpasswd
printf '#!/bin/sh\nunset SESSION_MANAGER\nunset DBUS_SESSION_BUS_ADDRESS\nexec startxfce4\n' > ~/.vnc/xstartup
chmod 700 ~/.vnc/xstartup
tigervncserver :1 -localhost yes -SecurityTypes VncAuth -geometry 1280x800 -xstartup "$HOME/.vnc/xstartup"
ss -ltn | grep ':5901'
```

`xstartup` 先清除两个继承来的会话变量，避免新桌面误连到已有会话，再用 `startxfce4` 启动桌面。

`:1` 通常对应 TCP 5901。最后一条应仅显示 `127.0.0.1:5901` 和/或 `[::1]:5901`，不能显示 `0.0.0.0:5901`、`[::]:5901` 或 VM 网络地址；不符合时停止，不要继续连接。`-localhost yes` 显式限制监听，`VncAuth` 要求 VNC 密码。[4] 该服务允许控制整个 VM 桌面，本机其他用户或受控进程也可能尝试访问回环端口，故还须保护 Mac 和 VM 用户账户。

## 5. 建立 SSH 转发并连接

另开一个 **Mac 终端**窗口（保留隧道窗口），使用 Lima 生成的 SSH 配置，不关闭主机密钥校验：[1]

```sh
SSH_CONFIG="$(limactl list --format='{{.SSHConfigFile}}' virtual-browser)"
ssh -F "$SSH_CONFIG" -N -o ExitOnForwardFailure=yes -L 127.0.0.1:15901:127.0.0.1:5901 lima-virtual-browser
```

无输出且命令持续运行通常表示隧道已建立；若端口占用或 SSH 失败，请解决错误后再继续。Mac 上用支持 VNC 的客户端连接 `127.0.0.1:15901`，按提示输入第 4 步的 VNC 密码。也可在 Finder「前往 → 连接服务器」输入 `vnc://127.0.0.1:15901`。如果内置“屏幕共享”与该 VNC 安全类型不兼容，请使用可信、支持 VncAuth 的 VNC 客户端，仍只连接本机隧道，不要改为开放监听或关闭认证。

这是连接 **VM 的 VNC 服务**，不需要在 macOS「共享」中开启 Mac 屏幕共享或远程管理。不要误把 Mac 的屏幕共享服务开放到局域网/公网；控制屏幕意味着很高权限，第三方 VNC 也可能不加密，Apple 对此有明确警告。[6] 本方案依靠 SSH 加密传输，VNC 密码只是额外一层；不要使用 `0.0.0.0` 作为 SSH 的本地监听地址。

### 可选：在 VM 桌面和 Mac 之间传文字

剪贴板能否自动同步取决于 VNC 客户端。不能同步时，在 VM 安装 `xclip`（`sudo apt install -y xclip`），再从**已连进 VM 的 Mac 终端窗口**手动中转。

VM → Mac：显示 VM 桌面的剪贴板，再用鼠标选中并按 `Cmd+C`：

```sh
DISPLAY=:1 XAUTHORITY="$HOME/.Xauthority" xclip -o -selection clipboard
```

Mac → VM：运行后粘贴文字，按回车，再按 `Control-D`：

```sh
DISPLAY=:1 XAUTHORITY="$HOME/.Xauthority" xclip -i -selection clipboard
```

剪贴板会跨越隔离边界，不要用它传密码、令牌、验证码或登录链接。

## 6. 验证浏览器实际出口，再登录

在 VM 桌面打开 Firefox，先不登录任何敏感账号。访问可信的公网 IP 检测网页，核对显示的 IPv4、IPv6（如果有）与预先确认的出口节点公网地址；若未显示 IPv6，不能据此证明 IPv6 永远不会泄漏。再使用可信 DNS 泄漏检测服务检查 DNS 解析结果，理解检测服务本身可以看到你的查询。网页地址也可能被服务商记录。

在 **VM 终端**辅助检查：

```sh
tailscale status
ip route
ip -6 route
```

这些输出只是状态和路由线索，不证明浏览器所有流量都走出口。检查浏览器自身的代理、扩展、安全 DNS/DoH 设置，它们可能影响实际路径；不确定时停止。**任一检查失败、出口不符或无法判断时，关闭浏览器，排查并重新验证，不要先登录。** IP 显示正确也不是对 DNS、WebRTC、所有请求或未来断线的保证。[7]

## 7. 退出、重连和重启

- 暂时断开查看：关闭 VNC 客户端，在运行 SSH 隧道的 Mac 终端按 `Control-C`；VM 和 VM 桌面可能仍在运行。
- 重连同一桌面：确认 VM 仍在运行、VNC 只监听回环，重新执行第 5 节 SSH 命令和客户端连接；重新验证浏览器出口。
- 停止桌面：在 VM 终端执行 `tigervncserver -kill :1`。此操作结束桌面及其应用，未保存内容可能丢失。[4]
- 正常停止 VM：退出 VM shell，在 Mac 执行 `limactl stop virtual-browser`。重新启动用 `limactl start virtual-browser`，再 `limactl shell virtual-browser`；检查 Tailscale 状态并重新执行第 4 节启动 VNC（密码和启动脚本通常保留）、第 5 节建立隧道。重启后必须再次完成第 6 节，确认出口后才登录。
- 若不再需要 VM，先备份必要数据并确认删除范围；删除实例会丢失 VM 内数据，不要把 VM 当作唯一备份。

## 官方资料

## Sources

[1] https://lima-vm.io/_print/docs
[2] https://lima-vm.io/docs/faq
[3] https://lima-vm.io/docs/config/port
[4] https://manpages.ubuntu.com/manpages/noble/man1/tigervncserver.1.html
[6] https://support.apple.com/en-lamr/guide/remote-desktop/apde0dd523e/mac
[7] https://tailscale.com/docs/features/exit-nodes/use
