#!/bin/bash
# Kokoro TTS daemon lifecycle management
# Usage: kokoro-daemon.sh start|stop|status

DAEMON="$HOME/.claude/hooks/kokoro-daemon.py"
PID_FILE="$HOME/.claude/hooks/kokoro-daemon.pid"
FIFO_PATH="$HOME/.claude/hooks/kokoro-tts.fifo"
UV_PROJECT="$HOME/.claude/hooks/kokoro-tts"
LOG_FILE="$HOME/.claude/hooks/kokoro-daemon.log"

case "${1:-start}" in
  start)
    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      echo "Daemon already running (PID $(cat "$PID_FILE"))"
      exit 0
    fi
    echo "Starting Kokoro TTS daemon..."
    nohup uv run --project "$UV_PROJECT" "$DAEMON" > "$LOG_FILE" 2>&1 &
    echo "Daemon starting in background."
    echo "Check log: tail -f $LOG_FILE"
    echo "Wait for: [daemon] Model loaded. Ready."
    ;;
  stop)
    if [ -f "$PID_FILE" ]; then
      PID=$(cat "$PID_FILE")
      if kill -0 "$PID" 2>/dev/null; then
        kill "$PID"
        echo "Daemon stopped (PID $PID)"
      else
        echo "Stale PID file, cleaning up"
      fi
      rm -f "$PID_FILE"
      rm -f "$FIFO_PATH"
    else
      echo "Daemon not running"
    fi
    ;;
  status)
    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      echo "Running (PID $(cat "$PID_FILE"))"
    else
      echo "Not running"
    fi
    ;;
  *)
    echo "Usage: $0 {start|stop|status}"
    exit 1
    ;;
esac
