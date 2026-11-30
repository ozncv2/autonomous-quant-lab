#!/usr/bin/env bash
set -euo pipefail

NATIVE_REPOSITORY=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$NATIVE_REPOSITORY"
if [ ! -x "$NATIVE_REPOSITORY/.venv/bin/python" ]; then
    NATIVE_PYTHON=${NATIVE_PYTHON:-python3}
    "$NATIVE_PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 13) else "Python 3.13 or newer is required")'
    "$NATIVE_PYTHON" -m venv "$NATIVE_REPOSITORY/.venv"
fi
"$NATIVE_REPOSITORY/.venv/bin/python" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 13) else "The native environment requires Python 3.13 or newer")'
if ! "$NATIVE_REPOSITORY/.venv/bin/python" -c 'import pip' >/dev/null 2>&1; then
    "$NATIVE_REPOSITORY/.venv/bin/python" -m ensurepip --upgrade
fi
"$NATIVE_REPOSITORY/.venv/bin/python" -m pip install -r "$NATIVE_REPOSITORY/requirements-native.txt"
"$NATIVE_REPOSITORY/.venv/bin/python" -m pip install --no-deps -e "$NATIVE_REPOSITORY"
"$NATIVE_REPOSITORY/.venv/bin/python" -B -m lab native --root "$NATIVE_REPOSITORY" bootstrap "$@"
