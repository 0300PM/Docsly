#!/bin/sh
set -eu

export DISPLAY=:99

Xvfb :99 -screen 0 1440x900x24 &
sleep 1
openbox &
x11vnc -display :99 -forever -shared -nopw -quiet -rfbport 5900 &
websockify --web=/usr/share/novnc 6080 localhost:5900 &

docsly-api &

for attempt in $(seq 1 60); do
  if curl -fsS "http://127.0.0.1:${DOCSLY_PORT}/api/health/" >/dev/null 2>&1; then break; fi
  sleep 0.5
done

exec xterm -geometry 120x30 -e sh -c '
  echo "Docsly działa w kontenerze:"
  echo "  interfejs: http://127.0.0.1:${DOCSLY_PORT}/"
  echo "  ta konsola: polecenia w kontenerze"
  exec sh -i
'
