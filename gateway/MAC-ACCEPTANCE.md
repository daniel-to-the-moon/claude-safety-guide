# Mac 端验收流程

给 Mac 上的 agent 和使用者。目标是确认：Mac 上的 Claude Code 只带个人网关令牌，经 VM 网关访问 Claude；真实 API key 不在 Mac 上；网关不可用时请求失败，而不是改为直连。

## agent 必须遵守

1. 网关地址由使用者在对话里提供。不要把真实地址、用户名或请求 ID 写进仓库、提交信息或公开的 issue。
2. 不索取、读取、显示或复制 `cgw_` 令牌和 `sk-ant-` key。不要单独运行 `security find-generic-password ... -w`，它会把令牌打印出来。
3. 标有 **[本人]** 的步骤由使用者操作，agent 等结果。
4. 修改 `~/.claude/settings.json` 前先备份，只合并需要的项，并先得到使用者同意。
5. 某一步未通过就停下说明原因，不要跳过，也不要改用直连。没做的项目记为“未验证”。

## 1. 前置检查

```bash
claude --version
```

确认 Tailscale 已连接，并和 VM 在同一个 tailnet。然后测试（换成实际地址）：

```bash
curl -m 10 http://100.x.y.z:8787/healthz
```

应返回 `{"status":"ok"}`。

### 装有 Clash 等代理软件时

网关地址是 `http`，由 Tailscale 加密。如果代理软件把它转给代理节点，请求会失败，令牌也可能以明文经过该节点。所以在使用令牌**之前**先检查。

agent 先只读检查，需要改配置时先问使用者：

```bash
scutil --proxy
```

```bash
env | grep -i _proxy | sed -E 's#//[^/@]*@#//***@#'
```

```bash
route -n get 100.x.y.z | grep interface
```

最后一条换成实际网关地址，结果应是 Tailscale 的 `utun` 接口。Clash TUN 也使用 `utun`，要和 `ifconfig` 里带有本机 Tailscale 地址的那个接口对上；对不上或无法判断，记为“未验证”，先不要使用令牌。

| 情况 | 处理 |
|---|---|
| 使用 Clash 规则 | 在规则最前面加入 `- IP-CIDR,100.64.0.0/10,DIRECT,no-resolve` |
| 开启了系统代理 | 把网关 IP 加入系统代理的绕过列表 |
| 开启了 TUN | 在 `tun.route-exclude-address` 中加入 `100.64.0.0/10` |
| 终端设置了代理变量 | 把网关 IP 加入 `NO_PROXY` |

Mac 不需要选择 Exit Node。改完后重新运行上面的健康检查，再确认原有代理仍能正常使用。`mac-check.sh` 只检查终端的代理变量，不检查系统代理和 TUN。以后开启系统代理或 TUN 时，要重做这项检查。

## 2. [本人] 准备令牌

在 VM 上为这台 Mac 单独生成一个令牌，只显示一次：

```text
sudo gatewayctl add-user eng/alice-mac
```

在 Mac 自己的终端存入钥匙串，按提示粘贴两次，不会显示：

```text
security add-generic-password -U -a "$USER" -s claude-gateway -w
```

## 3. 运行检查脚本

在本目录运行。它会发两次极小的真实请求。macOS 询问钥匙串权限时由本人决定。

```bash
./mac-check.sh http://100.x.y.z:8787
```

最后一行应是“结果：全部通过”。

## 4. 配置 Claude Code

把下面的内容合并进 `~/.claude/settings.json`，保留已有设置。`env` 里如果有 `ANTHROPIC_AUTH_TOKEN` 或 `ANTHROPIC_API_KEY`，告诉使用者并征得同意后移除。

```json
{
  "apiKeyHelper": "security find-generic-password -a \"$USER\" -s claude-gateway -w",
  "env": {
    "ANTHROPIC_BASE_URL": "http://100.x.y.z:8787"
  }
}
```

新开一个终端测试：

```bash
claude -p "只回复 OK"
```

**[本人]** 再打开 `claude`，运行 `/status`，确认 `Anthropic base URL` 是网关地址、凭据来源是 `apiKeyHelper`，然后让它读一个文件，确认工具调用正常。

## 5. [本人] 在 VM 上核对

```text
sudo tail -n 10 /var/log/claude-gateway/access.log
```

应看到这台 Mac 的用户名、`status=200`，时间与第 4 步一致。这证明请求确实经过网关。

再确认 VM 的出口 IP 符合预期：

```text
curl -4 https://checkip.amazonaws.com
```

不能用 Mac 上的 IP 检测网站代替：模型请求从 VM 出去，Mac 的其他流量仍走 Mac 自己的网络。

## 6. [本人] 失败测试

如果 agent 自己也通过这个网关运行，测试期间它会断线，所以由本人操作。

| 操作 | 应有结果 |
|---|---|
| Mac 断开 Tailscale，运行 `claude -p "只回复 OK"` | 一直重试或报连接错误，**没有**模型回复；可按 `Ctrl+C` 结束 |
| 重新连接 Tailscale，再运行一次 | 恢复正常 |
| 在 VM 上 `sudo gatewayctl remove-user eng/alice-mac`，再运行 | 401，没有模型回复 |
| 重新 `add-user`，重做第 2 步的钥匙串命令，再运行 | 恢复正常 |

VM 出口断线是另一项测试，会影响所有人，见 [DEPLOY.md](DEPLOY.md) 第 7 步。

## 7. 验收记录

只记录结果，不写地址、用户名、令牌或请求 ID。

| 项目 | 结果（通过 / 未通过 / 未验证） |
|---|---|
| Mac 能连到网关 | |
| 网关流量不经过 Clash 等代理（没有安装则写“不适用”） | |
| 没有令牌、错误令牌被拒绝 | |
| 真实请求和流式回复 | |
| Claude Code 对话和工具调用 | |
| `/status` 显示网关和 `apiKeyHelper` | |
| VM 日志有对应记录 | |
| VM 出口 IP 符合预期 | |
| 断开 Tailscale 后没有回复 | |
| 撤销令牌后被拒绝 | |
| IP allowlist 已开启（可选） | |
| VM 出口断线不直连 | |

前十项全部通过（代理一项可为“不适用”），Mac 端才算验收完成。最后一项没做时，不要宣称断线保护有效。

## 恢复原状

用备份还原 `~/.claude/settings.json`，重新打开 `claude`。不再使用这台 Mac 时，删除钥匙串条目，并在 VM 上运行 `remove-user`：

```text
security delete-generic-password -a "$USER" -s claude-gateway
```
