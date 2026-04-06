# Corporate SSL / Firewall Workaround

If you're behind a corporate firewall that performs SSL inspection (e.g., Palo Alto Networks, Zscaler), you may see errors like:

```
[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate in certificate chain
```

This happens because the firewall intercepts HTTPS traffic and re-signs it with its own certificate, which Python doesn't trust.

## Affected steps

1. **`uv sync`** — downloading Python packages from PyPI
2. **First run** — downloading the Kokoro model from Hugging Face
3. **Runtime** — spacy trying to fetch model compatibility info from GitHub

## Solutions

### 1. uv sync

Use `UV_NATIVE_TLS=true` to make uv use the macOS system certificate store:

```bash
UV_NATIVE_TLS=true uv sync --python-preference only-system
```

You may want to add this to your `.zshrc`:

```bash
export UV_NATIVE_TLS=true
export UV_PYTHON_PREFERENCE=only-system
```

### 2. Model download & runtime SSL errors

Set the `KOKORO_SSL_SKIP=1` environment variable when starting the daemon:

```bash
KOKORO_SSL_SKIP=1 ~/.claude/hooks/kokoro-daemon.sh start
```

This enables SSL verification bypass for httpx, requests, and urllib in the daemon process. The bypass is **only active in the daemon process** and does not affect your system.

To make this permanent, edit `~/.claude/hooks/kokoro-daemon.sh` and add the export before the `uv run` line:

```bash
# In the start) case:
nohup env KOKORO_SSL_SKIP=1 uv run --project "$UV_PROJECT" "$DAEMON" > "$LOG_FILE" 2>&1 &
```

### 3. Pre-download the model manually

If SSL bypass is not acceptable, you can download the model on a non-corporate network and copy the cache:

```bash
# On a machine without SSL inspection:
pip install huggingface_hub
python3 -c "from huggingface_hub import snapshot_download; snapshot_download('mlx-community/Kokoro-82M-bf16')"

# Copy the cache to your corporate machine:
rsync -a ~/.cache/huggingface/ user@corporate-mac:~/.cache/huggingface/
```

Once cached, the daemon runs entirely offline.
