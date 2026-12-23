#!/bin/sh
set -e
cd "$(dirname "$0")"
for tool in git python3; do
  command -v "$tool" >/dev/null || { echo "Install $tool with your package manager, then run this again."; exit 1; }
done
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r gateway/requirements.txt
case "$1" in
  tools)
    command -v rea >/dev/null || npm install -g rea-agents@7.1.0 || echo "REA not installed: needs Node.js and npm."
    exec .venv/bin/python scripts/install_tools.py ;;
  login) exec .venv/bin/python gateway/login.py ;;
esac
if command -v rea >/dev/null && [ ! -f gateway/tools.json ]; then .venv/bin/python scripts/install_tools.py; fi
[ -f gateway/.env ] || .venv/bin/python gateway/login.py
exec .venv/bin/python gateway/gateway.py "$@"
