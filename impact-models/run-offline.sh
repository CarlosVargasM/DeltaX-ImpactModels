#!/usr/bin/env bash
# Fail closed if network isolation cannot be established.
set -euo pipefail
if [[ "$(id -u)" == 0 ]]; then
  exec unshare --net -- "$@"
fi
exec sudo -E unshare --net -- setpriv --reuid="$(id -u)" --regid="$(id -g)" --init-groups env PATH="$PATH" HOME="$HOME" "$@"
