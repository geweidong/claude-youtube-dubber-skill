from __future__ import annotations

from pathlib import Path


def _format_time(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_srt(segments: list[dict], task_dir: Path) -> Path:
    srt_path = task_dir / "subtitle.srt"
    lines: list[str] = []
    for index, seg in enumerate(segments):
        zh_text = seg.get("zh_text", "")
        if not zh_text:
            continue
        start = seg.get("start", 0.0)
        end = seg.get("end", 0.0)
        tts_duration = seg.get("tts_duration", 0.0)
        if tts_duration > 0:
            actual_end = start + tts_duration
            end = min(actual_end, end) if actual_end < end else end

        display_text = zh_text
        if len(zh_text) > 20:
            mid = len(zh_text) // 2
            best_break = mid
            for offset in range(min(5, mid)):
                for pos in (mid + offset, mid - offset):
                    if 0 < pos < len(zh_text) and zh_text[pos] in "，。、；！？,. ":
                        best_break = pos + 1
                        break
                else:
                    continue
                break
            display_text = zh_text[:best_break].rstrip() + "\n" + zh_text[best_break:].lstrip()

        lines.extend([
            str(index + 1),
            f"{_format_time(start)} --> {_format_time(end)}",
            display_text,
            "",
        ])

    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path
