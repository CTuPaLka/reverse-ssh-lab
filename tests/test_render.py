import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from render import render


def sample():
    return dict(mac_vpn="100.100.10.11", windows_vpn="100.100.10.12",
                mac_lan="", mac_user="client", linux_user="developer",
                mac_ssh=40201, linux_ssh=40202, local_entry=40203)


class ConfigTest(unittest.TestCase):
    def test_only_one_grant(self):
        grant = json.loads(render(sample())["tailscale/grant.json"])
        self.assertEqual(grant, {"grants": [{"src": ["100.100.10.12"],
                         "dst": ["100.100.10.11"], "ip": ["tcp:40201"]}]})

    def test_reject_unsafe_values(self):
        for key, value in [("local_entry", 0), ("mac_ssh", True),
                           ("mac_user", "x\nProxyCommand bad"),
                           ("mac_vpn", "127.0.0.1"), ("mac_lan", "8.8.8.8"),
                           ("windows_vpn", sample()["mac_vpn"])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                render(dict(sample(), **{key: value}))

    def test_openssh(self):
        with tempfile.TemporaryDirectory() as tmp:
            for lan in ("", "192.168.10.20"):
                files = render(dict(sample(), mac_lan=lan))
                for alias in ("lab-linux", "lab-overlay", "lab-lan"):
                    path = Path(tmp) / "config"
                    mac = alias == "lab-linux"
                    path.write_text(files["macos/ssh.conf" if mac else "wsl/ssh.conf"])
                    out = subprocess.check_output(["ssh", "-G", "-F", str(path), alias],
                                                  text=True)
                    self.assertRegex(out, r"stricthostkeychecking (true|yes)")
                    if mac:
                        self.assertIn("port 40203", out)
                    else:
                        self.assertIn("remoteforward [127.0.0.1]:40203", out)
                    if alias == "lab-overlay":
                        self.assertIn("tailscale.exe", out)
                    elif alias == "lab-lan":
                        self.assertIn("hostname " + lan if lan else "proxycommand false", out)
