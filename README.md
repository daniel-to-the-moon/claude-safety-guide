# CC Cabin · Claude Code 座舱
<img width="520" height="384" alt="20261228072120_rec_-convert" src="https://github.com/user-attachments/assets/118b07e8-f982-4be4-8bda-37ce99a4556b" />



在 **Mac 终端**里操作，让官方 **Claude Code 在 Lima Linux 虚拟机（VM）内运行**。本仓库提供图解、已配置环境的使用案例，以及一个会在预检失败时停止的启动器原型。无需为了日常终端操作常驻虚拟机图形桌面。

> **先确认适用范围。** 仅供本人实际位于 [Claude 官方支持地区](https://support.claude.com/en/articles/8461763-where-can-i-access-claude)、使用本人账户和已获授权网络的用户参考。固定出口不改变实际所在地；本项目不提供地区限制绕过、代登录、订阅转 API 或零泄漏保证。

## 30 秒看懂

- **为什么要隔离：** Claude Code 能执行命令、读写文件。已批准的命令能访问当前用户能访问的位置；仓库、网页里的恶意文字也可能试图指挥它。把它放进 Linux 虚拟机，默认不共享宿主目录，出问题时影响范围只在 VM 里。
- **怎么连：** Mac 终端 → SSH → Lima VM 内的官方 Claude Code → VM 网络防护 → 已授权出口 → Claude 官方服务。
- **怎么防配置失误：** 启动器先过 [9 关预检](#在已配置的环境里试用)，任何一关失败、超时或无法判断，都不启动。
- **还没做到的：** 预检只管启动那一刻。运行中断线不回落、DNS 与 IPv6 防护，需要 VM 内防火墙单独实测，见 [已做到与待验收](#已做到与待验收)。

## 快速演示

[![点击查看演示视频：双击启动器，连接虚拟机，Claude Code 进入 auto 模式，期间会先过一次 Claude Code 自带的「信任此目录」确认](docs/demo/demo-thumbnail.png)](docs/demo/claude-code-vm-demo.mp4)

一段约 23 秒的真实录屏节选（点击图片用 GitHub 自带播放器查看），已遮盖出口 IP、主机名和桌面上的个人文件夹，只保留启动流程本身。图里的「Quick safety check」是 Claude Code 自带的信任目录确认，不是本仓库写的功能。

## 从哪里开始

| 你现在要做什么 | 建议入口 |
| --- | --- |
| 先看懂 Mac、虚拟机和出口各做什么 | [架构图解](#工作原理) |
| 已有可用的 Lima VM，想在 Mac 终端使用 Claude Code | [已配置环境的 Lima 操作案例](docs/lima-claude-code.md) |
| 想用 Mac 远程操作另一台电脑（如 Windows 10）上的 Claude Code | [给 agent 的部署流程](docs/remote-host-agent-guide.md) |
| 想参考已实际部署的 Windows + VirtualBox + Ubuntu + Tailscale IPv4 出口案例 | [Windows / VirtualBox / Ubuntu 实际部署记录](docs/windows-virtualbox-ubuntu-case.md) |
| 让同公司的多台 Mac 经 VM 使用同一个 Claude API key（不支持订阅登录） | [网关部署](gateway/DEPLOY.md)、[成员配置](gateway/CLIENT.md)、[Mac 验收流程](gateway/MAC-ACCEPTANCE.md)、[Hermes 接入](gateway/HERMES.md) |
| 不知道该用哪个启动入口 | [两个启动入口怎么选](launcher/README.md#两个启动入口怎么选) |
| 双击图标后看不懂屏幕提示 | [屏幕提示和处理方法](docs/lima-claude-code.md#屏幕提示和处理方法) |
| 想试仓库里的通用启动器 | [启动器配置与使用说明](launcher/README.md) |
| 想确认真实客户端的出口，或验证断线是否回落 | [网络与断线验收清单](docs/network-checklist.md) |
| 首次登录，或需要用 `/login` 重新授权 | [登录与重新授权步骤](docs/lima-claude-code.md#首次登录与重新授权在-vm-的-firefox-里完成) |
| SSH 被拒绝或握手没有响应、出口超时、APT 连不上、桌面打不开或登录令牌过期 | [虚拟机与网络故障排查](docs/vm-troubleshooting.md) |
| 确实需要浏览器授权或网页界面 | [可选的虚拟机浏览器与屏幕共享](docs/virtual-browser.md) |

还没有 VM 或已授权出口？先了解 [云资源与费用](docs/aws-lightsail.md) 和 [账号、权限与数据安全](docs/beginner-safety.md)。启动器不会替你创建云资源、安装 Claude Code 或配置防火墙。

## 工作原理

![终端优先架构：Mac 快捷方式打开终端，经 SSH 进入 Lima Linux VM；VM 内的 Claude Code 经已授权出口访问 Claude 服务](docs/images/terminal-architecture.svg)

- **操作通道：** Mac 终端 → SSH → Linux VM。键盘和窗口在 Mac 上，Claude Code 进程和工作目录在 VM 里。
- **出网通道：** VM 内的 Claude Code → VM 网络防护 → 已授权的 Tailscale 出口 → Claude 官方服务。SSH 连上只证明能进 VM，不代表出网路径正确。宿主机与 VM 的路径应分别核验。
- **浏览器授权：** 如果官方登录流程另开浏览器，授权请求走的是**实际打开页面的浏览器**的网络。不要拿终端的检测结果替代浏览器检查。

也可以在本地打开 [离线架构页](docs/architecture.html)。配图为自绘矢量示意图，用于说明设计。实际覆盖范围和两套启动入口的差异见 [架构评审](docs/architecture-review.md)。

## 在已配置的环境里试用

仓库里有两个启动入口。**桌面快捷方式**已在一台真实 Mac 上用过，VM 没开或 SSH 卡住时会先问你再处理，用法见 [Lima 操作案例](docs/lima-claude-code.md#2-打开终端快捷方式)。**通用启动器**检查更严格，但只有模拟测试。区别见 [两个启动入口怎么选](launcher/README.md#两个启动入口怎么选)，下面是通用启动器的步骤。

1. **确认前置条件。** 已有并运行唯一目标 Lima VM，VM 内装有 [官方 Claude Code](https://code.claude.com/docs/en/setup)，网络防护和出口已由管理者配置并验收。不默认共享宿主目录。启动器所需工具和私有配置见 [launcher/README.md](launcher/README.md)，不要把真实配置提交到仓库。
2. **先只做预检。** 在仓库根目录运行：

   ```sh
   python3 launcher/launcher.py check "$HOME/.config/claude-vm-launcher/config.json"
   ```

   它会检查 SSH 主机身份、VM 状态、共享挂载、保护服务、Tailscale 选中出口、IPv4 探测、IPv6 探测及 VM 内的 `claude`。预检会发出无账号凭据的网络查询，但不启动 Claude Code。出错、超时或无法判断就停止；不要跳过检查或回退到宿主机运行。

   ![9 关启动预检：主机密钥、VM 状态、严格 SSH、共享挂载、保护服务、Tailscale 出口、IPv4 出口、IPv6 阻断、Claude Code；任一关失败即阻止启动](docs/images/preflight-gates.svg)
3. **再开启会话。** 前置条件和预检都满足时，按启动器说明使用 `run` 或双击仓库里的 `Claude Code (VM).command`。它只连接已运行的 VM，不会自动启动 VM。桌面快捷方式 `虚拟Claude终端.command` 是另一套程序，不能把它的检查结果当作通用启动器的结果。
4. **本人确认账号与计费。** 使用 [官方认证](https://code.claude.com/docs/en/authentication)；登录、收到模型回复和计费来源分别核对。Claude 订阅登录和 Console API 认证不同，不要把验证码、授权链接或会话凭据复制到第三方工具。

登录前后可以对照这三张检查卡（均为**模拟示意，非真实截图**，地址是 RFC 5737 文档保留地址）：

| 先检查出口，再登录 | 断线时默认阻断 | 确认环境和账号 |
| --- | --- | --- |
| ![模拟示意：出口验收检查卡](docs/screenshots/01-egress-check.png) | ![模拟示意：断线演练检查卡](docs/screenshots/02-fail-closed.png) | ![模拟示意：账号核对检查卡](docs/screenshots/03-account-check.png) |

## 已做到与待验收

![启动预检是当时的检查结果，运行期防护需要在 VM 中单独测试](docs/images/preflight-and-runtime.svg)

| 已有证据 | 仍不能下的结论 |
| --- | --- |
| [阶段 2 代码已合入](https://github.com/daniel-to-the-moon/claude-safety-guide/pull/2)，macOS 与 Ubuntu 的 42 项 [模拟命令单测](https://github.com/daniel-to-the-moon/claude-safety-guide/actions/runs/46858798148)通过 | 通用启动器已在真实 Lima VM 完成 SSH、官方登录和模型请求 |
| 预检会在已知失败、超时或结果不明时阻止**启动** | 使用中断线不会回退直连，或重启、网络切换、DNS、IPv6 都受保护 |
| 桌面快捷方式有 14 项 [模拟测试](launcher/tests/test_example_command.py)，并在一台真实 Mac 上通过启动前检查、打开 Claude Code；断网时没有启动，恢复后可正常启动 | 出口断开但 Mac 仍联网时，流量不会绕过出口；重试、启动和重启提示在真实 Mac 上也有效 |
| 有终端入口和脱敏案例 | 已发布可安装、签名或公证的 macOS App |

**当前阶段：** 阶段 2 完成（预检 + 失败关闭，仅模拟测试）；阶段 3 隔离集成测试、阶段 4 真实环境实测都还没开始。断线与泄漏实测见 [#15](https://github.com/daniel-to-the-moon/claude-safety-guide/issues/15)；macOS App 暂不计划，原因见 [#1](https://github.com/daniel-to-the-moon/claude-safety-guide/issues/1)。

**启动前挡住错误，不等于运行中挡住流量。** 防止断线回落需要 VM 内独立的网络规则与故障实测；保护服务显示 active、一次 IPv4 符合预期，都不能代替这项验收。请按 [网络清单](docs/network-checklist.md) 在有恢复入口的隔离环境测试；任何一项无法判断，都记录为「未验证」。断线验收范围见 [断线实测 #15](https://github.com/daniel-to-the-moon/claude-safety-guide/issues/15) 与 [需求文档](docs/claude-code-launcher-requirements.md)。

反馈问题时只附失败阶段和脱敏后的错误类别。提交截图、日志或配置前，先移除真实 IP、主机名、个人路径、邮箱、验证码、私钥、令牌和登录链接。
