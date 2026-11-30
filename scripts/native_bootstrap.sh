#!/usr/bin/env bash
set -euo pipefail

NATIVE_PYTHON=${NATIVE_PYTHON:-python3}
NATIVE_FORBIDDEN_PATH='(^|[\\/;:])[Gg]([:|]|\$([\\/]|$))'
for NATIVE_LAUNCH_PATH in "$0" "$NATIVE_PYTHON" "$PWD" "$PATH"; do
    if [[ "$NATIVE_LAUNCH_PATH" =~ $NATIVE_FORBIDDEN_PATH ]]; then
        printf '%s\n' 'Native setup refuses G: paths before launching Python' >&2
        exit 2
    fi
done
NATIVE_REPOSITORY=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
exec "$NATIVE_PYTHON" -E -S -B "$NATIVE_REPOSITORY/scripts/native_setup.py" --root "$NATIVE_REPOSITORY" "$@"
