# 团队成员：用网关连接 Claude Code

开始前，向管理员要两样东西：网关地址（`http://100.x.y.z:8787`）和你的个人令牌（`cgw_` 开头）。令牌只归你本人使用。

## 1. 连上 Tailscale

安装 Tailscale，用公司账号登录，然后测试（换成实际地址）：

```bash
curl http://100.x.y.z:8787/healthz
```

应返回 `{"status":"ok"}`。地址是 `http`，但这段连接由 Tailscale 加密。

## 2. 配置 Claude Code

把令牌存进 macOS 钥匙串，按提示粘贴两次，不会显示：

```text
security add-generic-password -U -a "$USER" -s claude-gateway -w
```

编辑 `~/.claude/settings.json`。文件已有内容时，只合并下面几项：

```json
{
  "apiKeyHelper": "security find-generic-password -a \"$USER\" -s claude-gateway -w",
  "env": {
    "ANTHROPIC_BASE_URL": "http://100.x.y.z:8787"
  }
}
```

不要同时设置 `ANTHROPIC_AUTH_TOKEN` 或 `ANTHROPIC_API_KEY`，也不要把令牌写进项目文件。

## 3. 确认生效

重新打开 `claude`，运行 `/status`，应看到：

- `Anthropic base URL` 是网关地址
- 凭据来源是 `apiKeyHelper`

再发一条消息，能正常回复就完成了。完整检查见 [MAC-ACCEPTANCE.md](MAC-ACCEPTANCE.md)。

## 需要知道的

- 用量按 API 计费，由公司支付，不使用你个人的 Claude 订阅额度。
- 只有模型请求经过网关。Claude 执行的命令、更新检查、遥测和 WebFetch 的域名检查仍使用你 Mac 自己的网络。
- 使用网关时，Remote Control 和语音输入不可用。
- 要恢复个人登录，删掉上面两项，再重新打开 `claude`。

## 常见问题

| 现象 | 处理 |
|---|---|
| 连接超时或被拒绝 | 确认 Tailscale 已连接；仍不行就找管理员检查网关和访问规则 |
| 401 `gateway: invalid token` | 令牌有误或已撤销，找管理员换新 |
| 401，但没有 `gateway:` 字样 | 团队 key 过期或停用，找管理员更换 |
| 403 `Your IP address isn't in this organization's allowed range` | 网关出口 IP 变了，找管理员 |
| 429 | 请求过多或达到限额，稍后再试；持续出现就找管理员 |
| 502 或 504 | 网关连不上 Anthropic，找管理员检查出口 |
