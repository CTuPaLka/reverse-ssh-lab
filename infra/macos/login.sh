#!/bin/bash
set -eu
label=local.reverse-ssh-lab.tailscale
domain="gui/$(id -u)"
file="$HOME/Library/LaunchAgents/$label.plist"
case "${1:-}" in
  install)
    test -x /Applications/Tailscale.app/Contents/MacOS/Tailscale
    mkdir -p "$HOME/Library/LaunchAgents"
    [[ ! -e "$file" ]] || { echo "Already installed: $file" >&2; exit 1; }
    umask 077
    cat > "$file" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>Label</key><string>local.reverse-ssh-lab.tailscale</string>
<key>RunAtLoad</key><true/>
<key>EnvironmentVariables</key><dict><key>TAILSCALE_BE_CLI</key><string>1</string></dict>
<key>ProgramArguments</key><array>
<string>/bin/bash</string><string>-c</string>
<string>/Applications/Tailscale.app/Contents/MacOS/Tailscale up --accept-dns=false --accept-routes=false --timeout=60s; exit $?</string>
</array></dict></plist>
PLIST
    plutil -lint "$file"
    launchctl bootstrap "$domain" "$file" ;;
  status) launchctl print "$domain/$label" ;;
  remove)
    if launchctl print "$domain/$label" >/dev/null 2>&1; then
      launchctl bootout "$domain/$label"
    fi
    rm -f -- "$file" ;;
  *) echo 'Usage: login.sh install|status|remove' >&2; exit 64 ;;
esac
