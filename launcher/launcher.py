#!/usr/bin/env python3
"""Fail-closed launcher for the official Claude Code CLI inside an isolated Lima VM.

Every check below must positively pass. Missing configuration, command failure,
timeouts, unparsable output or any mismatch blocks the launch. The preflight is a
snapshot taken at launch time; it is not runtime enforcement. Runtime protection
must come from the VM's own default-deny firewall (see README).

The launcher never runs a host-side `claude`, never reads or prints credentials,
never starts, stops or reconfigures the VM, and never changes host networking.
"""
import collections
import ipaddress
import json
import os
import re
import stat
import subprocess
import sys

REGION_NOTICE = ('前提：使用者本人实际位于 Claude 支持地区。本工具只保证 Claude Code 在预期的隔离出口下启动，'
                 '不用于、也不能绕过服务条款或地区限制。')

CONFIG_KEYS = {
    'vm', 'ssh_host', 'ssh_user', 'ssh_port', 'expected_exit_ip', 'exit_node_ip',
    'known_hosts', 'identity_file', 'protection_unit', 'user_in_supported_region',
}

# Fixed, independent IPv4 echo services. Both must agree with the expected address.
IPV4_ECHO = ('https://api.ipify.org', 'https://ipv4.icanhazip.com')
IPV6_ECHO = 'https://api6.ipify.org'

# Remote commands are constant strings. No configuration value is ever placed in them.
REMOTE_MOUNTS = 'findmnt -rn -t virtiofs,9p,fuse.sshfs,nfs,cifs -o TARGET || test $? -eq 1'
REMOTE_TAILSCALE = 'tailscale status --json'
REMOTE_CLAUDE = "bash -lc 'command -v claude'"
REMOTE_SESSION = "bash -lc 'exec claude'"

TIMEOUT = 15

Result = collections.namedtuple('Result', 'stage ok message')


class Unknown(Exception):
    """A probe could not produce a trustworthy answer."""


def run_command(argv, timeout=TIMEOUT):
    """Run argv without a shell. Returns (returncode, stdout). Raises Unknown on failure to run."""
    try:
        proc = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Unknown('超时')
    except OSError:
        raise Unknown('命令不可用')
    return proc.returncode, proc.stdout.decode('utf-8', 'replace')


# ---------------------------------------------------------------- configuration

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate field')
        result[key] = value
    return result


