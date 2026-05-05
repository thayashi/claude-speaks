#!/bin/bash
# Kokoro TTS daemon lifecycle management
# Usage: kokoro-daemon.sh start|stop|status
set -eu

readonly HOOK_DIR="$HOME/.claude/hooks"
readonly DAEMON="$HOOK_DIR/kokoro-daemon.py"
readonly PID_FILE="$HOOK_DIR/kokoro-daemon.pid"
readonly FIFO_PATH="$HOOK_DIR/kokoro-tts.fifo"
readonly UV_PROJECT="$HOOK_DIR/kokoro-tts"
readonly LOG_FILE="$HOOK_DIR/kokoro-daemon.log"

# Echoes the running PID, or empty string if no live daemon.
running_pid() {
  [[ -f "$PID_FILE" ]] || return 0
  local pid
  pid=$(cat "$PID_FILE")
  if kill -0 "$pid" 2>/dev/null; then
    echo "$pid"
  fi
}

case "${1:-start}" in
  start)
    pid=$(running_pid)
    if [[ -n "$pid" ]]; then
      echo "Daemon already running (PID $pid)"
      exit 0
    fi
    echo "Starting Kokoro TTS daemon..."
    nohup uv run --project "$UV_PROJECT" "$DAEMON" > "$LOG_FILE" 2>&1 &
    echo "Daemon starting in background."
    echo "Check log: tail -f $LOG_FILE"
    echo "Wait for: [daemon] Model loaded. Ready."
    ;;
  stop)
    if [[ ! -f "$PID_FILE" ]]; then
      echo "Daemon not running"
      exit 0
    fi
    pid=$(running_pid)
    if [[ -n "$pid" ]]; then
      kill "$pid"
      echo "Daemon stopped (PID $pid)"
    else
      echo "Stale PID file, cleaning up"
    fi
    rm -f "$PID_FILE" "$FIFO_PATH"
    ;;
  status)
    pid=$(running_pid)
    if [[ -n "$pid" ]]; then
      echo "Running (PID $pid)"
    else
      echo "Not running"
    fi
    ;;
  *)
    echo "Usage: $0 {start|stop|status}"
    exit 1
    ;;
esac
