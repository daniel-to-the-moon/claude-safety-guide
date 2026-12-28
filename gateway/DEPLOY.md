# 在 VM 上部署 Claude Code 网关

```
团队 Mac ──Tailscale──> VM 网关 100.x.y.z:8787 ──Tailscale 出口──> api.anthropic.com
          个人令牌                              团队 API key
```

真实 key 只存在 VM 上。只供同公司的授权用户使用，每位使用者都要位于 Claude 支持的地区。

**验证状态：** 已在一台 Ubuntu 24.04 VM 上安装并启动，`gatewayctl check` 通过；鉴权、按团队换 key、流式转发、撤销令牌、限流和真实 key 请求在临时网关上测试通过。从 Mac 连接和断线保护还没有测过，请按 [MAC-ACCEPTANCE.md](MAC-ACCEPTANCE.md) 和第 7 步验收后再发给团队。

**前提：** Ubuntu VM 已接入 Tailscale 并选中出口节点，且已装好本仓库的 [出站防护](../host/ubuntu/install.sh)（`egress-guard`）。只支持 Claude Console 的 API key，不支持中转 Claude 订阅登录。

## 1. 在 Claude Console 准备 key

需要组织管理员操作。

1. 每个团队建一个 [workspace](https://platform.claude.com/settings/workspaces)，便于分开统计费用。
2. 在 [Spend limits](https://platform.claude.com/spending/spend-limits) 给每个 workspace 设月度上限。
3. 建 service account 并加入 workspace，再为它创建**只限该 workspace** 的 API key，设好过期时间。

网关只限制每人的请求频率（每分钟 120 次），不限制每人的费用。费用上限按 workspace 生效。

## 2. 安装

先屏蔽 Ubuntu 自带的 nginx 服务，否则它安装后会在所有网卡上监听 80 端口。

```bash
sudo systemctl mask nginx.service
```

```bash
sudo apt-get install nginx
```

在本目录运行：

```bash
sudo ./gatewayctl install
```

## 3. 录入 key 和用户

`eng` 是团队名，`alice` 是用户名，换成你们自己的。key 在提示后粘贴，不会显示，也不会进入命令历史。

```bash
sudo gatewayctl set-key eng
```

```bash
sudo gatewayctl add-user eng/alice
```

令牌只显示一次。用公司的密码管理器发给本人，每人一个，不要共用。

## 4. 启动并检查

```bash
sudo systemctl enable --now claude-gateway
```

```bash
sudo gatewayctl check
```

`check` 通过表示：服务在运行，只监听 Tailscale 地址，没有令牌的请求会被拒绝。它不调用 Anthropic。

## 5. 限制谁能连接

同事的设备需要加入你们的 tailnet。在 Tailscale 管理后台的 Access controls 里加入下面的规则，邮箱和地址换成实际值：

```json
{
  "groups": { "group:claude-users": ["alice@example.com"] },
  "hosts": { "claude-gateway": "100.x.y.z" },
  "grants": [
    { "src": ["group:claude-users"], "dst": ["claude-gateway"], "ip": ["tcp:8787"] }
  ]
}
```

这是要合并进现有策略的片段，不要整份覆盖。如果策略里还有默认的“允许全部”规则，这条限制不起作用；删掉它之前，先为 SSH 和出口节点补上各自的规则，避免把自己锁在外面。

然后在一台 Mac 上按 [CLIENT.md](CLIENT.md) 配置并发一条消息，这会产生少量费用。在 VM 上确认日志里有对应用户、`status=200`：

```bash
sudo tail -n 5 /var/log/claude-gateway/access.log
```

## 6. 锁定出口 IP

第 5 步通过后再做。在 VM 上查看出口 IP：

```bash
curl -4 https://checkip.amazonaws.com
```

在 Console 的 [Security](https://platform.claude.com/settings/security) 页面开启 IP allowlist（beta），加入这个 IP。

- 它对**整个组织**生效。先加入其他服务器、CI 和办公网络的 IP，否则它们会收到 403。
- 保持勾选“Allow admins to access this settings page from any IP address”，避免把自己锁在外面。
- 出口必须是静态 IP。IP 一变，全部请求都会被拒绝。
- 最多 15 分钟生效。之后在 VM 以外直接使用 key 会返回 403。

## 7. 验收断线保护

网关启动前会运行 `check-guard`，`egress-guard` 服务停止时网关也会停止。这不能代替断线实测：请在维护时段按仓库的 [网络与断线验收清单](../docs/network-checklist.md) 断开出口节点，确认请求失败，而不是改走 VM 的普通网卡。

`/etc/egress-guard/install.sh rollback` 会直接删除防火墙规则，但不会停止网关。撤销防护前先运行：

```bash
sudo systemctl stop claude-gateway
```

不要改用 Docker 桥接网络运行网关：防护规则只检查本机进程的出站流量，容器转发的流量不经过它。

## 日常维护

| 要做的事 | 命令 |
|---|---|
| 撤销某人 | `sudo gatewayctl remove-user eng/alice` |
| 换某人的令牌 | 先 `remove-user`，再 `add-user` |
| 更换团队 key | `sudo gatewayctl set-key eng`，确认请求正常后在 Console 停用旧 key |
| 查看用户 | `sudo gatewayctl list` |
| 查看服务错误 | `sudo journalctl -u claude-gateway -n 50` |

访问日志记录用户、时间、状态和会话 ID，不记录令牌、key 或对话内容，保留约 8 周。VM 关机或出口断线时，所有人都无法使用。
