#!/bin/bash
cd "$(dirname "$0")" || exit 1
PY=""
for c in /usr/local/bin/python3 /opt/homebrew/bin/python3 /usr/bin/python3 python3; do
  if "$c" -c "import tkinter" >/dev/null 2>&1; then
    PY="$c"
    break
  fi
done
if [ -z "$PY" ]; then
  osascript -e 'display alert "Falta Python con Tk" message "Instala Python desde python.org, el instalador oficial, y vuelve a abrir este archivo."'
  exit 1
fi
exec "$PY" "$(pwd)/seguimiento.py"
