#!/bin/bash
# macOS say command fallback — no dependencies, instant, robotic voice.
# Reads Claude Code Stop hook JSON from stdin.

MSG=$(python3 <<'PY'
import sys, json, re
data = json.loads(sys.stdin.read())
msg = data.get('last_assistant_message', '')
msg = re.sub(r'```[\s\S]*?```', '', msg)
msg = re.sub(r'[#*_`\[\]()]', '', msg)
print(msg[:500])
PY
)
say "$MSG"
