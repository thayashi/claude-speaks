#!/usr/bin/env python3
"""
Kokoro TTS Daemon — keeps model loaded in memory, listens on a named pipe (FIFO).

Usage:
  uv run --project ~/.claude/hooks/kokoro-tts ~/.claude/hooks/kokoro-daemon.py

For corporate SSL environments, set KOKORO_SSL_SKIP=1 before starting.
See docs/corporate-ssl.md for details.
"""

import os
import json
import signal
import sys
import tempfile
import subprocess
import threading
import wave
import logging
import numpy as np

# ─── Optional: Corporate firewall SSL workaround ─────────────
if os.environ.get("KOKORO_SSL_SKIP") == "1":
    os.environ["CURL_CA_BUNDLE"] = ""
    os.environ["REQUESTS_CA_BUNDLE"] = ""
    os.environ["HF_HUB_DISABLE_SSL_VERIFY"] = "1"

    import ssl
    ssl._create_default_https_context = ssl._create_unverified_context

    import httpx
    _orig_httpx = httpx.Client.__init__
    def _no_verify_httpx(self, *a, **kw):
        kw["verify"] = False
        _orig_httpx(self, *a, **kw)
    httpx.Client.__init__ = _no_verify_httpx

    import requests
    requests.packages.urllib3.disable_warnings()
    _orig_req = requests.Session.request
    def _no_verify_req(self, *a, **kw):
        kw["verify"] = False
        return _orig_req(self, *a, **kw)
    requests.Session.request = _no_verify_req
# ──────────────────────────────────────────────────────────────

logging.disable(logging.WARNING)

FIFO_PATH = os.path.expanduser("~/.claude/hooks/kokoro-tts.fifo")
PID_FILE = os.path.expanduser("~/.claude/hooks/kokoro-daemon.pid")
MODEL_ID = "mlx-community/Kokoro-82M-bf16"

LANG_DEFAULTS = {
    "en":    {"voice": "af_heart", "lang_code": "a"},
    "en-gb": {"voice": "bf_emma",  "lang_code": "b"},
    "ja":    {"voice": "jm_kumo",  "lang_code": "j"},
}

model = None


def load_model():
    global model
    print("[daemon] Loading Kokoro model...", flush=True)
    from mlx_audio.tts.utils import load_model as _load
    model = _load(MODEL_ID)
    print("[daemon] Model loaded. Ready.", flush=True)


def speak(text: str, voice: str, lang_code: str, speed: float):
    """Generate and play speech."""
    audio = None
    for result in model.generate(
        text=text,
        voice=voice,
        speed=speed,
        lang_code=lang_code,
    ):
        audio = result.audio

    if audio is None:
        return

    audio_np = np.array(audio, dtype=np.float32)
    audio_int16 = (audio_np * 32767).astype(np.int16)

    fd, tmp_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    with wave.open(tmp_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(audio_int16.tobytes())

    try:
        subprocess.run(["afplay", tmp_path], check=True)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def setup_fifo():
    """Create FIFO if it doesn't exist."""
    import stat
    if os.path.exists(FIFO_PATH):
        if not stat.S_ISFIFO(os.stat(FIFO_PATH).st_mode):
            os.unlink(FIFO_PATH)
            os.mkfifo(FIFO_PATH)
    else:
        os.mkfifo(FIFO_PATH)


def write_pid():
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))


def cleanup_and_exit(signum=None, frame=None):
    print("\n[daemon] Shutting down...", flush=True)
    for path in (PID_FILE, FIFO_PATH):
        try:
            os.unlink(path)
        except OSError:
            pass
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, cleanup_and_exit)
    signal.signal(signal.SIGTERM, cleanup_and_exit)

    setup_fifo()
    write_pid()
    load_model()

    print(f"[daemon] Listening on {FIFO_PATH}", flush=True)

    while True:
        try:
            with open(FIFO_PATH, "r") as fifo:
                for line in fifo:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        msg = json.loads(line)
                        text = msg.get("text", "")
                        if not text:
                            continue

                        lang = msg.get("lang", "en")
                        defaults = LANG_DEFAULTS.get(lang, LANG_DEFAULTS["en"])
                        voice = msg.get("voice", defaults["voice"])
                        lang_code = defaults["lang_code"]
                        speed = float(msg.get("speed", 1.0))

                        print(f"[daemon] Speaking ({voice}/{lang}): {text[:60]}...", flush=True)
                        speak(text, voice, lang_code, speed)

                    except json.JSONDecodeError:
                        print(f"[daemon] Invalid JSON: {line[:80]}", file=sys.stderr, flush=True)
                    except Exception as e:
                        print(f"[daemon] Error: {e}", file=sys.stderr, flush=True)

        except Exception as e:
            print(f"[daemon] FIFO error: {e}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
