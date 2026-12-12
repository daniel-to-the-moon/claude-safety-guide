import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'launcher.py')
sys.path.insert(0, ROOT)
import launcher  # noqa: E402

# Documentation-range and fictional values only (RFC 5737 / RFC 6598 / public resolver).
EXPECTED_EXIT = '8.8.8.8'
OTHER_EXIT = '1.1.1.1'
EXIT_NODE = '100.64.0.1'

TS_OK = json.dumps({'BackendState': 'Running',
                    'ExitNodeStatus': {'Online': True, 'TailscaleIPs': [EXIT_NODE + '/32', 'fd7a:115c:a1e0::1/128']}})


def base_config(known_hosts):
    return {'vm': 'example-vm', 'ssh_host': '192.0.2.2', 'ssh_user': 'example', 'ssh_port': 22,
            'expected_exit_ip': EXPECTED_EXIT, 'exit_node_ip': EXIT_NODE, 'known_hosts': known_hosts,
            'identity_file': '/example/.lima/_config/user',
            'protection_unit': 'egress-guard.service', 'user_in_supported_region': True}


class FakeRunner:
    """Answers each command by matching a key substring; records every argv."""

    def __init__(self, overrides=None):
        self.calls = []
        self.answers = {
            'ssh-keygen': (0, '# Host found\n'),
            'limactl': (0, json.dumps({'name': 'example-vm', 'status': 'Running'}) + '\n'),
            'echo launcher-ok': (0, 'launcher-ok\n'),
            'findmnt': (0, ''),
            'systemctl': (0, 'active\n'),
            'tailscale status': (0, TS_OK),
            'api.ipify.org': (0, EXPECTED_EXIT + '\n'),
            'icanhazip': (0, EXPECTED_EXIT + '\n'),
            'api6.ipify.org': (7, ''),
            'command -v claude': (0, '/home/example/.local/bin/claude\n'),
        }
        self.answers.update(overrides or {})

    def __call__(self, argv, timeout=None):
        self.calls.append(list(argv))
        joined = ' '.join(argv)
        # Longest key first so 'api6.ipify.org' wins over 'api.ipify.org'-like prefixes.
        for key in sorted(self.answers, key=len, reverse=True):
            if key in joined:
                answer = self.answers[key]
                if isinstance(answer, Exception):
                    raise answer
                return answer
        raise AssertionError('unexpected command: %r' % (argv,))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.known_hosts = os.path.join(self.tmp.name, 'known_hosts')
        with open(self.known_hosts, 'w') as stream:
            stream.write('192.0.2.2 ssh-ed25519 AAAAexample\n')
        os.chmod(self.known_hosts, 0o600)
        self.config = base_config(self.known_hosts)

    def tearDown(self):
        self.tmp.cleanup()

    def write_config(self, data):
        path = os.path.join(self.tmp.name, 'config.json')
        with open(path, 'w') as stream:
            if isinstance(data, str):
                stream.write(data)
            else:
                json.dump(data, stream)
        return path

    def run_main(self, mode, overrides=None, config=None):
        path = self.write_config(config if config is not None else self.config)
        runner = FakeRunner(overrides)
        execs = []
        out = io.StringIO()
        code = launcher.main([mode, path], run=runner, execv=lambda f, a: execs.append(a), stream=out)
        return code, out.getvalue(), execs, runner


