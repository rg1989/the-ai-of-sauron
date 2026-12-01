#!/bin/zsh
# The game for a two-screen look (docs/integration.md section 8): port 8800, no voice, its own save folder.
#
#   tools/playthrough/server.sh <run>        start it in the background; prints its PID
#   tools/playthrough/server.sh <run> stop   stop that run's server (by its PID file)
#   VOICE=kokoro tools/playthrough/server.sh <run>   with real voices (the pages stay muted: ?mute=1)
#   RUNS=recordings/fix-0 tools/playthrough/server.sh <run>   another folder for the runs
#   PORT=8820 tools/playthrough/server.sh <run>   another port (two builders, one game each)
#
# Saves, the log and the PID go to ${RUNS:-recordings/wiring}/<run>/. The GLM key comes from ~/.zshrc (ZAI_API_KEY); with
# no key the game still starts and the DM answers with the toast. Never two at once: port 8800 must be free.
# A run always uses GLM (DM_BRAIN=glm), whatever brain the host chose in Settings: a bot run never spends. Its data
# (settings.json, the voice cache) is its own: DM_ROOT is <run>/root, where content, art, music and web link to the
# repository's and data/kokoro links to the Kokoro model; the repository's data/ is never written.
set -e
cd "${0:A:h}/../.."
run=${1:?"usage: server.sh <run> [stop]"}
dir="${RUNS:-recordings/wiring}/$run"
port=${PORT:-8800}
pidfile="$dir/server.pid"

if [[ "$2" == "stop" ]]; then
  [[ -f "$pidfile" ]] || { echo "no server for $run"; exit 1; }
  kill "$(cat "$pidfile")" && rm -f "$pidfile" && echo "stopped $run"
  exit 0
fi

if lsof -nP -iTCP:$port -sTCP:LISTEN >/dev/null 2>&1; then
  echo "port $port is in use: stop that server first"
  exit 1
fi
mkdir -p "$dir/saves" "$dir/root/data"
for shared in content art music web; do
  ln -sfn "$PWD/$shared" "$dir/root/$shared"
done
if [[ -e data/kokoro ]]; then
  ln -sfn "$PWD/data/kokoro" "$dir/root/data/kokoro"
fi
source ~/.zshrc >/dev/null 2>&1 || true
VOICE=${VOICE:-off} DM_BRAIN=glm DM_ROOT="$PWD/$dir/root" DM_PORT=$port DM_SAVES="$PWD/$dir/saves" nohup .venv/bin/python -m game >"$dir/server.log" 2>&1 &
echo $! >"$pidfile"
for i in {1..60}; do
  if curl -s -o /dev/null -H "Host: localhost:$port" http://127.0.0.1:$port/api/me; then
    echo "server $(cat "$pidfile") on http://localhost:$port (log: $dir/server.log)"
    exit 0
  fi
  sleep 0.5
done
echo "the server did not answer; see $dir/server.log"
exit 1
