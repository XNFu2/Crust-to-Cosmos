#!/bin/sh
set -eu
if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3.11 or later is required. Install python3 and add it to PATH." >&2
    exit 1
fi
exec python3 -B "$(dirname "$0")/update.py" "$@"