class ConfigurationTests(Base):
    def test_missing_configuration_fails_closed_without_traceback(self):
        result = subprocess.run([sys.executable, SCRIPT, 'check', '/nonexistent/config.json'],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('configuration unavailable', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    def test_invalid_config_is_rejected_without_echoing_values(self):
        code, out, execs, _ = self.run_main('run', config={'vm': 'SECRET;evil'})
        self.assertEqual(code, 1)
        self.assertIn('invalid configuration', out)
        self.assertNotIn('SECRET', out)
        self.assertEqual(execs, [])

    def test_fifo_configuration_is_rejected_without_blocking(self):
        path = os.path.join(self.tmp.name, 'fifo')
        os.mkfifo(path)
        try:
            result = subprocess.run([sys.executable, SCRIPT, 'check', path], stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, universal_newlines=True, timeout=5)
        except subprocess.TimeoutExpired:
            self.fail('configuration read blocked on FIFO')
        self.assertEqual(result.returncode, 1)
        self.assertIn('configuration unavailable', result.stderr)

    def test_duplicate_configuration_fields_are_rejected(self):
        raw = json.dumps(self.config)[:-1] + ', "vm": "other-vm"}'
        code, out, _, _ = self.run_main('check', config=raw)
        self.assertIn('invalid configuration', out)

    def test_supported_region_confirmation_is_required(self):
        for value in (False, 'true', 1, None):
            self.config['user_in_supported_region'] = value
            code, out, execs, _ = self.run_main('run')
            self.assertEqual(code, 1, value)
            self.assertIn('invalid configuration', out)
            self.assertEqual(execs, [])

    def test_region_notice_is_always_printed(self):
        _, out, _, _ = self.run_main('check', config={})
        self.assertIn('Claude 支持地区', out)
        self.assertIn('不代表运行期隔离', out)
        self.assertNotIn('保证', out)

    def test_injection_attempts_are_rejected(self):
        bad = {
            'vm': 'vm;rm -rf ~', 'ssh_user': 'root$(id)', 'ssh_host': 'example.com',
            'protection_unit': 'x.service; reboot', 'known_hosts': 'relative/path', 'identity_file': '~/.lima/x',
            'expected_exit_ip': '10.0.0.1', 'exit_node_ip': '100.64.0.1%eth0', 'ssh_port': '22',
        }
        for key, value in bad.items():
            config = dict(self.config)
            config[key] = value
            code, out, execs, runner = self.run_main('run', config=config)
            self.assertEqual(code, 1, key)
            self.assertIn('invalid configuration', out, key)
            self.assertEqual(runner.calls, [], key)
            self.assertEqual(execs, [])

    def test_ipv6_expected_exit_is_not_supported(self):
        self.config['expected_exit_ip'] = '2001:4860:4860::8888'
        code, out, _, _ = self.run_main('check')
        self.assertIn('invalid configuration', out)

    def test_usage_error(self):
        out = io.StringIO()
        self.assertEqual(launcher.main(['launch'], stream=out), 2)


class PreflightTests(Base):
    def assertBlockedAt(self, stage, overrides=None, mode='run'):
        code, out, execs, runner = self.run_main(mode, overrides)
        self.assertEqual(code, 1, out)
        self.assertIn('[blocked] %s:' % stage, out)
        self.assertIn('launch blocked', out)
        self.assertEqual(execs, [], 'must not launch when %s fails' % stage)
        return out, runner

    def test_all_checks_pass_then_check_mode_does_not_launch(self):
        code, out, execs, _ = self.run_main('check')
        self.assertEqual(code, 0, out)
        self.assertEqual(execs, [])
        self.assertIn('不是运行期强制保护', out)

    def test_run_mode_execs_ssh_into_vm_never_host_claude(self):
        code, out, execs, _ = self.run_main('run')
        self.assertEqual(len(execs), 1, out)
        argv = execs[0]
        self.assertEqual(argv[0], 'ssh')
        self.assertIn('StrictHostKeyChecking=yes', argv)
        self.assertIn('UserKnownHostsFile=' + self.known_hosts, argv)
        self.assertIn('-F', argv)
        self.assertEqual(argv[argv.index('-F') + 1], '/dev/null')
        self.assertIn('ForwardAgent=no', argv)
        self.assertIn('IdentityFile=/example/.lima/_config/user', argv)
        self.assertIn('IdentitiesOnly=yes', argv)
        self.assertIn('-tt', argv)
        self.assertEqual(argv[-2:], ['192.0.2.2', launcher.REMOTE_SESSION])

    def test_every_probe_uses_strict_ssh(self):
        _, _, _, runner = self.run_main('check')
        ssh_calls = [c for c in runner.calls if c[0] == 'ssh']
        self.assertGreaterEqual(len(ssh_calls), 7)
        for call in ssh_calls:
            self.assertIn('StrictHostKeyChecking=yes', call)
            self.assertIn('BatchMode=yes', call)
            self.assertNotIn('claude', ' '.join(call[:-1]))

    def test_no_config_value_reaches_remote_command(self):
        _, _, _, runner = self.run_main('check')
        for call in runner.calls:
            if call[0] == 'ssh':
                remote = call[-1]
                for value in (self.known_hosts, 'example-vm', EXIT_NODE, EXPECTED_EXIT):
                    self.assertNotIn(value, remote)

    def test_known_hosts_missing(self):
        os.remove(self.known_hosts)
        self.assertBlockedAt('host-key')

    def test_known_hosts_group_writable(self):
        os.chmod(self.known_hosts, 0o664)
        self.assertBlockedAt('host-key')

    def test_known_hosts_without_vm_entry(self):
        self.assertBlockedAt('host-key', {'ssh-keygen': (1, '')})

    def test_vm_missing(self):
        self.assertBlockedAt('vm', {'limactl': (1, '')})

    def test_vm_stopped_is_not_started(self):
        out, runner = self.assertBlockedAt('vm', {'limactl': (0, json.dumps({'name': 'example-vm', 'status': 'Stopped'}))})
        self.assertFalse(any('start' in c for c in runner.calls))

    def test_vm_output_garbled(self):
        self.assertBlockedAt('vm', {'limactl': (0, 'not json')})

    def test_limactl_not_installed(self):
        self.assertBlockedAt('vm', {'limactl': launcher.Unknown('命令不可用')})

    def test_ssh_failure_or_changed_host_key(self):
        self.assertBlockedAt('ssh', {'echo launcher-ok': (255, '')})

    def test_ssh_timeout(self):
        out, _ = self.assertBlockedAt('ssh', {'echo launcher-ok': launcher.Unknown('超时')})
        self.assertIn('状态未知', out)

    def test_host_directory_is_mounted(self):
        self.assertBlockedAt('mounts', {'findmnt': (0, '/Users/example\n')})

    def test_mount_listing_fails(self):
        self.assertBlockedAt('mounts', {'findmnt': (127, '')})

    def test_protection_service_inactive(self):
        self.assertBlockedAt('protection', {'systemctl': (3, 'inactive\n')})

    def test_tailscale_stopped(self):
        self.assertBlockedAt('tailscale', {'tailscale status': (0, json.dumps({'BackendState': 'Stopped'}))})

    def test_tailscale_no_exit_node(self):
        self.assertBlockedAt('tailscale', {'tailscale status': (0, json.dumps({'BackendState': 'Running'}))})

    def test_tailscale_exit_node_offline(self):
        status = {'BackendState': 'Running', 'ExitNodeStatus': {'Online': False, 'TailscaleIPs': [EXIT_NODE + '/32']}}
        self.assertBlockedAt('tailscale', {'tailscale status': (0, json.dumps(status))})

    def test_tailscale_wrong_exit_node(self):
        status = {'BackendState': 'Running', 'ExitNodeStatus': {'Online': True, 'TailscaleIPs': ['100.64.0.9/32']}}
        self.assertBlockedAt('tailscale', {'tailscale status': (0, json.dumps(status))})

    def test_tailscale_garbled(self):
        self.assertBlockedAt('tailscale', {'tailscale status': (0, '{')})

    def test_exit_mismatch_does_not_echo_address(self):
        out, _ = self.assertBlockedAt('ipv4-exit', {'icanhazip': (0, OTHER_EXIT + '\n')})
        self.assertNotIn(OTHER_EXIT, out)
        self.assertNotIn(EXPECTED_EXIT, out)

    def test_exit_query_fails(self):
        self.assertBlockedAt('ipv4-exit', {'api.ipify.org': (28, '')})

    def test_exit_query_garbage(self):
        self.assertBlockedAt('ipv4-exit', {'api.ipify.org': (0, '<html>captive portal</html>')})

    def test_ipv6_egress_present(self):
        self.assertBlockedAt('ipv6-exit', {'api6.ipify.org': (0, '2001:db8::1')})

    def test_ipv6_connected_but_later_error_is_not_blocked(self):
        # e.g. curl 60 (TLS) or 22 (HTTP error) after an IPv6 connection was made
        for code in (60, 22, 28):
            self.assertBlockedAt('ipv6-exit', {'api6.ipify.org': (code, '2001:db8::1')})

    def test_ipv6_inconclusive_failures_block(self):
        for code in (6, 35, 60, 255, 127):
            out, _ = self.assertBlockedAt('ipv6-exit', {'api6.ipify.org': (code, '')})
            self.assertIn('状态未知', out)

    def test_ipv6_connect_timeout_counts_as_blocked(self):
        code, out, execs, _ = self.run_main('check', {'api6.ipify.org': (28, '')})
        self.assertEqual(code, 0, out)

    def test_claude_missing_in_vm(self):
        self.assertBlockedAt('claude', {'command -v claude': (1, '')})

    def test_unexpected_exception_is_unknown(self):
        out, _ = self.assertBlockedAt('claude', {'command -v claude': RuntimeError('boom')})
        self.assertIn('内部错误', out)
        self.assertNotIn('boom', out)

    def test_stops_at_first_failure(self):
        _, runner = self.assertBlockedAt('vm', {'limactl': (1, '')})
        self.assertFalse(any(c[0] == 'ssh' for c in runner.calls))


class RunCommandTests(unittest.TestCase):
    def test_missing_binary_is_unknown(self):
        with self.assertRaises(launcher.Unknown):
            launcher.run_command(['/nonexistent/binary'])

    def test_timeout_is_unknown(self):
        with self.assertRaises(launcher.Unknown):
            launcher.run_command([sys.executable, '-c', 'import time; time.sleep(5)'], timeout=0.5)


if __name__ == '__main__':
    unittest.main()
