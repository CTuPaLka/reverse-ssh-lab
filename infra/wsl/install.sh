#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../.."
test -r generated/wsl/ssh.conf || { echo 'Run python3 render.py first' >&2; exit 1; }
unit=reverse-ssh@.service
for path in "$HOME/.ssh/lab.conf" "$HOME/.local/bin/lab-tunnel" "$HOME/.config/systemd/user/$unit"; do
  [[ ! -e "$path" ]] || { echo "Already exists: $path" >&2; exit 1; }
done
ssh -G -T -F generated/wsl/ssh.conf lab-overlay >/dev/null
systemctl --user show-environment >/dev/null
install -Dm600 generated/wsl/ssh.conf ~/.ssh/lab.conf
install -Dm755 infra/wsl/lab-tunnel ~/.local/bin/lab-tunnel
install -Dm644 "infra/wsl/$unit" "$HOME/.config/systemd/user/$unit"
systemctl --user daemon-reload
echo 'Installed. Start one instance: systemctl --user start reverse-ssh@auto'
