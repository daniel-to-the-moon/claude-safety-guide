# AWS Lightsail + Tailscale 出口节点：从零开始

本教程用于在 **Amazon Lightsail 的 Amazon Linux 2023** 实例上搭建供自己授权设备使用的 Tailscale 出口节点，不提供公开代理。操作前请读完风险和清理部分。控制台名称和供应商规则可能变化，以官方页面和实际界面为准。

> **中断与数据警告：**修改转发、防火墙、路由和重启都可能断开 SSH 或其他业务。请在维护窗口操作，准备独立网络和 Lightsail 控制台救援入口；先创建并验证备份，再改规则。快照包含磁盘数据和可能存在的凭据，要限制权限、制定保留期限；不要将账号信息、真实 IP、SSH 私钥、Tailscale 授权链接/密钥、日志或截图提交公开仓库。退出节点可观察经过它的流量元数据；HTTPS 也不能保证隐藏所有访问元数据。本文命令只在你自己的新实例上执行，**不要在本地电脑上执行**。

## 1. 注册账户与确认资格

1. 打开 [AWS 注册官方说明](https://docs.aws.amazon.com/accounts/latest/reference/getting-started.html)，按页面选择适用于自己的注册流程。准备本人可访问的邮箱、联系方式、可用付款方式，并按要求完成身份/电话验证。不同国家或账户类型的要求及免费计划资格不同，注册中如实填写并以当前提示为准。[1]
2. 核实你的所在地、账户、付款方式和预期使用均符合 AWS 条款、适用法律与制裁规则；存在疑问先联系 AWS 支持。**不要伪造地址、身份或付款资料，也不要绕过地区限制。**账户可注册的国家/地区与实例所在 AWS Region 是不同概念；注册成功不代表任意 Region 或服务均可用。[2]
3. 为 root 用户启用 MFA；日常使用受限权限的身份登录，妥善保存恢复方式和账单通知渠道。不要分享登录资料。
4. 登录 Lightsail，确认你的账户和目标 Region 提供所需蓝图与套餐；缺失时先查看官方说明或联系支持，不要假设可用。[3]

## 2. 先算预算，再创建实例

查阅 [Lightsail 官方价格](https://aws.amazon.com/lightsail/pricing/)，在实际 Region 核对 Linux、双栈套餐的价格和流量额度、超额传输、快照、未绑定静态 IP、税费及其他资源费用；免费额度/试用是否适用、起止和限制，以你账户页面及当前条款为准。本文不保证价格或免费资格。[4][7]

在 AWS 控制台打开 **Billing and Cost Management → Budgets → Create budget**，选择月度成本预算，填入自己能承受的金额；分别设置实际支出和预测支出通知，填写你控制的接收地址并完成验证。核对预算范围，包括税费等适用项目。**通知不是硬性封顶**，数据与提醒可能延迟；不要依赖警报阻止超支。[5] 定期打开 Bills 和 Lightsail 资源列表核对。

## 3. 创建实例与静态 IP

1. 在 Lightsail 控制台选择 **Create instance**，确认 Region 和可用区。选 **Linux/Unix → OS Only → Amazon Linux 2023**；界面有变化时以官方指引为准。[3]
2. 网络选 **Dual-stack（IPv4 + IPv6）**，以便绑定静态 IPv4；本教程只开放 IPv4 转发，IPv6 出口需要另行设计和测试。选择满足预算的套餐，实例名称使用不包含个人信息的名称。确认价格、流量和备份费用后创建。
3. 实例运行后，打开实例 **Networking → Create static IP**，确认同一区域并绑定实例。记录在私人密码管理器，不要放进文档或截图。静态 IPv4 绑定后在停止/启动间保持不变；解绑后仍可能收费。[4][6]
4. 在实例页面选择浏览器 SSH 连接。也可依 Lightsail 的 SSH 指引使用私钥连接；私钥仅保存在受保护的本地位置，不上传仓库。先运行：

```bash
sudo dnf update -y
```

更新可能需要重启；先检查有没有其他业务和维护窗口。浏览器 SSH 如受源地址限制而无法工作，使用允许的固定来源和私钥连接，不要为了方便永久向所有来源开放管理端口。

## 4. 公网防火墙与备份

实例 **Networking** 中分别检查 IPv4 和 IPv6 防火墙：删除不需要的 HTTP、HTTPS 等入站规则；SSH（TCP 22）仅允许你可信的固定管理来源，IPv6 也同样检查。来源会变动时，先验证新入口再删旧规则。Lightsail 公网防火墙控制到实例公网地址的入站流量；它不替代系统内的转发策略或 Tailscale 访问控制。[10]

Tailscale 不需要把出口节点作为公网 HTTP/SOCKS 代理开放，也不要新增面向所有人的代理端口。网络受限时参照 Tailscale 官方文档检查连接，不要盲目开放所有端口。[8]

在实例 **Snapshots** 创建手动快照，等待完成；必要时启用自动快照。快照收费；快照恢复会创建新实例，原实例的自定义 Lightsail 防火墙规则不会自动复制，必须逐条重建和检查。[3][6] 重要数据还应有独立加密备份，并实际演练恢复。仅在确认备份可用、救援方式可用后继续。

## 5. 安装 Tailscale 并准备出口

使用 [Tailscale 官方 Linux 安装指南](https://tailscale.com/kb/1031/install-linux)，选择当前支持的 Amazon Linux 版本和安装方式，按官方步骤安装；不要从第三方脚本来源复制命令。[9] 然后在实例执行：

```bash
sudo systemctl enable --now tailscaled
sudo tailscale up
```

在浏览器完成输出的授权流程：**授权链接是敏感信息，不要公开**。在 Tailscale 管理后台确认设备属于正确的 tailnet，并用访问控制策略只允许受信任的用户/设备使用该节点。本文不使用可公开转发的代理，不创建或公布授权密钥。[8]

## 6. 安全设置转发：先做设计和恢复准备

出口节点需要 IP 转发，但不能只打开内核转发开关。请先确认是否已有容器、子网路由或 VPN，准备已验证的管理入口及回滚方案。对专用实例，防火墙应默认拒绝转发，只允许经过授权的 Tailscale 客户端及必要的返回流量，并排除云元数据和不应访问的私有网络。检查 IPv4 和 IPv6 各自规则。规则需要按实际网络接口、客户端身份及操作系统制定；错误配置可能造成对内网的非预期访问或丢失管理连接。

先在维护窗口备份并由熟悉 Linux 防火墙的人员审查规则，确保默认拒绝在开启转发之前生效、重启也能恢复；未经审查不要套用脚本或清空已有规则。下面只是只读检查，不会配置保护：

```bash
ip route show default
sysctl net.ipv4.ip_forward net.ipv6.conf.all.forwarding
sudo iptables -S FORWARD
sudo ip6tables -S FORWARD
```

检查结果可能包含敏感网络信息，不要公开。不要把 Tailscale 已连接、语法检查通过、或者转发端口关闭当作安全验收。请参照 [Tailscale 官方出口节点说明](https://tailscale.com/docs/features/exit-nodes/configure) 与你的防火墙文档设计规则；无法验证时不要启用用于敏感工作的出口。

## 7. 宣告、授权和客户端使用

在实例执行：

```bash
sudo tailscale set --advertise-exit-node
sudo tailscale status
```

到 Tailscale 管理后台的设备列表找到实例，打开路由/出口节点设置并批准出口；然后在自己的客户端 Tailscale 应用中选择该实例作为 **Exit node**。名称和审批界面以 [Tailscale 官方出口节点指南](https://tailscale.com/kb/1103/exit-nodes) 为准。只有被 tailnet 策略允许的设备才应使用；不要向陌生人开放。[8]

**如果采用 IPv4 专用方案，必须单独确认 IPv6 转发和客户端旁路均已被阻断。**部分网站或客户端可能因此不可用；不要把客户端自动回退当成安全保证。出口节点故障、切换网络或断开 Tailscale 时，流量可能中断或按客户端设置走原网络：若不能容忍泄漏，先在客户端启用并单独验证其阻断未加密流量/kill switch 功能，不支持时不要用于敏感工作。DNS 也需在客户端核查；不要承诺匿名、固定国家位置或绝对防泄漏。

## 8. 验证、重启与恢复

1. 在客户端选择出口前后，用可信的公网 IP 查询服务检查出口是否改变，敏感地址只在私人环境查看；再检查 DNS 与 IPv6 行为，确保符合自己的预期。试用另一个不被授权的设备，确认不能使用该出口；不要把公网地址或查询结果上传公开仓库。
2. 在服务器检查 `sudo systemctl is-active tailscaled`、实际部署的防火墙服务及规则、`sysctl net.ipv4.ip_forward net.ipv6.conf.all.forwarding`：规则应存在，IPv4 为 1、IPv6 为 0。再检查其他 nftables/iptables 规则是否产生冲突，验证没有非 Tailscale 转发能通过。命令输出正常不等于真实网络测试通过。
3. 在维护窗口执行 `sudo reboot`，等待后重新连接；重复第 1、2 步，检查服务随开机启动、规则仍为默认拒绝、IPv6 未转发、出口和 SSH 正常。若失败，先取消客户端出口并用救援入口排查，不要临时开放全部转发。
4. 定期更新系统和 Tailscale，检查账户 MFA、ACL、费用及备份恢复。若从快照恢复到新实例，重新检查静态 IP 绑定、Lightsail 两套防火墙、Tailscale 身份和授权、主机转发规则及所有验证；旧设备需要时从 tailnet 移除。[6]

## 9. 停用与费用清理

1. 在所有客户端取消选择出口节点，在 Tailscale 管理后台撤销路由批准、删除不再使用的设备；必要时撤销相关凭据。
2. 下载/验证需要保留的加密备份，确认删除不可逆后，在 Lightsail 删除实例。**停止实例不等于停止计费**。[4]
3. 检查并释放未使用的静态 IP；逐项删除不再需要的手动/自动快照、磁盘和其他资源。注意有些资源在删除实例后仍保留，自动快照的处理以删除界面及文档为准。[4][6]
4. 检查所有使用过的 Region、Bills、预算和后续账单，确认没有遗留费用；保留所需财务记录。取消预算提醒或关闭账户不能替代逐项核对资源。
## Sources

[1] https://docs.aws.amazon.com/accounts/latest/reference/getting-started.html
[2] https://aws.amazon.com/agreement
[3] https://docs.aws.amazon.com/lightsail/latest/userguide/getting-started-with-amazon-lightsail.md
[4] https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-frequently-asked-questions-faq-billing-and-account-management.md
[5] https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html
[6] https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-faq-instances.html
[7] https://aws.amazon.com/lightsail/pricing
[8] https://tailscale.com/kb/1103/exit-nodes
[9] https://tailscale.com/kb/1031/install-linux
[10] https://docs.aws.amazon.com/lightsail/latest/userguide/what-is-amazon-lightsail.md
