#!/usr/bin/env bash
set -euo pipefail

NATIVE_PYTHON=${NATIVE_PYTHON:-python3}
NATIVE_FORBIDDEN_PATH='(^|[\\/;:])[Gg]([:|]|\$([\\/]|$))'
for NATIVE_LAUNCH_PATH in "$0" "$NATIVE_PYTHON" "$PWD"; do
    if [[ "$NATIVE_LAUNCH_PATH" =~ $NATIVE_FORBIDDEN_PATH ]]; then
        printf '%s\n' 'Native setup refuses G: paths before launching Python' >&2
        exit 2
    fi
done
NATIVE_PATH_SEPARATOR=':'
if [[ "$PATH" == *';'* ]]; then NATIVE_PATH_SEPARATOR=';'; fi
IFS="$NATIVE_PATH_SEPARATOR" read -r -a NATIVE_PATH_ENTRIES <<< "$PATH"
NATIVE_SAFE_PATH=''
for ((NATIVE_INDEX=0; NATIVE_INDEX<${#NATIVE_PATH_ENTRIES[@]}; NATIVE_INDEX++)); do
    NATIVE_PATH_ENTRY=${NATIVE_PATH_ENTRIES[NATIVE_INDEX]}
    if [[ "$NATIVE_PATH_SEPARATOR" == ':' && "$NATIVE_PATH_ENTRY" =~ (^|[\\/])[A-Za-z]$ ]] && ((NATIVE_INDEX+1<${#NATIVE_PATH_ENTRIES[@]})); then
        NATIVE_INDEX=$((NATIVE_INDEX+1))
        NATIVE_PATH_ENTRY+=":"${NATIVE_PATH_ENTRIES[NATIVE_INDEX]}
    fi
    if [[ "$NATIVE_PATH_ENTRY" != /* || "$NATIVE_PATH_ENTRY" =~ $NATIVE_FORBIDDEN_PATH || "$NATIVE_PATH_ENTRY" =~ (^|/)\.\.(/|$) ]]; then continue; fi
    NATIVE_SAFE_PATH+="${NATIVE_SAFE_PATH:+:}$NATIVE_PATH_ENTRY"
done
export PATH="$NATIVE_SAFE_PATH"
NATIVE_REPOSITORY=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
exec "$NATIVE_PYTHON" -E -S -B "$NATIVE_REPOSITORY/scripts/native_setup.py" --root "$NATIVE_REPOSITORY" "$@"
