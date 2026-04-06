#!/usr/bin/env python3
"""
Kokoro TTS Client — reads Claude Code Stop hook JSON from stdin,
strips markdown, sends cleaned text to daemon via FIFO.

Uses only Python stdlib. No venv needed. Instant execution.

Environment variables:
  KOKORO_LANG=en|en-gb|ja   (default: en)
  KOKORO_VOICE=af_heart     (override voice)
  KOKORO_SPEED=1.0          (speech speed)
"""

import sys
import os
import json
import re
import errno

FIFO_PATH = os.path.expanduser("~/.claude/hooks/kokoro-tts.fifo")
PID_FILE = os.path.expanduser("~/.claude/hooks/kokoro-daemon.pid")
MAX_CHARS = 600

# ─── Japanese: English→Katakana dictionary ───────────────────
CUSTOM_JA = {
    "Claude Code": "クロード コード",
    "Claude": "クロード",
    "Anthropic": "アンソロピック",
    "TypeScript": "タイプスクリプト",
    "JavaScript": "ジャバスクリプト",
    "Python": "パイソン",
    "GitHub": "ギットハブ",
    "Docker": "ドッカー",
    "Kubernetes": "クバネティス",
    "Terraform": "テラフォーム",
    "CloudFormation": "クラウドフォーメーション",
    "Lambda": "ラムダ",
    "React": "リアクト",
    "Next.js": "ネクストジェイエス",
    "Node.js": "ノードジェイエス",
    "Figma": "フィグマ",
    "README": "リードミー",
    "JSON": "ジェイソン",
    "YAML": "ヤムル",
    "API": "エーピーアイ",
    "CLI": "シーエルアイ",
    "SQL": "エスキューエル",
    "AWS": "エーダブリューエス",
    "CDK": "シーディーケー",
    "MCP": "エムシーピー",
    "TTS": "ティーティーエス",
    "STT": "エスティーティー",
    "SSH": "エスエスエイチ",
    "VPN": "ブイピーエヌ",
    "URL": "ユーアールエル",
    "HTML": "エイチティーエムエル",
    "CSS": "シーエスエス",
    "UI": "ユーアイ",
    "UX": "ユーエックス",
}


def strip_markdown(text: str) -> str:
    """Remove markdown formatting, code blocks, URLs, etc."""
    lines = []
    in_code = False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if "|" in line and line.strip().startswith("|"):
            continue
        if re.match(r"^[\s]*[-*_]{3,}\s*$", line):
            continue
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", line)
        line = re.sub(r"_{1,3}(.+?)_{1,3}", r"\1", line)
        line = re.sub(r"`([^`]+)`", r"\1", line)
        line = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", line)
        line = re.sub(r"https?://\S+", "", line)
        line = re.sub(r"^\s*[-*+]\s+", "", line)
        line = re.sub(r"^\s*\d+\.\s+", "", line)
        line = re.sub(r"!\[([^\]]*)\]\([^\)]+\)", r"\1", line)
        stripped = line.strip()
        if stripped:
            lines.append(stripped)
    return " ".join(lines)


def postprocess_en(text: str) -> str:
    """English-specific text cleanup for natural speech."""
    text = re.sub(r"(\w+)\.([a-zA-Z]{1,5})\b", r"\1 dot \2", text)
    text = text.replace("->", " to ")
    text = text.replace("=>", " to ")
    text = text.replace("&&", " and ")
    text = text.replace("||", " or ")
    return text


def postprocess_ja(text: str) -> str:
    """Japanese-specific: convert English terms to katakana."""
    for eng, kana in sorted(CUSTOM_JA.items(), key=lambda x: -len(x[0])):
        text = text.replace(eng, kana)
    try:
        import alkana

        def _to_kana(match):
            word = match.group(0)
            result = alkana.get_kana(word.lower())
            return result if result else word

        text = re.sub(r"[A-Za-z]{2,}", _to_kana, text)
    except ImportError:
        pass
    text = re.sub(r"(\w+)\.([a-zA-Z]{1,5})\b", r"\1ドット\2", text)
    return text


def main():
    try:
        input_data = sys.stdin.read().strip()
        if not input_data:
            return

        hook_data = json.loads(input_data)
        message = hook_data.get("last_assistant_message", "")
        if not message:
            return

        lang = os.environ.get("KOKORO_LANG", "en").lower()
        voice = os.environ.get("KOKORO_VOICE", "")
        speed = os.environ.get("KOKORO_SPEED", "1.0")

        text = strip_markdown(message)
        if lang == "ja":
            text = postprocess_ja(text)
        else:
            text = postprocess_en(text)

        text = text[:MAX_CHARS]
        if not text.strip():
            return

        if not text.endswith((".", "!", "?", "。", "！", "？")):
            text += "。" if lang == "ja" else "."

        if not daemon_is_running():
            print("TTS daemon not running. Start with: ~/.claude/hooks/kokoro-daemon.sh start", file=sys.stderr)
            return

        msg = {"text": text, "lang": lang, "speed": float(speed)}
        if voice:
            msg["voice"] = voice

        try:
            fd = os.open(FIFO_PATH, os.O_WRONLY | os.O_NONBLOCK)
        except OSError as e:
            if e.errno in (errno.ENXIO, errno.ENOENT):
                print("TTS daemon not running. Start with: ~/.claude/hooks/kokoro-daemon.sh start", file=sys.stderr)
                return
            raise

        with os.fdopen(fd, "w") as fifo:
            fifo.write(json.dumps(msg) + "\n")

    except Exception as e:
        print(f"TTS client error: {e}", file=sys.stderr)


def daemon_is_running() -> bool:
    if not os.path.exists(PID_FILE):
        return False

    try:
        with open(PID_FILE) as f:
            pid = int(f.read().strip())
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False

    return os.path.exists(FIFO_PATH)


if __name__ == "__main__":
    main()
