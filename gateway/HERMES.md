# 在另一台设备上用 Hermes 调用网关

让 Hermes Agent 用 `cgw_` 令牌经 VM 网关请求 Claude。以下配置根据 Hermes 源码和官方文档编写，尚未在真机上验收。

开始前，由使用者本人准备：

- 网关地址，形如 `http://100.x.y.z:8787`。下文都要换成实际地址。
- 这台设备专用的 `cgw_` 令牌。管理员在 VM 上用 `sudo gatewayctl add-user 团队/设备名` 创建，每台设备一个。

不要把令牌或实际地址发到 Issue、PR 或聊天，也不要让 agent 显示令牌。

## 1. 确认能连到网关

安装并登录 Tailscale，然后运行（Windows 用 `curl.exe`）：

```bash
curl -m 10 http://100.x.y.z:8787/healthz
```

应返回 `{"status":"ok"}`。连不上时，先检查 Tailscale 和访问规则；装有 Clash 等代理软件的，让 `100.64.0.0/10` 直连。

## 2. 保存令牌 **[本人]**

Mac，按提示粘贴：

```bash
security add-generic-password -U -a "$USER" -s claude-gateway-hermes -w
```

Linux，粘贴时不显示，按回车结束：

```bash
(umask 077; read -rs T; printf %s "$T" > ~/.claude-gateway-hermes)
```

Windows PowerShell，加密后只有当前 Windows 账号能解密：

```powershell
Read-Host '令牌' -AsSecureString | ConvertFrom-SecureString | Set-Content "$HOME\.claude-gateway-hermes.txt"
```

## 3. 配置 Hermes

先备份 Hermes 的 `config.yaml`（Mac 和 Linux 默认在 `~/.hermes/config.yaml`），再合并下面几项，不要覆盖其他设置：

```yaml
providers:
  claude-vm:
    api: http://100.x.y.z:8787
    transport: anthropic_messages
    key_cmd: security find-generic-password -s claude-gateway-hermes -w
    default_model: claude-opus-5-6
    discover_models: false

model:
  provider: custom:claude-vm
  default: claude-opus-5-6
```

`key_cmd` 按系统选择：

- Mac：用上面的写法。
- Linux：`cat ~/.claude-gateway-hermes`
- Windows：换成下面两行，并把 `用户名` 改成实际的 Windows 用户目录名：

  ```yaml
      key_cmd: >-
        powershell -NoProfile -Command "[Net.NetworkCredential]::new('',(Get-Content 'C:/Users/用户名/.claude-gateway-hermes.txt' | ConvertTo-SecureString)).Password"
  ```

注意：

- 必须用 `key_cmd`。`api_key` 和 `key_env` 会改用 `x-api-key` 发送，网关返回 401。
- `api` 末尾不要加 `/v1`。
- 不要配置绕过网关的备用模型。辅助任务如果单独指定了模型，也要改成 `custom:claude-vm`。

## 4. 测试

```bash
hermes chat -q "只回复 OK"
```

能正常回复后，由管理员在 VM 上核对日志，应有时间对得上的 `user=团队/设备名`、`status=200`：

```bash
sudo tail -n 10 /var/log/claude-gateway/access.log
```

最后断开**这台设备**的 Tailscale，再发一次请求，应失败，不能收到回复。测完重新连接。仍有回复说明 Hermes 用了别的 key 或线路。不要断开 VM 的 Tailscale。

## 出口范围

只有发给 Claude 的模型请求从 VM 出口出去。Hermes 的网页搜索、终端命令和其他工具仍使用这台设备自己的网络，所以不能用本机的 IP 检测网站判断。

## 常见问题

| 现象 | 处理 |
|---|---|
| 连接超时 | 检查 Tailscale、代理软件和访问规则；确认 VM 和它的宿主机没有睡眠 |
| 401 `gateway: invalid token` | 令牌有误或已撤销，或没有使用 `key_cmd` |
| 401，但没有 `gateway:` 字样 | 团队 key 过期或停用，找管理员 |
| 404 | 检查 `api` 是否多写了 `/v1`，以及 `transport` 是否正确 |
| 429 | 请求过多或达到限额，稍后再试 |

令牌泄露或设备停用时，管理员在 VM 上运行 `sudo gatewayctl remove-user 团队/设备名`，立即生效。
