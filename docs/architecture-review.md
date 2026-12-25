# 架构评审：从 VM 浏览器迁移到 Mac 终端

评审基线为仓库 main 的 `f37d871`。范围包含首页与指南、两个启动入口、启动器单测和 CI。下述结论来自源码及无网络单测；真实 Lima VM 的登录、模型请求和断线行为仍待验证。

> 本文是当时的评审记录，之后没有逐条更新。桌面快捷方式后来加入了 SSH 故障判断、征得同意后启动或重启 VM，以及出口重试；现状见 [两个启动入口怎么选](../launcher/README.md#两个启动入口怎么选)。

## 当前架构

| 层 | 运行位置与职责 |
| --- | --- |
| 交互入口 | macOS 快捷方式打开宿主终端，经 SSH 操作已运行的 Lima Linux VM。VM 的创建、启动及网络配置由使用者单独管理。 |
| 模型客户端 | Claude Code 进程、工作目录与登录状态在 VM 内。宿主机现有客户端属于独立工作流。 |
| 出网 | 文档的目标拓扑是 VM 内网络规则 → 已授权的 Tailscale 出口节点 → Claude 官方服务。网络规则和出口节点属于预先配置的基础设施。 |
| 浏览器授权 | VM 图形桌面与浏览器是可选路径。认证页面在哪个浏览器打开，就核验该浏览器的实际路径。 |
| 支撑文档与 CI | AWS 文档提供云资源参考，网络清单定义故障验收。CI 使用模拟命令覆盖 Python 启动器，在 macOS 校验通用快捷方式的语法。 |

## 应优先处理的冲突

| 优先级 | 文件定位 | 发现与影响 | 建议 |
| --- | --- | --- | --- |
| 高 | [IPv6 探测与通过条件](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L280-L288) · [测试对超时的期望](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/tests/test_launcher.py#L288-L291) · [网络清单](network-checklist.md#4-dns-与-ipv6-分开看) | 单一 IPv6 端点无法连接或超时，且没有取得对端地址时，代码会报告「视为已阻断」。服务故障与防火墙拒绝都可有这个结果，测试目前也把超时定义为通过。 | 把单次探测记为「本次未建立连接」。对需要证明 IPv6 阻断才能运行的入口，用已验证规则及独立观测补足证据，证据不足时保留未知。 |
| 高 | [通用入口](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L124-L148) · [案例 SSH 与检查](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/%E8%99%9A%E6%8B%9FClaude%E7%BB%88%E7%AB%AF.command.example#L15-L28) | 两个桌面入口表现相似，契约不同。通用入口使用专用 known_hosts，检查选中出口、两个 IPv4 查询及 IPv6；案例沿用 Lima SSH 配置，只取单次 IPv4 结果并比对地区字段，脚本未强制主机密钥校验。案例还会把未识别的参数当成启动模式。 | 通用入口作为默认路径，案例标为参考。若长期保留两套独立入口，应明确各自的校验范围，拒绝未知参数；异常值或未支持的检查给出清晰提示。 |
| 高 | [目标 VM 查询](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L188-L205) · [独立 SSH 地址和端口](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L124-L148) | Lima 检查使用配置里的 VM 名，SSH 另用配置里的地址、端口和已固定公钥。检查没有证明两个配置指向同一实例。误填另一台已受信且能通过预检的 VM 时，可能打开另一台 VM 的会话。 | 将选定实例与经独立校验的 SSH 端点、公钥配对，添加「命名 VM 正在运行，但 SSH 目标不同」的配置验收。 |
| 高 | [预检探针](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L158-L165) · [通用会话命令](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L33-L37) · [案例启动环境](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/%E8%99%9A%E6%8B%9FClaude%E7%BB%88%E7%AB%AF.command.example#L22-L28) | 通用预检的 curl 可能受到 VM 内的默认 curl 配置和代理环境影响。正式会话另开 SSH，执行登录 shell 中 PATH 解析出的 `claude`。案例用固定的用户安装路径，并清理四个认证或端点覆盖变量。预检结果不足以确认两者使用相同网络路径和认证模式。 | 定义启动和探测的环境契约。独立验证目标进程和目标端点的实际路径，明确所保留的合法认证配置，只输出脱敏状态。 |
| 中 | [启动提示](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L21-L22) · [预检后的 SSH 会话](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/launcher.py#L343-L356) | 开场提示写「保证在预期的隔离出口下启动」。各项观测和交互启动分别执行；服务 active 和探测地址匹配都是快照，其间路径可能变化。 | 改为「按预期配置做启动前检查」。把启动拒绝、运行中网络阻断、浏览器授权分别列出并验收。 |
| 中 | [通用快捷方式的失败提示](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/launcher/Claude%20Code%20(VM).command#L8-L15) · [退出码说明](../launcher/README.md#使用) | 快捷方式把 Python 的所有非零退出都称为「未启动」。预检通过后 Python 被 SSH 取代，已启动的远端客户端异常退出，也可能显示同一句。 | 界面区分预检拦截和会话非正常结束；仅凭最终退出码无法判断远端是否曾启动时，提示会话返回状态。 |

文档还有两处状态漂移。 [需求草案](claude-code-launcher-requirements.md) 的页首写「待实现」，[总任务 #1](https://github.com/daniel-to-the-moon/claude-safety-guide/issues/1) 仍描述仅配置校验和 5 项测试。应同步为阶段 2 已有实现和模拟测试，阶段 3/4 仍待验证。旧版 [VM 浏览器教程](virtual-browser.md#5-建立-ssh-转发并连接) 的 SSH 验证也依赖生成的配置，应明确如何核验该配置的有效设置。

## 现有配图评审

| 资产 | 评审 |
| --- | --- |
| [旧双路线 SVG](architecture.svg) | 深色、层次清楚，适合回顾「既有宿主客户端 / 独立 VM」两种路径。它没标快捷入口和 SSH，容易让新读者以为只支持 VM 内浏览器。新版首页和离线架构页使用终端优先图。 |
| [出口验收](screenshots/01-egress-check.png)、[断线演练](screenshots/02-fail-closed.png)、[账号核对](screenshots/03-account-check.png) | 三张图的标题、状态色和边距一致，有醒目的模拟标记，出口使用文档保留地址。内容仍从浏览器流程出发；第三张明确写在 VM 打开客户端或网站。适合配旧浏览器说明，日常终端教程应优先用新图。 |
| ~~已脱敏终端截图~~ | 已移除（2026-12-12）：只有一行命令和「正在连接…」提示，不显示是否通过，信息密度低，且仍带有案例用的 VM 别名。首页不再引用它；案例入口改用文字说明。 |

[验收标准](https://github.com/daniel-to-the-moon/claude-safety-guide/blob/f37d871/docs/claude-code-launcher-requirements.md#L45) 要求示例截图仅使用显著标注的虚构模拟图；移除上一条截图后，首页图片均为标注过的模拟示意图或矢量示意图，不再混用真实但脱敏的案例截图。

新版 [封面](images/cover.svg)、[终端架构图](images/terminal-architecture.svg) 和 [预检与运行期防护图](images/preflight-and-runtime.svg) 已改为自绘矢量图（2026-12-12），与 [9 关预检图](images/preflight-gates.svg) 同一套配色和字体，项目名统一为 CC Cabin；此前的 webp 版本由 ImageGen 生成，项目改名为 CC Cabin 后其中的 TermCabin 字样与现名不符，已随本次替换一并移除。
