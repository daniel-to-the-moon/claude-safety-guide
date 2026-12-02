# Claude Code 隔离启动器：只读预检原型

**尚不可用于启动 Claude Code。** 本项目仅做本地 JSON 语法和部分字段检查；总是非零退出、禁止连接和启动。这是刻意的安全边界，不是运行期网络保护或完整预检。无需 Xcode，使用 Python 3.6+ 标准库。

## 使用

在仓库之外创建本机私有 JSON 文件（权限建议 600），不要放秘密或真实地址进仓库。字段均必填，不能有额外字段或重复键：

```json
{
  "vm": "example-vm",
  "ssh_host": "<VM管理IP字面量>",
  "ssh_user": "<VM用户名>",
  "ssh_port": 22,
  "expected_exit_ip": "<预期公网IP字面量>",
  "exit_node_ip": "<Tailscale出口节点IP字面量>",
  "known_hosts": "<已有known_hosts绝对路径>"
}
```

将尖括号内容替换为本地真实值（不保存密码、密钥、Cookie、令牌或 OAuth 链接）。IP 只接受字面量，不做 DNS 解析。运行：

```sh
python3 launcher.py check /本机私有路径/config.json
python3 -m unittest discover -s tests -v
```

`invalid configuration` 表示本地格式或字段无效；`configuration unavailable` 表示无法读取；`configuration syntax valid` **只表示本地格式有效**，并明确列出未验证项。所有情况均阻止启动，不输出配置内容。退出码 1 表示阻止，2 表示参数错误。无日志及外部依赖；删除本目录和自行创建的私有配置即卸载，不修改任何系统或 SSH 配置。

## 未实现与恢复

没有启动 VM、检测 Lima 状态、CPU、Claude 路径、代理、认证状态、工作目录、SSH 主机密钥、出口节点、服务、实际公网 IP；也没有检测超时、打开终端或连接 SSH。`known_hosts` 仅检查路径语法，并未读取或验证。配置和探测均不能证明 IPv4、IPv6、DNS 默认阻断或断线不回落。绝不可将本原型当成安全启动器或借它绕过防护。

要实现安全启动，需要先设计并独立审计对目标 VM 的 SSH 身份固定、可信现有主机密钥、网络保护和数据面故障测试，并处理预检与交互连接之间配置/网络变化（TOCTOU）；对于无法可靠证明的状态继续拒绝。需经用户授权，先准备恢复管理入口并在隔离环境测试，再评估真实环境；不能以一次 IP 查询或自报状态替代强制隔离。官方授权、账号身份和浏览器实际出口须由用户本人核验；不推断账户或计费方式。默认不共享文件、不改宿主网络。独立 VM、交互、真实授权、故障注入及人工验收均未进行。
