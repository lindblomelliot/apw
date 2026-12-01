#!/usr/bin/env bash
# Run once in this folder:  bash setup.sh
# Creates .venv, installs the packages, registers the Jupyter kernel and opens the notebook in VS Code.
set -e
cd "$(dirname "$0")"

PACKAGES="ipykernel numpy pandas polars pyarrow matplotlib jinja2"

# Find Python 3.10 or newer
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo "No Python 3.10 or newer found. Install it from https://www.python.org/downloads/ and run this again."
  exit 1
fi
echo "==> Using $($PY --version)"

[ -x .venv/bin/python ] || "$PY" -m venv .venv
echo "==> Installing packages (may take a minute)"
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q $PACKAGES

# Register the kernel that trading.ipynb points to
.venv/bin/python -m ipykernel install --user --name trading-workshop --display-name "Trading workshop (.venv)" >/dev/null
echo "==> Done! Kernel: Trading workshop (.venv)"

if command -v code >/dev/null 2>&1; then
  code . trading.ipynb
elif [ "$(uname)" = "Darwin" ] && open -Ra "Visual Studio Code" 2>/dev/null; then
  open -a "Visual Studio Code" . trading.ipynb
else
  echo "Open this folder in VS Code, then open trading.ipynb."
fi
