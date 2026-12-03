# 图解：隔离 Claude Code 启动器的核心概念

> 概念示意，不是已实现、已验证的安全方案。所有地址均为文档保留地址或占位符。
> **使用前提：使用者本人实际位于 [Claude 支持地区](https://www.anthropic.com/supported-countries)**（配置须含 `"user_in_supported_region": true`）。固定出口只用于稳定、审计和防配置失误，不用于改变或隐藏所在地，也不绕过服务条款。

## 1. 整体链路

```mermaid
flowchart LR
    A["Mac 启动器<br/>(只读预检)"] --> B["系统终端"]
    B -- "严格主机密钥 SSH" --> C["Linux VM<br/>官方 Claude Code"]
    C --> D["VM 内默认拒绝<br/>+ Tailscale 出口"]
    D --> E["预先授权的出口节点"]
    E --> F["Claude"]
    H["宿主其他应用 / 原有代理"] -. "不改动、不经过此路线" .-> X["保持原样"]
```

- 官方 Claude Code **只在 VM 内运行**，宿主上永远不执行 `claude`。
- 宿主的 Clash/VPN、其他账号、其他应用保持原状。

## 2. 预检 ≠ 运行期保护（最关键的区别）

```mermaid
flowchart TB
    subgraph T1["启动时：预检（快照）"]
        P1["host-key → vm → ssh → mounts"] --> P2["protection → tailscale"]
        P2 --> P3["ipv4-exit → ipv6-exit → claude"]
    end
    subgraph T2["运行期：数据面强制（必须由 VM 内防火墙负责）"]
        F1["开机早期即默认拒绝"] --> F2["IPv4 / IPv6 / DNS 全部覆盖"]
        F2 --> F3["隧道断开 = 无网络，而不是直连"]
    end
    T1 -. "不能取代" .-> T2
```

| | 预检 | 数据面默认拒绝 |
|---|---|---|
| 何时生效 | 启动那一刻 | 开机早期起持续 |
| 能证明什么 | 当时看起来正确 | 出口失效时流量被阻断（需实测） |
| 不能证明什么 | 之后的网络变化、全程无泄漏 | 本身也需独立观察验证 |

一次 IP 查询、服务自报状态、启动器进程检查，都**不能**称为"全程无泄漏"。

## 3. 失败关闭（fail-closed）

```mermaid
flowchart LR
    S["每项预检"] --> Q{"明确通过?"}
    Q -- "是" --> N["继续下一项"]
    Q -- "失败 / 超时 / 未知 / 地址不符" --> B["阻止启动，不回退直连"]
    N --> G["全部通过 → 打开终端"]
```

规则很简单：**无法证明就拒绝**。当前原型即使配置有效也始终拒绝启动。

## 4. 为什么 IPv6 和 DNS 要单独处理

```mermaid
flowchart TB
    APP["VM 内应用"] --> V4["IPv4 路径"]
    APP --> V6["IPv6 路径"]
    APP --> DNS["DNS 查询"]
    V4 --> OK["经 Tailscale 出口"]
    V6 -. "未封堵则可能直连" .-> LEAK["绕过出口"]
    DNS -. "未封堵则泄露查询" .-> LEAK
```

只验证 IPv4 出口，等于只检查了三扇门中的一扇。

## 5. 严格 SSH 身份

```mermaid
flowchart LR
    L["启动器"] --> K{"主机密钥匹配<br/>专用 known_hosts?"}
    K -- "匹配" --> OKK["连接目标 VM"]
    K -- "未知 / 已变化 / 读取失败" --> STOP["停止，不自动接受新密钥"]
```

目的：防止连到错误的 VM 或被冒充的主机。

## 6. 账号与凭据边界

```mermaid
flowchart LR
    U["用户本人"] --> LOGIN["官方 Claude Code 登录"]
    LOGIN --> CONFIRM["用户自行确认账号和计费方式<br/>(订阅 / Console)"]
    X1["提取 / 转换 / 中转<br/>OAuth、Cookie、订阅凭据"] -. "绝不做" .-> NO["✗"]
```

订阅与 Console API 认证、计费分开；不把订阅变成 API Key。

## 7. 项目路线图

```mermaid
flowchart LR
    P0["P0 威胁模型 +<br/>数据面设计与故障验证"] --> P1["P1 VM / SSH /<br/>预检 / 终端"]
    P1 --> P2["P2 macOS App +<br/>测试发布"]
    P2 --> DONE["用户授权的人工验收"]
```

## 8. 四层测试，分开报告

| 层 | 内容 | 现状 |
|---|---|---|
| 单元测试 | 配置、超时、恶意参数、缺证据 | 仅覆盖原型 |
| 隔离集成测试 | 无真实账号，受控假服务 | 未做 |
| 数据面故障测试 | 隧道失效、Tailscale 停止、重启、切网 | 未做 |
| 人工验收 | 用户授权的真实环境 | 未做 |

任何一层都不能代替另一层；也不承诺零泄漏或 100% 可用。

更多见 [需求与验收](claude-code-launcher-requirements.md)、[启动器说明](../launcher/README.md)、[架构图](architecture.svg)。