def valid_config(data):
    if not isinstance(data, dict) or set(data) != CONFIG_KEYS:
        return False
    if data['user_in_supported_region'] is not True:
        return False
    if not isinstance(data['vm'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,62}', data['vm']):
        return False
    if not isinstance(data['ssh_user'], str) or not re.fullmatch(r'[a-z_][a-z0-9_-]{0,31}', data['ssh_user']):
        return False
    if not isinstance(data['protection_unit'], str) or not re.fullmatch(
            r'[A-Za-z0-9][A-Za-z0-9_.@-]{0,62}\.service', data['protection_unit']):
        return False
    if type(data['ssh_port']) is not int or not 1 <= data['ssh_port'] <= 65535:
        return False
    for key in ('known_hosts', 'identity_file'):
        path = data[key]
        if not isinstance(path, str) or not path or '\x00' in path or '\n' in path or not os.path.isabs(path):
            return False
    try:
        for key in ('ssh_host', 'exit_node_ip', 'expected_exit_ip'):
            if not isinstance(data[key], str) or '%' in data[key]:
                return False
            ipaddress.ip_address(data[key])
        if ipaddress.ip_address(data['expected_exit_ip']).version != 4:
            return False
        if not ipaddress.ip_address(data['expected_exit_ip']).is_global:
            return False
    except ValueError:
        return False
    return True


def load_config(path):
    """Returns (config or None, message)."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, 'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError('not a regular file')
            raw = stream.read(65537)
    except (OSError, ValueError):
        return None, 'configuration unavailable'
    try:
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object) if len(raw) <= 65536 else None
    except (ValueError, UnicodeError, RecursionError):
        data = None
    if not valid_config(data):
        return None, 'invalid configuration'
    return data, 'configuration valid'


# ---------------------------------------------------------------- command builders

def ssh_argv(config, remote, tty=False):
    """Strict SSH: only the launcher's own known_hosts, no user/system ssh_config, no agent forwarding."""
    host = config['ssh_host']
    argv = [
        'ssh', '-F', '/dev/null',
        '-o', 'StrictHostKeyChecking=yes',
        '-o', 'UserKnownHostsFile=' + config['known_hosts'],
        '-o', 'GlobalKnownHostsFile=/dev/null',
        '-o', 'IdentityFile=' + config['identity_file'],
        '-o', 'IdentitiesOnly=yes',
        '-o', 'UpdateHostKeys=no',
        '-o', 'CheckHostIP=no',
        '-o', 'BatchMode=yes',
        '-o', 'ConnectTimeout=5',
        '-o', 'ForwardAgent=no',
        '-o', 'ForwardX11=no',
        '-o', 'ClearAllForwardings=yes',
        '-o', 'ServerAliveInterval=15',
        '-o', 'ServerAliveCountMax=4',
        '-p', str(config['ssh_port']),
        '-l', config['ssh_user'],
    ]
    argv.append('-tt' if tty else '-T')
    argv += ['--', host, remote]
    return argv


def known_hosts_lookup(config):
    host = config['ssh_host']
    if config['ssh_port'] != 22:
        host = '[%s]:%d' % (host, config['ssh_port'])
    return ['ssh-keygen', '-F', host, '-f', config['known_hosts']]


def remote_curl(family, url):
    # Constant URL from this module; never from configuration.
    return 'curl -%d -sS --fail --proto =https --max-time 6 %s' % (family, url)


# IPv6 probe: print only the peer address curl actually connected to.
REMOTE_IPV6_PROBE = ("curl -6 -s -o /dev/null --proto =https --connect-timeout 4 --max-time 6 "
                     "-w '%%{remote_ip}' %s" % IPV6_ECHO)
# curl exit codes that mean no connection could be made: 7 couldn't connect, 28 timed out.
IPV6_BLOCKED_CODES = (7, 28)


# ---------------------------------------------------------------- checks

def check_known_hosts(config, run):
    path = config['known_hosts']
    try:
        info = os.lstat(path)
    except OSError:
        return Result('host-key', False, 'known_hosts 文件不存在；请先按 README 固定 VM 主机密钥')
    if not stat.S_ISREG(info.st_mode):
        return Result('host-key', False, 'known_hosts 不是普通文件')
    if info.st_mode & 0o022:
        return Result('host-key', False, 'known_hosts 可被他人写入；请改为 600')
    code, _ = run(known_hosts_lookup(config))
    if code != 0:
        return Result('host-key', False, 'known_hosts 中没有该 VM 的主机密钥')
    return Result('host-key', True, '已固定主机密钥')


def check_vm_running(config, run):
    code, out = run(['limactl', 'list', '--json', config['vm']])
    if code != 0:
        return Result('vm', False, '找不到指定的 Lima VM')
    rows = []
    for line in out.splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except ValueError:
                raise Unknown('limactl 输出无法解析')
    rows = [r for r in rows if isinstance(r, dict) and r.get('name') == config['vm']]
    if len(rows) != 1:
        return Result('vm', False, '找不到唯一匹配的 Lima VM')
    if rows[0].get('status') != 'Running':
        return Result('vm', False, 'VM 未运行；启动器不会自动启动 VM，请确认后自行执行 limactl start')
    return Result('vm', True, 'VM 正在运行')


def check_ssh(config, run):
    code, out = run(ssh_argv(config, 'echo launcher-ok'))
    if code != 0 or out.strip() != 'launcher-ok':
        return Result('ssh', False, 'SSH 连接失败或主机密钥不匹配；不会自动接受新密钥')
    return Result('ssh', True, 'SSH 连接正常')


def check_no_shared_mounts(config, run):
    code, out = run(ssh_argv(config, REMOTE_MOUNTS))
    if code != 0:
        raise Unknown('无法列出 VM 挂载')
    if out.strip():
        return Result('mounts', False, 'VM 中存在宿主共享目录挂载；默认不共享宿主文件，请先移除挂载（见 README）')
    return Result('mounts', True, '没有宿主共享目录')


def check_protection_unit(config, run):
    code, out = run(ssh_argv(config, 'systemctl is-active -- ' + config['protection_unit']))
    if code != 0 or out.strip() != 'active':
        return Result('protection', False, 'VM 内网络保护服务未在运行')
    return Result('protection', True, '网络保护服务在运行（自报状态，不等于数据面证明）')


def parse_tailscale(raw, exit_node_ip):
    try:
        status = json.loads(raw)
    except ValueError:
        raise Unknown('tailscale 输出无法解析')
    if not isinstance(status, dict) or status.get('BackendState') != 'Running':
        return False, 'Tailscale 未运行'
    exit_status = status.get('ExitNodeStatus')
    if not isinstance(exit_status, dict):
        return False, '未选择出口节点'
    if exit_status.get('Online') is not True:
        return False, '出口节点离线'
    ips = exit_status.get('TailscaleIPs')
    if not isinstance(ips, list):
        raise Unknown('出口节点地址缺失')
    wanted = ipaddress.ip_address(exit_node_ip)
    for item in ips:
        try:
            if isinstance(item, str) and ipaddress.ip_interface(item).ip == wanted:
                return True, '已选中预期出口节点'
        except ValueError:
            continue
    return False, '选中的出口节点不是预期节点'


def check_tailscale(config, run):
    code, out = run(ssh_argv(config, REMOTE_TAILSCALE))
    if code != 0:
        return Result('tailscale', False, '无法读取 Tailscale 状态')
    ok, message = parse_tailscale(out, config['exit_node_ip'])
    return Result('tailscale', ok, message)


def check_ipv4_exit(config, run):
    expected = ipaddress.ip_address(config['expected_exit_ip'])
    for url in IPV4_ECHO:
        code, out = run(ssh_argv(config, remote_curl(4, url)))
        if code != 0:
            raise Unknown('IPv4 出口查询失败')
        try:
            seen = ipaddress.ip_address(out.strip())
        except ValueError:
            raise Unknown('IPv4 出口查询返回无法解析')
        if seen != expected:
            # Do not echo the observed address.
            return Result('ipv4-exit', False, 'IPv4 出口与预期不符')
    return Result('ipv4-exit', True, '两个独立查询的 IPv4 出口均与预期一致')


def check_ipv6_blocked(config, run):
    code, out = run(ssh_argv(config, REMOTE_IPV6_PROBE))
    if out.strip():
        # A peer address means an IPv6 connection was established, whatever happened afterwards.
        return Result('ipv6-exit', False, 'VM 存在 IPv6 出口；当前只支持 IPv4 出口，IPv6 必须被阻断')
    if code in IPV6_BLOCKED_CODES:
        return Result('ipv6-exit', True, 'IPv6 无法建立连接（视为已阻断）')
    # DNS failure, TLS/HTTP errors, SSH failure (255) or anything else is inconclusive.
    raise Unknown('IPv6 探测结果无法判断')


def check_claude_in_vm(config, run):
    code, out = run(ssh_argv(config, REMOTE_CLAUDE))
    path = out.strip()
    if code != 0 or not path.startswith('/') or '\n' in path:
        return Result('claude', False, 'VM 内找不到官方 Claude Code；请在 VM 内按官方文档安装')
    return Result('claude', True, 'VM 内已安装 Claude Code')


CHECKS = (
    ('host-key', check_known_hosts), ('vm', check_vm_running), ('ssh', check_ssh),
    ('mounts', check_no_shared_mounts), ('protection', check_protection_unit),
    ('tailscale', check_tailscale), ('ipv4-exit', check_ipv4_exit),
    ('ipv6-exit', check_ipv6_blocked), ('claude', check_claude_in_vm),
)


def preflight(config, run=run_command):
    """Run checks in order and stop at the first that does not positively pass."""
    results = []
    for stage, check in CHECKS:
        try:
            result = check(config, run)
        except Unknown as exc:
            result = Result(stage, False, '状态未知（%s）' % exc)
        except Exception:  # any unexpected error is treated as unknown
            result = Result(stage, False, '状态未知（内部错误）')
        if result.stage != stage:
            result = Result(stage, False, '状态未知（内部错误）')
        results.append(result)
        if not result.ok:
            break
    return results


def report(results, stream):
    for result in results:
        stream.write('[%s] %s: %s\n' % ('ok' if result.ok else 'blocked', result.stage, result.message))


UNVERIFIED = ('以上是启动时快照，不是运行期强制保护。DNS、断线不回落和数据面默认阻断'
              '须由 VM 内防火墙保证，并按验收清单单独实测。')


def main(argv, run=run_command, execv=os.execvp, stream=sys.stderr):
    if len(argv) != 2 or argv[0] not in ('check', 'run'):
        stream.write('usage: launcher.py {check|run} CONFIG\n')
        return 2
    stream.write(REGION_NOTICE + '\n')
    config, message = load_config(argv[1])
    if config is None:
        stream.write('%s; launch blocked\n' % message)
        return 1
    results = preflight(config, run)
    report(results, stream)
    if not all(r.ok for r in results) or len(results) != len(CHECKS):
        stream.write('launch blocked\n')
        return 1
    stream.write(UNVERIFIED + '\n')
    if argv[0] == 'check':
        stream.write('preflight passed; not launching (check mode)\n')
        return 0
    stream.write('启动 VM 内的 Claude Code。退出 Claude Code 即结束会话；断线不会自动重连或重放请求。\n')
    stream.flush()
    argv_ssh = ssh_argv(config, REMOTE_SESSION, tty=True)
    execv(argv_ssh[0], argv_ssh)
    return 1  # only reached when execv is stubbed or fails to replace the process


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
