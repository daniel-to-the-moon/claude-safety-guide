"""Runs the example shortcut with fake ssh/limactl/curl; no VM or network is touched."""
import os
import pty
import select
import signal
import subprocess
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLE = os.path.join(ROOT, '虚拟Claude终端.command.example')

FAKES = {
    'ssh': '''if [ "$1" = -G ]; then echo "port 60022"; exit 0; fi
echo "ssh $*" | head -1 >> "$STATE/log"
[ ! -f "$STATE/drop" ] || exit 255
for last; do :; done
opts=; for a; do case $a in EXPECTED_IP=*) opts=$a;; esac; done
exec /bin/bash -c "$opts $last"''',
    'ssh-keyscan': '''if [ -f "$STATE/banner" ]; then echo "# 127.0.0.1:60022 SSH-2.0-Fake"; fi''',
    'limactl': '''echo "limactl $*" >> "$STATE/log"
case "$*" in
  *list*) cat "$STATE/status";;
  *start*) [ -f "$STATE/startfails" ] && exit 1; touch "$STATE/banner";;
  *stop*) [ -f "$STATE/stopfails" ] && exit 1;; esac; exit 0''',
    'curl': '''echo curl >> "$STATE/log"
if [ -s "$STATE/curlfails" ]; then sed -i.bak 1d "$STATE/curlfails"; exit 28; fi
cat "$STATE/trace"''',
    'systemctl': '[ ! -f "$STATE/guarddown" ]',
    'ip': '[ -f "$STATE/nonic" ] || echo "default via 192.0.2.1 dev eth0 proto dhcp"',
    'python3': '''for port; do :; done
echo "probe $3 $port" >> "$STATE/log"
if [ -f "$STATE/probe$port" ]; then exit "$(cat "$STATE/probe$port")"; fi
exit 42''',
    'sleep': 'echo "sleep $*" >> "$STATE/log"',
    'caffeinate': 'echo "caffeinate $*" >> "$STATE/log"',
}


def drain(master, stop):
    """Read the echo as a real terminal does; undrained output can block tty calls on macOS."""
    while not stop.is_set():
        if select.select([master], [], [], 0.05)[0]:
            try:
                if not os.read(master, 1024):
                    return
            except OSError:
                return


class ExampleCommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = self.tmp.name
        self.bin = os.path.join(self.home, 'bin')
        self.state = os.path.join(self.home, 'state')
        lima = os.path.join(self.home, '.local/share/ultra-my/lima/ultra-my')
        tools = os.path.join(self.home, '.local/share/ultra-my/tools/lima-2.3.0/bin')
        for path in (self.bin, self.state, lima, tools, os.path.join(self.home, '.local/bin')):
            os.makedirs(path)
        for name, body in FAKES.items():
            self.script(os.path.join(tools if name == 'limactl' else self.bin, name), body)
        self.script(os.path.join(self.home, '.local/bin/claude'), 'echo claude-ran >> "$STATE/log"')
        for name in ('ssh.config', 'ha.stderr.log'):
            with open(os.path.join(lima, name), 'w') as stream:
                stream.write('x\n')
        self.backup = os.path.join(lima, 'ha.stderr.log.before-restart')
        self.put('trace', 'ip=192.0.2.9\nloc=ZZ\n')
        with open(EXAMPLE, encoding='utf-8') as stream:
            text = stream.read()
        text = text.replace('请替换为你的预期公网IPv4', '192.0.2.9').replace('请替换为预期两位国家代码', 'ZZ')
        self.command = os.path.join(self.home, 'run.command')
        with open(self.command, 'w', encoding='utf-8') as stream:
            stream.write(text)

    def tearDown(self):
        self.tmp.cleanup()

    def script(self, path, body):
        with open(path, 'w') as stream:
            stream.write('#!/bin/bash\n' + body + '\n')
        os.chmod(path, 0o755)

    def put(self, name, text=''):
        with open(os.path.join(self.state, name), 'w') as stream:
            stream.write(text)

    def run_command(self, *args, **kwargs):
        """Returns (exit code, output, log). answer=None means stdin is not a terminal."""
        answer = kwargs.get('answer')
        env = {'HOME': self.home, 'STATE': self.state, 'LC_ALL': 'C',
               'PATH': self.bin + ':/usr/bin:/bin:/usr/sbin:/sbin'}
        argv = ['/bin/bash', self.command] + list(args)
        master = slave = reader = None
        stop = threading.Event()
        if answer is not None:
            master, slave = pty.openpty()
            reader = threading.Thread(target=drain, args=(master, stop))
            reader.start()
            os.write(master, answer.encode())
        proc = subprocess.Popen(argv, env=env, stdin=slave if answer is not None else subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            out, _ = proc.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            out, _ = proc.communicate()
            self.fail('timed out; output so far:\n' + out.decode('utf-8', 'replace'))
        finally:
            stop.set()
            if reader is not None:
                reader.join()
                os.close(master)
                os.close(slave)
        path = os.path.join(self.state, 'log')
        log = ''
        if os.path.exists(path):
            with open(path) as stream:
                log = stream.read()
        return proc.returncode, out.decode('utf-8', 'replace'), log

    def assert_vm_untouched(self, log):
        self.assertNotIn(' start ', log)
        self.assertNotIn(' stop ', log)

    def test_healthy_vm_launches_without_touching_lima(self):
        self.put('banner')
        code, out, log = self.run_command(answer='')
        self.assertEqual(code, 0, out)
        self.assertIn('claude-ran', log)
        self.assertNotIn('limactl', log)
        self.assertIn('ServerAliveInterval=15', log)
        self.assertIn('probe eth0 443', log)
        self.assertIn('probe eth0 53', log)

    def test_stopped_vm_starts_after_enter(self):
        self.put('status', 'Stopped\n')
        code, out, log = self.run_command(answer='\n')
        self.assertEqual(code, 0, out)
        self.assertIn('start ultra-my', log)
        self.assertNotIn(' stop ', log)
        self.assertIn('claude-ran', log)

    def test_stalled_vm_restarts_only_after_y(self):
        self.put('status', 'Running\n')
        code, out, log = self.run_command(answer='y\n')
        self.assertEqual(code, 0, out)
        self.assertLess(log.index('stop ultra-my'), log.index('start ultra-my'))
        self.assertNotIn('force', log)
        self.assertEqual(os.stat(self.backup).st_mode & 0o077, 0)
        self.assertIn('claude-ran', log)

    def test_stalled_vm_plain_enter_cancels(self):
        self.put('status', 'Running\n')
        code, _, log = self.run_command(answer='\n')
        self.assertEqual(code, 1)
        self.assert_vm_untouched(log)
        self.assertNotIn('claude-ran', log)

    def test_check_only_never_starts_or_restarts(self):
        for status in ('Stopped\n', 'Running\n'):
            self.put('status', status)
            code, _, log = self.run_command('--check-only', answer='y\n')
            self.assertEqual(code, 1)
            self.assert_vm_untouched(log)

    def test_without_terminal_never_starts_or_restarts(self):
        for status in ('Stopped\n', 'Running\n', 'Broken\n'):
            self.put('status', status)
            code, _, log = self.run_command()
            self.assertEqual(code, 1)
            self.assert_vm_untouched(log)

    def test_failed_stop_does_not_start(self):
        self.put('status', 'Running\n')
        self.put('stopfails')
        code, _, log = self.run_command(answer='y\n')
        self.assertEqual(code, 1)
        self.assertNotIn('start ultra-my', log)

    def test_failed_start_does_not_launch(self):
        self.put('status', 'Stopped\n')
        self.put('startfails')
        code, _, log = self.run_command(answer='\n')
        self.assertEqual(code, 1)
        self.assertNotIn('claude-ran', log)

    def test_check_only_passes_without_launching(self):
        self.put('banner')
        code, out, log = self.run_command('--check-only')
        self.assertEqual(code, 0, out)
        self.assertNotIn('claude-ran', log)
        self.assertNotIn('caffeinate', log)

    def test_exit_mismatch_blocks_without_retry(self):
        self.put('banner')
        for trace in ('ip=192.0.2.8\nloc=ZZ\n', 'ip=192.0.2.9\nloc=YY\n'):
            self.put('log')
            self.put('trace', trace)
            code, _, log = self.run_command(answer='')
            self.assertEqual(code, 1)
            self.assertEqual(log.count('curl'), 1)
            self.assertNotIn('claude-ran', log)

    def test_exit_query_retries_are_bounded(self):
        self.put('banner')
        self.put('curlfails', 'x\nx\n')
        code, out, log = self.run_command(answer='')
        self.assertEqual(code, 0, out)
        self.assertEqual(log.count('curl'), 3)
        self.assertIn('第 2 次', out)
        self.assertNotIn('第 3 次', out)
        self.assertNotIn('Terminated', out)
        self.put('log')
        self.put('curlfails', 'x\n' * 20)
        code, out, log = self.run_command(answer='')
        self.assertEqual(code, 1)
        self.assertEqual(log.count('curl'), 8)
        self.assertEqual(log.count('sleep 15'), 7)
        self.assertIn('curl 状态 28', out)
        self.assertNotIn('claude-ran', log)

    def test_guard_down_blocks(self):
        self.put('banner')
        self.put('guarddown')
        code, _, log = self.run_command(answer='')
        self.assertEqual(code, 1)
        self.assertNotIn('claude-ran', log)

    def test_guard_rules_missing_blocks_even_if_service_is_active(self):
        self.put('banner')
        for port in ('443', '53'):
            for result in ('0', '1', '127'):  # sent, unexpected error, python missing
                self.put('log')
                self.put('probe' + port, result)
                code, out, log = self.run_command(answer='')
                self.assertEqual(code, 1, out)
                self.assertIn('防护规则没有拦住直连', out)
                self.assertNotIn('curl', log)
                self.assertNotIn('claude-ran', log)
            os.remove(os.path.join(self.state, 'probe' + port))

    def test_unknown_interface_blocks(self):
        self.put('banner')
        self.put('nonic')
        code, _, log = self.run_command(answer='')
        self.assertEqual(code, 1)
        self.assertNotIn('claude-ran', log)

    def test_dropped_connection_explains_how_to_resume(self):
        self.put('banner')
        self.put('drop')
        code, out, _ = self.run_command(answer='')
        self.assertEqual(code, 255)
        self.assertIn('--continue', out)

    def test_unedited_example_refuses_to_run(self):
        proc = subprocess.run(['/bin/bash', EXAMPLE], env={'HOME': self.home, 'PATH': '/usr/bin:/bin'},
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=10)
        self.assertEqual(proc.returncode, 1)


if __name__ == '__main__':
    unittest.main()
