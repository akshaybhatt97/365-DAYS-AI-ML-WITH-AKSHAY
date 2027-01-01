#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
 for py in python3.12 python3.13 python3; do
  if command -v "$py" >/dev/null && "$py" -c 'import sys; sys.exit(sys.version_info < (3,10))'; then
   "$py" -m venv .venv
   break
  fi
 done
fi
[ -x .venv/bin/python ] || { echo "Install Python 3.12 first"; exit 1; }
.venv/bin/python -m pip install -q -r requirements.txt
exec .venv/bin/python dashboard.py
