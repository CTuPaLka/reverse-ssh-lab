#!/usr/bin/env bash
# Disposable Linux CI runner only. Both servers listen on loopback.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "$RUNNER_OS" == Linux ]] || exit 64
tmp=$(mktemp -d "$HOME/ssh-lab.XXXXXXXX")
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  rm -rf -- "$tmp"
}
trap cleanup EXIT
sudo mkdir -p /run/sshd
ssh-keygen -q -t ed25519 -N '' -f "$tmp/client"
for host in mac linux; do
  port=40201
  [[ $host == linux ]] && port=40202
  ssh-keygen -q -t ed25519 -N '' -f "$tmp/$host"
  echo "lab-$host $(cat "$tmp/$host.pub")" >> "$tmp/known"
  cat > "$tmp/$host.conf" <<END
Port $port
ListenAddress 127.0.0.1
HostKey $tmp/$host
PidFile $tmp/$host.pid
AuthorizedKeysFile $tmp/client.pub
AuthenticationMethods publickey
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowUsers $USER
GatewayPorts no
UsePAM yes
END
  /usr/sbin/sshd -D -e -f "$tmp/$host.conf" &
  pids+=("$!")
done
python3 - "$tmp" <<'PY'
import getpass, sys
from pathlib import Path
from tests.test_render import sample
from render import render
for name, data in render(dict(sample(), linux_user=getpass.getuser(),
                              mac_user=getpass.getuser())).items():
    if name.endswith('.conf'):
        (Path(sys.argv[1]) / name.split('/')[0]).with_suffix('.cfg').write_text(data)
PY
args=(-o "UserKnownHostsFile=$tmp/known" -i "$tmp/client" -o LogLevel=ERROR)
for attempt in {1..10}; do
  ssh -F "$tmp/wsl.cfg" "${args[@]}" -o HostName=127.0.0.1 -o ProxyCommand=none -o ClearAllForwardings=yes lab-overlay true && break
  sleep 1
done
# Exercise the installed auto launcher against loopback with isolated test keys.
mkdir -m 700 "$tmp/.ssh"
{
  echo 'Host lab-lan'
  echo '    HostName 127.0.0.1'
  echo "    IdentityFile $tmp/client"
  echo "    UserKnownHostsFile $tmp/known"
  sed '/ProxyCommand false/d' "$tmp/wsl.cfg"
} > "$tmp/.ssh/lab.conf"
HOME="$tmp" bash infra/wsl/lab-tunnel auto &
pids+=("$!")
for attempt in {1..10}; do
  if [[ $(ssh -F "$tmp/macos.cfg" "${args[@]}" lab-linux 'echo tunnel-ok') == tunnel-ok ]]; then
    echo 'Verified reverse SSH round trip'
    exit 0
  fi
  sleep 1
done
exit 1
