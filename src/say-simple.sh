#!/bin/bash
# macOS say command fallback — no dependencies, instant, robotic voice.
# Reads Claude Code Stop hook JSON from stdin.

MSG=$(python3 -c "
import sys, json, re
data = json.loads(sys.stdin.read())
msg = data.get('last_assistant_message', '')
# Strip code blocks
msg = re.sub(r'\x60\x60\x60[\s\S]*?\x60\x60\x60', '', msg)
# Strip markdown symbols
msg = re.sub(r'[#*_\x60\[\]()]', '', msg)
print(msg[:500])
")
say "$MSG"
