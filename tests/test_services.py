import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ServiceTests(unittest.TestCase):
    def test_login_agent(self):
        source = (ROOT / 'infra/macos/login.sh').read_text()
        xml = source.split("<<'PLIST'\n")[1].split('\nPLIST')[0]
        agent = plistlib.loads(xml.encode())
        self.assertTrue(agent['RunAtLoad'])
        self.assertEqual(agent['EnvironmentVariables']['TAILSCALE_BE_CLI'], '1')
        self.assertIn('--accept-dns=false', agent['ProgramArguments'][-1])

    def run_auto(self, error, disabled=False):
        with tempfile.TemporaryDirectory() as home:
            config = Path(home) / '.ssh/lab.conf'
            config.parent.mkdir()
            config.write_text('    ProxyCommand false\n' if disabled else 'Host lab-lan\n')
            source = (ROOT / 'infra/wsl/lab-tunnel').read_text()
            # Replace only the OS boundaries. Never open a socket in unit tests.
            source = source.replace('/usr/bin/ssh', 'mock_ssh')
            source = source.replace('[[ -S "$socket" ]]', 'true')
            source = source.replace('timeout 6 "$cli" ip -4', 'true')
            stub = """mock_ssh() { echo "$*"; if [[ -n "$ERROR" ]]; then echo "$ERROR" >&2; return 255; fi; }
"""
            source = source.replace('exec mock_ssh', 'exec echo')
            return subprocess.run(['bash', '-c', stub + source, 'test', 'auto'],
                                  env=dict(os.environ, HOME=home, ERROR=error),
                                  text=True, capture_output=True)

    def test_lan_first(self):
        result = self.run_auto('')
        self.assertEqual(result.returncode, 0)
        self.assertIn('lab-lan', result.stdout)
        self.assertNotIn('lab-overlay', result.stdout)

    def test_fallback(self):
        for error in ('Connection timed out', 'No route to host', 'Connection refused'):
            result = self.run_auto('ssh: connect to host example port 40000: ' + error)
            self.assertIn('lab-overlay', result.stdout)
        self.assertIn('lab-overlay', self.run_auto('', True).stdout)

    def test_reject(self):
        for error in ('Host key verification failed.', 'Permission denied (publickey).',
                      'Error: remote port forwarding failed'):
            result = self.run_auto(error)
            self.assertEqual(result.returncode, 64)
            self.assertNotIn('lab-overlay', result.stdout)

class WizardTests(unittest.TestCase):
    def test_setup(self):
        import configure
        import json
        from unittest.mock import patch
        from tests.test_render import sample
        with tempfile.TemporaryDirectory() as home, patch.object(configure, 'ROOT', Path(home)):
            path = Path(home) / 'local/settings.json'
            with patch('builtins.input', side_effect=map(str, sample().values())):
                configure.main()
            self.assertEqual(json.loads(path.read_text()), sample())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(SystemExit):
                configure.main()
