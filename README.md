# claude-speaks 🔊

Give Claude Code a voice. Local text-to-speech for Claude Code responses using [Kokoro TTS](https://huggingface.co/hexgrad/Kokoro-82M) on Apple Silicon.

- **Fast**: Daemon keeps model in memory — near-instant speech after each response
- **Local**: Runs entirely on-device via MLX. No cloud APIs, no costs, full privacy
- **Multilingual**: English (US/UK) and Japanese with auto-configured voices
- **Fallback**: macOS `say` command available when daemon isn't running

## Demo

```
$ CLAUDE_TTS=kokoro CLAUDE_VOICE=1 claude
> What is the most important principle in UX design?
# Claude responds in text... then speaks the response aloud
```

## Requirements

- macOS (Apple Silicon / M1+)
- Claude Code
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (Python package manager)

## Install

```bash
git clone https://github.com/thayashi/claude-speaks.git
cd claude-speaks
./install.sh
```

The installer will:
1. Copy hook files to `~/.claude/hooks/`
2. Install Python dependencies via uv
3. Show you the settings.json snippet to add

### Manual settings.json setup

Add the following to `~/.claude/settings.json` (merge into existing `hooks` if present):

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "if [ \"$CLAUDE_VOICE\" = \"1\" ]; then if [ \"$CLAUDE_TTS\" = \"kokoro\" ]; then python3 $HOME/.claude/hooks/kokoro-client.py; else $HOME/.claude/hooks/say-simple.sh; fi; fi",
            "timeout": 30,
            "async": true
          }
        ]
      }
    ]
  }
}
```

## Usage

### Start the daemon

```bash
~/.claude/hooks/kokoro-daemon.sh start
```

First launch downloads the Kokoro model (~160MB). Check the log:

```bash
tail -f ~/.claude/hooks/kokoro-daemon.log
```

Wait for `[daemon] Model loaded. Ready.`

### Launch Claude Code with voice

```bash
# Kokoro (natural voice, requires daemon)
CLAUDE_TTS=kokoro CLAUDE_VOICE=1 claude

# macOS say (robotic but instant, no daemon needed)
CLAUDE_VOICE=1 claude
```

### Daemon management

```bash
~/.claude/hooks/kokoro-daemon.sh status   # Check if running
~/.claude/hooks/kokoro-daemon.sh stop     # Stop and free memory
```

## Configuration

All configuration is via environment variables. Set them per session or add to `.zshrc`.

| Variable | Values | Default | Description |
|---|---|---|---|
| `CLAUDE_VOICE` | `1` | (unset) | Enable TTS |
| `CLAUDE_TTS` | `kokoro` | (unset) | Use Kokoro (otherwise `say`) |
| `KOKORO_LANG` | `en`, `en-gb`, `ja` | `en` | Language |
| `KOKORO_VOICE` | voice name | (auto) | Override voice |
| `KOKORO_SPEED` | `0.5`–`2.0` | `1.0` | Speech speed |

### Examples

```bash
# American English, female (default: af_heart)
CLAUDE_TTS=kokoro CLAUDE_VOICE=1 claude

# American English, male
CLAUDE_TTS=kokoro KOKORO_VOICE=am_adam CLAUDE_VOICE=1 claude

# British English
CLAUDE_TTS=kokoro KOKORO_LANG=en-gb CLAUDE_VOICE=1 claude

# Japanese
CLAUDE_TTS=kokoro KOKORO_LANG=ja CLAUDE_VOICE=1 claude

# Japanese, slow
CLAUDE_TTS=kokoro KOKORO_LANG=ja KOKORO_SPEED=0.8 CLAUDE_VOICE=1 claude
```

### Available voices

**American English** (`en`):
`af_heart` `af_bella` `af_nova` `af_sky` `af_sarah` `af_nicole` · `am_adam` `am_echo` `am_eric` `am_michael` `am_liam`

**British English** (`en-gb`):
`bf_alice` `bf_emma` · `bm_daniel` `bm_george`

**Japanese** (`ja`):
`jf_alpha` · `jm_kumo`

## How it works

Claude Code's [Hooks](https://code.claude.com/docs/en/hooks) allow shell commands to run at lifecycle events. This project uses the **Stop** hook, which fires when Claude finishes responding.

```
[Startup]
  kokoro-daemon.sh start
    → loads Kokoro 82M model into memory via MLX
    → listens on ~/.claude/hooks/kokoro-tts.fifo

[Each response]
  Claude Code finishes → Stop hook fires
    → kokoro-client.py verifies daemon PID/FIFO health, then reads response JSON from stdin
    → strips markdown, code blocks, URLs
    → sends cleaned text to daemon via FIFO
    → daemon generates audio → plays with afplay
```

The daemon architecture avoids the ~5s model load time per response.

## Corporate network / SSL issues

If you're behind a corporate firewall with SSL inspection, see [docs/corporate-ssl.md](docs/corporate-ssl.md).

## Credits

- [Kokoro TTS](https://huggingface.co/hexgrad/Kokoro-82M) — 82M parameter TTS model (Apache 2.0)
- [mlx-audio](https://github.com/Blaizzy/mlx-audio) — MLX TTS/STT library
- [DevelopersIO article](https://dev.classmethod.jp/articles/claude-code-kokoro-tts-local-voice-response/) by kasama — original Kokoro + Claude Code hook implementation
- [claude-code-narrator](https://github.com/shreyas-s-rao/claude-code-narrator) — daemon architecture inspiration

## License

MIT
