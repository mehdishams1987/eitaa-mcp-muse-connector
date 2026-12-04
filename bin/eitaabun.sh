#!/usr/bin/env bash
# Supervisor for the EitaaBun backend (sabereen/eitaa-mcp).
# The backend listens on loopback 127.0.0.1:1234 and must be running before
# any MCP bridge call. Its stdout is discarded on purpose (upstream may
# print credentials); stderr goes to a private 0600 log. Nothing secret is
# ever printed by this script.
set -u
PROJECT="/home/hatch/workspace/eitaa-mcp"
BACKEND_DIR="$PROJECT/EitaaBun"
STATE_DIR="$PROJECT/.private-state"
PIDFILE="$STATE_DIR/eitaabun.pid"
LOGFILE="$STATE_DIR/eitaabun-stderr.log"
PORT_URL="http://127.0.0.1:1234/"

usage() { echo "Usage: $0 start|stop|status|restart" >&2; exit 2; }

is_alive() {
  [ -f "$PIDFILE" ] || return 1
  local pid
  pid="$(cat "$PIDFILE" 2>/dev/null || true)"
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}

is_up() {
  curl -s -o /dev/null --max-time 5 "$PORT_URL" 2>/dev/null
}

do_status() {
  if is_alive && is_up; then
    echo "EitaaBun running (pid $(cat "$PIDFILE"), $PORT_URL)"
    return 0
  fi
  if is_alive; then echo "EitaaBun pid alive but not answering on $PORT_URL" >&2
  else echo "EitaaBun not running" >&2; fi
  return 1
}

do_start() {
  if do_status >/dev/null 2>&1; then
    echo "EitaaBun already running (pid $(cat "$PIDFILE"))"
    return 0
  fi
  mkdir -p "$STATE_DIR"
  chmod 700 "$STATE_DIR"
  touch "$LOGFILE" && chmod 600 "$LOGFILE"
  # Remove a stale pidfile from a dead process.
  [ -f "$PIDFILE" ] && ! is_alive && rm -f "$PIDFILE"
  cd "$BACKEND_DIR" || { echo "Backend directory missing: $BACKEND_DIR" >&2; return 1; }
  umask 077
  setsid nohup node --import tsx ../scripts/run-eitaabun-node.mjs </dev/null >/dev/null 2>>"$LOGFILE" &
  echo $! > "$PIDFILE"
  chmod 600 "$PIDFILE"
  for _ in $(seq 1 30); do
    sleep 1
    if is_up; then
      echo "EitaaBun started (pid $(cat "$PIDFILE"))"
      return 0
    fi
    is_alive || { echo "EitaaBun exited during startup; see $LOGFILE" >&2; return 1; }
  done
  echo "EitaaBun did not answer on $PORT_URL within 30s; see $LOGFILE" >&2
  return 1
}

do_stop() {
  if [ ! -f "$PIDFILE" ]; then echo "EitaaBun not running (no pidfile)"; return 0; fi
  local pid
  pid="$(cat "$PIDFILE" 2>/dev/null || true)"
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    kill "$pid" 2>/dev/null || true
    for _ in $(seq 1 5); do sleep 1; kill -0 "$pid" 2>/dev/null || break; done
    kill -0 "$pid" 2>/dev/null && kill -9 "$pid" 2>/dev/null || true
    echo "EitaaBun stopped (pid $pid)"
  else
    echo "EitaaBun already stopped (stale pidfile removed)"
  fi
  rm -f "$PIDFILE"
  return 0
}

case "${1:-}" in
  start) do_start ;;
  stop) do_stop ;;
  status) do_status ;;
  restart) do_stop; do_start ;;
  *) usage ;;
esac
