#!/bin/bash
set -e
cd "$(dirname "$0")"
if [[ -x "${BLENDER:-}" ]]; then
    exe="$BLENDER"
elif [[ -x /Applications/Blender.app/Contents/MacOS/Blender ]]; then
    exe=/Applications/Blender.app/Contents/MacOS/Blender
elif command -v blender >/dev/null 2>&1; then
    exe="$(command -v blender)"
elif [[ -x "${HOME}/.local/bin/blender" ]]; then
    exe="${HOME}/.local/bin/blender"
else
    echo "Install Blender from blender.org or set BLENDER to the executable path."
    exit 1
fi
if [[ $# -eq 0 ]]; then
    set -- preview
fi
exec "$exe" --background --factory-startup --python-exit-code 1 --python run.py -- "$@"
