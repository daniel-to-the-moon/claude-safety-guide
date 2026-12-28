# 在另一台设备上用 Hermes 调用网关

让 Hermes Agent 用 `cgw_` 令牌经 VM 网关请求 Claude。验收状态：

- Mac（Hermes v0.23.0）：连接、配置、对话、工具调用和 VM 日志核对已通过；断开 Tailscale 后应失败这一项还没测。
- Linux、Windows 和文末的 Mac 启动文件：根据 Hermes 文档编写，还没有真机测试。

记录见 [issue #27](https://github.com/daniel-to-the-moon/claude-safety-guide/issues/27)。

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

如果这台 Mac 已按 [CLIENT.md](CLIENT.md) 存过 `claude-gateway`，也可以直接用那一条，把下文的条目名换掉。但这样 Claude Code 和 Hermes 共用一个令牌：日志里分不清，撤销时两者同时失效。

Linux，粘贴时不显示，按回车结束：

```bash
(umask 077; read -rs T; printf %s "$T" > ~/.claude-gateway-hermes)
```

Windows PowerShell，加密后只有当前 Windows 账号能解密：

```powershell
Read-Host '令牌' -AsSecureString | ConvertFrom-SecureString | Set-Content "$HOME\.claude-gateway-hermes.txt"
```

以后更换令牌，重新运行同一条命令覆盖即可，不用改 Hermes 配置。

## 3. 配置 Hermes

先看有哪些 profile，以及当前用的是哪一个：

```bash
hermes profile list
```

每个 profile 有自己的配置文件，改错了不会生效。下面用 `<profile>` 表示要配置的那个，运行前换成实际名字。先查出它的配置文件位置，并备份这个文件：

```bash
hermes -p <profile> config path
```

再逐条写入，其他设置不受影响：

```bash
hermes -p <profile> config set providers.claude-vm.api http://100.x.y.z:8787
hermes -p <profile> config set providers.claude-vm.transport anthropic_messages
hermes -p <profile> config set providers.claude-vm.key_cmd 'security find-generic-password -s claude-gateway-hermes -w'
hermes -p <profile> config set providers.claude-vm.default_model claude-opus-5-6
hermes -p <profile> config set providers.claude-vm.discover_models false
hermes -p <profile> config set model.provider custom:claude-vm
hermes -p <profile> config set model.default claude-opus-5-6
```

出现 `Cleared model.api_mode` 是正常的，表示清掉了旧 provider 留下的设置。

`key_cmd` 按系统选择：

- Mac：用上面的写法。
- Linux：`'cat ~/.claude-gateway-hermes'`
- Windows：命令里的引号较多，直接编辑 `config.yaml`，在 `providers.claude-vm` 下写入下面两行，并把 `用户名` 改成实际的 Windows 用户目录名：

  ```yaml
      key_cmd: >-
        powershell -NoProfile -Command "[Net.NetworkCredential]::new('',(Get-Content 'C:/Users/用户名/.claude-gateway-hermes.txt' | ConvertTo-SecureString)).Password"
  ```

写完后，配置里应有这些内容：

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

注意：

- 必须用 `key_cmd`。`api_key` 和 `key_env` 会改用 `x-api-key` 发送，网关返回 401。
- `api` 末尾不要加 `/v1`。
- 检查配置里的 `fallback_providers` 和 `auxiliary`。备用模型要删掉，单独指定了模型的辅助任务要改成 `custom:claude-vm`，否则会绕过网关。
- 如果这个 profile 的消息网关（`hermes gateway`）已经在运行，改完配置后重启它。

## 4. 测试

```bash
hermes -p <profile> chat --oneshot -q "只回复 OK"
```

`--oneshot` 表示回答后退出；不加的话，在终端里会停留在对话界面。

能正常回复后，由管理员在 VM 上核对日志，应有时间对得上的 `user=团队/设备名`、`POST /v1/messages`、`status=200`。日志在请求结束时写入，使用 VM 的本地时区：

```bash
sudo tail -n 10 /var/log/claude-gateway/access.log
```

Hermes 启动时会探测 `/v1/models`、`/api/show` 等路径，网关没有开放，日志里出现这些 404 是正常的。

最后断开**这台设备**的 Tailscale，再运行一次上面的 `hermes` 命令，应失败，不能收到回复。不要用下面的启动文件测，它连不上网关就会退出，测不出 Hermes 会不会走别的线路。测完重新连接。仍有回复说明 Hermes 用了别的 key 或线路。不要断开 VM 的 Tailscale。

## 5. 创建启动文件（Mac，可选）

双击后先检查网关，再打开配置好的 Hermes。把下面的内容存为 `~/Desktop/Hermes-Claude.command`，并修改 `HOST` 和 `PROFILE`。文件里不要写令牌。

```bash
#!/bin/bash
HOST="100.x.y.z"
PROFILE="claudegw"

export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
export NO_PROXY="$HOST${NO_PROXY:+,$NO_PROXY}"
export no_proxy="$NO_PROXY"
unset ANTHROPIC_API_KEY ANTHROPIC_TOKEN ANTHROPIC_AUTH_TOKEN ANTHROPIC_BASE_URL

if ! curl -fsS -m 10 "http://$HOST:8787/healthz" >/dev/null; then
  echo "连不上网关。请检查 Tailscale 是否已连接，以及 VM 和它的宿主机是否开机。"
  read -r -p "按回车关闭"
  exit 1
fi

cd "$HOME" || exit 1
hermes -p "$PROFILE" chat
status=$?
if [ "$status" -ne 0 ]; then
  read -r -p "Hermes 异常退出（$status），按回车关闭"
fi
exit "$status"
```

然后加上执行权限，再双击打开：

```bash
chmod 700 ~/Desktop/Hermes-Claude.command
```

提示找不到 `hermes` 时，在终端运行 `command -v hermes`，把它所在的目录加进 `PATH` 那一行。

## 出口范围

只有发给 Claude 的模型请求从 VM 出口出去。Hermes 的网页搜索、终端命令和其他工具仍使用这台设备自己的网络，所以不能用本机的 IP 检测网站判断。

## 常见问题

| 现象 | 处理 |
|---|---|
| 连接超时 | 检查 Tailscale、代理软件和访问规则；确认 VM 和它的宿主机没有睡眠 |
| 401 `gateway: invalid token` | 令牌有误或已撤销，或没有使用 `key_cmd` |
| 401，但没有 `gateway:` 字样 | 团队 key 过期或停用，找管理员 |
| 对话时报 404 | 检查 `api` 是否多写了 `/v1`，以及 `transport` 是否正确 |
| 429 | 请求过多或达到限额，稍后再试 |

令牌泄露或设备停用时，管理员在 VM 上运行 `sudo gatewayctl remove-user 团队/设备名`，立即生效。
