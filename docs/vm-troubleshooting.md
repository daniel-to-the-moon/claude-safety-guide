# Lima 虚拟机、出口与登录故障排查

本文依据一次已配置环境的实际排查整理，适用于本人使用已获授权的网络、实际位于 [Claude 支持地区](https://support.claude.com/en/articles/8461763-where-can-i-access-claude)的场景。示例名称、服务和目录因环境而异；不要将真实 IP、账户、密钥、登录链接、抓包和日志公开。

## 先区分三条链路

1. Mac → Lima VM 的 SSH：操作通道；能连接不代表虚拟机能上网。
2. VM → Tailscale 出口节点 → 公网：业务流量路径；后台服务 active 或 Tailscale ping 成功不代表 TCP 流量已成功转发。
3. 实际浏览器 → Claude 登录服务：浏览器授权的路径单独检查。VM 终端出口通过，不证明 Mac 本机浏览器也使用该出口。

排查期间保留既有防护；检查不通过时暂停登录和敏感操作。不要用 Mac 本机 Claude 代替 VM 客户端，也不要为让检查变绿而修改预期 IP、关闭防火墙或切换直连。

## SSH connection refused

在 Mac 终端，用实际安装的 Lima 管理工具和自己的 `LIMA_HOME` 检查 `limactl list`。案例的完整命令见 [日常启动](lima-claude-code.md#1-看看虚拟机是否运行)。

- VM 为 `Stopped` 且本地 SSH 端口无人监听时，先确认实例身份；经使用者同意后启动**已有**实例，不重建磁盘。启动可能中断先前状态，原 VM 中未保存工作也可能已丢失。
- `Running` 只说明管理程序的状态；若 SSH 超时，分别核查 VM 进程、本机监听、最新的 Lima SSH 配置和 VM 日志。重启可能丢失未保存工作，先征得同意。
- 每次启动后 SSH 本地转发端口可能变化，使用该实例生成的最新 SSH 配置，不要硬编码旧端口。确认 SSH 主机身份的方式与强度，见 [启动器说明](../launcher/README.md#固定-vm-主机密钥)。

## 出口检测超时，但服务显示 active

1. 在 VM 内分别检查防护服务、`tailscaled`、选中的出口及实际 IPv4 路由，服务名按实际环境替换。单次请求超时可以稍后做有界重试；持续失败则暂停使用。
2. 通过独立管理通道，确认云服务器自身能否访问公网、IPv4 转发是否启用，以及 Tailscale 出口节点是否获批准。云厂商网页 SSH 只是服务器的管理终端，不会自动让 VM 获得 SSH 权限。
3. `relay` 和地区代号表示 Tailscale 中继位置，不代表用户购买了该地区的 VPS，也不等于网站看到的最终出口 IP；直接连接不可用时，中继可能增加延迟。最终出口必须通过实际请求另行确认。
4. 对比 UTC：在 Mac 终端运行 `date -u`，在 VM 内运行 `date -u`、`timedatectl status` 和 `timedatectl timesync-status`；再用可信的独立时间源交叉核对。Mac 的本地时钟也可能有误。`System clock synchronized: yes` 并不保证此刻时间正确；检查当前时间服务器是否可用，以及同步状态是否新鲜。
5. 如果时钟明显错误，先确认可信时间并评估正在运行的工作。校时可能影响日志、定时任务和认证令牌；经使用者同意，由具备权限的管理员仅校准 VM 时钟，不改变 Mac 时钟或关闭防护。校时后再次比较 UTC，重新检查服务、出口及预期 IP。临时校时不等于自动时间同步已修复；另行排查同步源、VM 休眠/唤醒和防火墙限制。
6. 若仍失败，有经验的管理员可在双方明确授权、准备好恢复路径后，用同步时间窗口观察 VM 和服务器的接口与转发计数；对照同一次请求，抓包只采集必要元数据，结束后删除敏感记录。累计规则计数、不同时间段抓包或控制探测成功都不能证明该次数据转发成功。不要直接修改 NAT、IPv6 或重启服务来碰运气。

### 观察案例与局限

某次 VM 向公网发出的 IPv4 TCP 请求在 VM 的隧道接口可见，但同一测试期间出口服务器隧道接口未捕获到对应请求；服务器本身可访问公网，IPv4 转发已启用。VM 的 UTC 时钟与宿主及独立 HTTPS 时间源相差约十小时，即使系统显示曾经同步过时间。经同意校准 VM 时钟后，服务保持 active，连续多次 IPv4 出口检查通过。

恢复发生在校时之后，说明时钟偏差是重要线索，并不单独证明底层漂移原因或今后一定稳定。该案例没有完成自动时间同步修复、长期稳定性和全场景故障阻断验收。IPv6 转发关闭可能触发 Tailscale 转发警告，但不能仅凭警告认定它导致 IPv4 失败。

## APT 连不上 HTTP 软件源

现象：`apt update` 访问 `http://archive.ubuntu.com` 超时，但 HTTPS 正常。先在 **VM 终端**分别测试，确认确实只有 HTTP（80 端口）不通：

```sh
curl -sS -o /dev/null -m 10 -w 'HTTP %{http_code}\n' http://archive.ubuntu.com/ubuntu/
curl -sS -o /dev/null -m 10 -w 'HTTPS %{http_code}\n' https://archive.ubuntu.com/ubuntu/
```

两条都失败时，问题在出口、DNS 或时钟，先看上一节，改软件源没有用。只有 HTTP 失败时，备份后把 Ubuntu 官方源改为 HTTPS（适用于 Ubuntu 24.04 AMD64；ARM64 使用 `ports.ubuntu.com`，需另行确认）：

```sh
sudo cp /etc/apt/sources.list.d/ubuntu.sources "$HOME/ubuntu.sources.bak"
sudo sed -i -E 's#http://(archive|security)\.ubuntu\.com#https://\1.ubuntu.com#g' /etc/apt/sources.list.d/ubuntu.sources
grep '^URIs' /etc/apt/sources.list.d/ubuntu.sources
sudo apt update
```

不要为此放开防火墙的 80 端口，也不要关闭 APT 签名校验。案例中改为 HTTPS 后安装成功；之后复测时 HTTP 也已恢复，所以当时不通的根本原因没有确定。

## VM 桌面打不开，或提示 Authorization required

在 **VM 终端**运行以下只读检查：

| 命令 | 用来确认 |
| --- | --- |
| `whoami; echo "$HOME"` | 当前用户和家目录是否是平时使用的那一个；不同用户的登录状态和 VNC 配置互不相通 |
| `ss -ltn \| grep ':5901'` | VNC 是否在运行，且只监听 `127.0.0.1` 或 `[::1]` |
| `pgrep -a xfce4-session` | 桌面会话是否已启动 |
| `ls -l ~/.vnc/xstartup` | 启动脚本是否存在、可执行 |
| `date -u; timedatectl status` | 系统时间是否正确 |
| `tailscale status` | 是否仍选中预期的出口节点 |

- **没有监听 5901**：重启 VM 后 VNC 通常不会自动启动，按 [启动桌面](virtual-browser.md#4-启动只监听回环的桌面) 重新运行。
- **能连上但只有灰屏或立即断开**：检查 `xstartup`，并查看 `~/.vnc/` 下的日志；日志可能含主机名，分享前先脱敏。
- **`Authorization required` 或 `Can't open display`**：从 SSH 终端操作桌面程序时，要同时指定 `DISPLAY=:1` 和 `XAUTHORITY="$HOME/.Xauthority"`。不要用 `xhost +` 关闭访问控制。

`tailscale status` 不能代替在 VM 的 Firefox 里核对出口。

## OAuth 401 或账号不符

`OAuth access token has expired` 表示该次认证令牌过期；它不证明服务器网络或订阅必然失效。先恢复并核验网络、时钟和实际账户，再按 [Claude Code 官方认证说明](https://code.claude.com/docs/en/authentication)重新登录，具体步骤见 [首次登录与重新授权](lima-claude-code.md#首次登录与重新授权在-vm-的-firefox-里完成)。浏览器与 CLI 的账号和认证状态可能不同；本人确认订阅账号，不要将密码、验证码、授权链接、Cookie 或 token 发给他人或上传仓库。

若要求浏览器与 VM CLI 使用同一出口，需在 VM 内实际用于授权的浏览器先做无凭据出口检查，之后由用户本人完成官方授权。Mac 浏览器不会自动继承 VM 网络。登录一般会保存状态，但后续仍可能过期或要求验证，不能承诺永久免授权。登录状态、订阅等级、实际模型请求和计费应分别确认。

## 重新验证

使用你自己的启动器运行只检查模式，再对照预期出口；不要公开实际 IP。多次成功仅证明这些时间点和请求的结果，不证明所有网站、DNS、IPv6、浏览器、长期运行或断线回退安全。恢复后按 [网络与断线验收清单](network-checklist.md) 分项测试；在未确认安全恢复路径和获得同意前不要模拟断线。
