# CLAUDE.md

## Project Overview

claude-speaks is a local text-to-speech system for Claude Code responses using Kokoro TTS on Apple Silicon (MLX). It uses a daemon architecture to keep the TTS model hot in memory, achieving near-instant speech after Claude Code responds.

## Architecture

### Daemon + Client Pattern

The system uses a daemon-based architecture (inspired by [claude-code-narrator](https://github.com/shreyas-s-rao/claude-code-narrator)):

```
[Startup] Daemon starts → loads Kokoro model once → waits on FIFO

[Per response] Stop hook fires → client reads JSON from stdin → strips markdown
             → writes text to FIFO → daemon generates audio → afplay
```

This avoids the ~5s model load time per response that a naive approach would incur.

### Key Design Decisions

1. **Daemon over per-invocation**: Kokoro model takes ~5s to load into memory. Daemon keeps it resident, achieving <100ms time-to-first-audio.

2. **Named Pipe (FIFO)**: Simple IPC, no network stack, JSON-line protocol. Multiple Claude Code sessions can share one daemon.
   - Client validates both PID liveness and FIFO availability before writing, and uses non-blocking open to avoid hanging on stale pipes.

3. **Environment variable control**:
   - `CLAUDE_VOICE=1` — enables TTS (opt-in per session)
   - `CLAUDE_TTS=kokoro` — selects Kokoro (vs `say` fallback)
   - `KOKORO_LANG=en|en-gb|ja` — language with auto-selected voice
   - `KOKORO_VOICE=af_heart` — override specific voice
   - `KOKORO_SPEED=1.0` — speech speed

4. **`say` command fallback**: macOS built-in TTS. Zero latency, robotic voice. Useful when daemon isn't running.

5. **Markdown stripping**: Claude responses contain code blocks, tables, URLs, formatting — all removed before speech. Code blocks are skipped entirely (reading code aloud is meaningless).

6. **Japanese support**: English→Katakana conversion via custom dictionary + alkana library. Technical terms (API, MCP, Figma, etc.) have manual mappings to prevent mangling.

7. **Corporate SSL workaround**: Palo Alto Networks (and similar) firewalls perform SSL inspection with self-signed certificates. The daemon includes optional patches for httpx, requests, and ssl modules. This is disabled by default and documented in docs/corporate-ssl.md.

## File Structure

```
claude-speaks/
├── CLAUDE.md                  # This file
├── README.md                  # Public documentation
├── LICENSE                    # MIT
├── install.sh                 # Automated setup
├── src/
│   ├── kokoro-daemon.py       # Daemon: model-resident TTS server
│   ├── kokoro-client.py       # Client: hook→FIFO (stdlib only, instant)
│   ├── say-simple.sh          # macOS say fallback
│   └── kokoro-daemon.sh       # Daemon lifecycle (start/stop/status)
├── config/
│   ├── pyproject.toml         # uv dependency management
│   └── settings-example.json  # Claude Code hooks configuration
└── docs/
    └── corporate-ssl.md       # SSL inspection workaround guide
```

## Tech Stack

- **Kokoro TTS**: 82M parameter model, Apache 2.0 licensed
- **MLX / mlx-audio**: Apple's ML framework, zero-copy on Apple Silicon
- **uv**: Python package manager (manages venv + dependencies)
- **Named Pipe (FIFO)**: IPC between client and daemon
- **afplay**: macOS native audio playback

## Development Notes

- Client (`kokoro-client.py`) uses ONLY stdlib — no uv, no venv, instant startup
- Daemon (`kokoro-daemon.py`) runs via `uv run --project` to access mlx-audio etc.
- `misaki[ja]` pinned to 0.7.4 (0.8+ has unidic compatibility issues)
- Trailing punctuation added to all text (Kokoro clips last syllable without it)
- Model cached at `~/.cache/huggingface/` after first download (~160MB)
