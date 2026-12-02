import os
import json
import tempfile
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, 'launcher.py')


class LauncherTests(unittest.TestCase):
    def test_missing_configuration_fails_closed_without_traceback(self):
        result = subprocess.run([sys.executable, SCRIPT, 'check', '/nonexistent/config.json'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('configuration unavailable', result.stderr)
        self.assertNotIn('Traceback', result.stderr)


    def test_invalid_config_is_rejected_without_echoing_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'config.json')
            with open(path, 'w') as stream:
                json.dump({'vm': 'SECRET;evil'}, stream)
            result = subprocess.run([sys.executable, SCRIPT, 'check', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('invalid configuration', result.stderr)
            self.assertNotIn('SECRET', result.stderr + result.stdout)

    def test_fifo_configuration_is_rejected_without_blocking(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'fifo')
            os.mkfifo(path)
            try:
                result = subprocess.run([sys.executable, SCRIPT, 'check', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=2)
            except subprocess.TimeoutExpired:
                self.fail('configuration read blocked on FIFO')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('configuration unavailable', result.stderr)

    def test_duplicate_configuration_fields_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'config.json')
            with open(path, 'w') as stream:
                stream.write('{"vm":"bad", "vm":"example-vm", "ssh_host":"192.0.2.2", "ssh_user":"example", "ssh_port":22, "expected_exit_ip":"8.8.8.8", "exit_node_ip":"100.64.0.1", "known_hosts":"/example/known_hosts"}')
            result = subprocess.run([sys.executable, SCRIPT, 'check', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            self.assertIn('invalid configuration', result.stderr)

    def test_valid_configuration_is_still_blocked_without_protection_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, 'config.json')
            config = {'vm': 'example-vm', 'ssh_host': '192.0.2.2', 'ssh_user': 'example', 'ssh_port': 22, 'expected_exit_ip': '8.8.8.8', 'exit_node_ip': '100.64.0.1', 'known_hosts': '/example/known_hosts'}
            with open(path, 'w') as stream:
                json.dump(config, stream)
            result = subprocess.run([sys.executable, SCRIPT, 'check', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('runtime protection unverified', result.stderr)


if __name__ == '__main__':
    unittest.main()
