#!/bin/bash
set -e

HOOK_DIR="$HOME/.claude/hooks"
UV_PROJECT="$HOOK_DIR/kokoro-tts"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== claude-speaks installer ==="
echo ""

# Check prerequisites
if ! command -v python3 &>/dev/null; then
  echo "Error: python3 not found. Install Python 3.11+."
  exit 1
fi

if ! command -v uv &>/dev/null; then
  echo "Error: uv not found. Install: https://docs.astral.sh/uv/"
  exit 1
fi

# Check macOS / Apple Silicon
if [[ "$(uname)" != "Darwin" ]]; then
  echo "Warning: This project is designed for macOS with Apple Silicon."
  echo "It may not work on other platforms."
  read -p "Continue anyway? [y/N] " -n 1 -r
  echo
  [[ $REPLY =~ ^[Yy]$ ]] || exit 1
fi

if [[ "$(uname)" == "Darwin" && "$(uname -m)" != "arm64" ]]; then
  echo "Error: Apple Silicon (arm64) is required."
  echo "This project depends on MLX, which does not support Intel Macs."
  exit 1
fi

# Create directories
echo "[1/4] Creating directories..."
mkdir -p "$HOOK_DIR"
mkdir -p "$UV_PROJECT"

# Copy files
echo "[2/4] Copying files..."
cp "$SCRIPT_DIR/src/kokoro-daemon.py" "$HOOK_DIR/"
cp "$SCRIPT_DIR/src/kokoro-client.py" "$HOOK_DIR/"
cp "$SCRIPT_DIR/src/say-simple.sh" "$HOOK_DIR/"
cp "$SCRIPT_DIR/src/kokoro-daemon.sh" "$HOOK_DIR/"
cp "$SCRIPT_DIR/config/pyproject.toml" "$UV_PROJECT/"

chmod +x "$HOOK_DIR/kokoro-daemon.py"
chmod +x "$HOOK_DIR/kokoro-client.py"
chmod +x "$HOOK_DIR/say-simple.sh"
chmod +x "$HOOK_DIR/kokoro-daemon.sh"

# Install Python dependencies
echo "[3/4] Installing Python dependencies (this may take a minute)..."
cd "$UV_PROJECT"
if [[ -n "$UV_NATIVE_TLS" ]]; then
  uv sync --python-preference only-system
else
  uv sync || {
    echo ""
    echo "If you see SSL errors, try: UV_NATIVE_TLS=true ./install.sh"
    exit 1
  }
fi

# Show settings.json instructions
echo "[4/4] Almost done!"
echo ""
echo "Add the following to your ~/.claude/settings.json"
echo "(merge into existing 'hooks' field if present):"
echo ""
cat "$SCRIPT_DIR/config/settings-example.json"
echo ""
echo ""
echo "=== Installation complete ==="
echo ""
echo "Quick start:"
echo "  1. Start daemon:  ~/.claude/hooks/kokoro-daemon.sh start"
echo "  2. Wait for:      [daemon] Model loaded. Ready."
echo "  3. Launch:         CLAUDE_TTS=kokoro CLAUDE_VOICE=1 claude"
echo ""
echo "Or use macOS say (no daemon needed):"
echo "  CLAUDE_VOICE=1 claude"
