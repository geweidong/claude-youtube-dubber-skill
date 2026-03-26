from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedCommand:
    url: str
    voice_alias: str | None = None


YOUTUBE_PREFIXES = ("/youtube ", "youtube ")


def parse_youtube_command(raw: str) -> ParsedCommand:
    text = raw.strip()
    lowered = text.lower()
    for prefix in YOUTUBE_PREFIXES:
        if lowered.startswith(prefix):
            text = text[len(prefix):].strip()
            break

    if not text:
        raise RuntimeError("命令为空。用法：/youtube <youtube_url> <音色别名>")

    parts = text.split()
    if not parts:
        raise RuntimeError("未提供 YouTube 链接。")

    url = parts[0].strip()
    voice_alias = " ".join(parts[1:]).strip() or None
    return ParsedCommand(url=url, voice_alias=voice_alias)
