#!/bin/bash
set -eu
cli=/Applications/Tailscale.app/Contents/MacOS/Tailscale
case "${1:-}" in
  --apply) "$cli" set --accept-dns=false --accept-routes=false ;;
  '') ;;
  *) exit 64 ;;
esac
"$cli" ip -4
