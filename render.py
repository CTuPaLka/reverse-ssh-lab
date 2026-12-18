"""Generate private per-host files. No credentials or network access required."""
import ipaddress
import json
from pathlib import Path
import re
from string import Template

ROOT = Path(__file__).resolve().parent


def render(config):
    values = dict(config)
    expected = json.loads((ROOT / "settings.example.json").read_text())
    if values.keys() != expected.keys():
        raise ValueError("Check field names against settings.example.json")
    for field in ("mac_user", "linux_user"):
        if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_.-]*", values[field]):
            raise ValueError(field)
    for field in ("mac_ssh", "linux_ssh", "local_entry"):
        port = values[field]
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError(field)
    if values["local_entry"] < 1024 or values["local_entry"] == values["mac_ssh"]:
        raise ValueError("Choose a free non-privileged local_entry")
    for field in ("mac_vpn", "windows_vpn"):
        if ipaddress.IPv4Address(str(values[field])) not in ipaddress.ip_network("100.64.0.0/10"):
            raise ValueError(field)
    if values["mac_vpn"] == values["windows_vpn"]:
        raise ValueError("VPN addresses must differ")
    lan = values["mac_lan"]
    values["lan_block"] = ""
    if lan != "":
        ip = ipaddress.IPv4Address(str(lan))
        if not any(ip in ipaddress.ip_network(net) for net in
                   ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            raise ValueError("mac_lan")
        values["lan_block"] = f"Host lab-lan\n    HostName {ip}"
    else:
        # Prevent a missing LAN alias from resolving via DNS.
        values["lan_block"] = "Host lab-lan\n    ProxyCommand false"
    files = {}
    for name in ("macos/ssh.conf", "wsl/ssh.conf", "tailscale/grant.json.in"):
        source = ROOT / "infra" / name
        files[name.removesuffix(".in")] = Template(source.read_text()).substitute(values)
    return files


if __name__ == "__main__":
    files = render(json.loads((ROOT / "local/settings.json").read_text()))
    for name, body in files.items():
        path = ROOT / "generated" / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_text(body)
        path.chmod(0o600)
        print(name)
