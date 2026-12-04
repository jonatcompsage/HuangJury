#!/bin/zsh
# Start HuangJury: serves the static app in app/ (app_server.py).
# The YouTube player needs a real http origin (not file://).
cd "$(dirname "$0")"
# Usage: ./run_app.sh [port] [--lan]     --lan also serves the app to phones on the same Wi-Fi
PORT=8777; LAN=""
for a in "$@"; do case "$a" in --lan) LAN="--lan";; *) PORT="$a";; esac; done
if [ -x .venv/bin/python ]; then
  exec .venv/bin/python app_server.py "$PORT" $LAN
else
  echo "No .venv found: serving the app without the Judge. See README for the environment setup."
  cd app && exec python3 -m http.server "$PORT" --bind 127.0.0.1
fi
