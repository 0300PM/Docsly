#!/bin/sh
set -eu

export DISPLAY=:99
export DOCSLY_API_BINARY="${DOCSLY_API_BINARY:-/usr/local/bin/docsly-api}"

Xvfb :99 -screen 0 1440x900x24 &
sleep 1
openbox &
x11vnc -display :99 -forever -shared -nopw -quiet -rfbport 5900 &
websockify --web=/usr/share/novnc 6080 localhost:5900 &

exec docsly
