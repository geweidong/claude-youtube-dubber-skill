from __future__ import annotations


def merge_segments(
    segments: list[dict],
    min_duration: float = 3.0,
    max_duration: float = 30.0,
    gap_threshold: float = 1.5,
) -> list[dict]:
    if not segments:
        return []

    merged = [segments[0].copy()]
    for seg in segments[1:]:
        prev = merged[-1]
        prev_duration = prev["end"] - prev["start"]
        gap = seg["start"] - prev["end"]
        combined_duration = seg["end"] - prev["start"]

        if prev_duration < min_duration and gap < gap_threshold and combined_duration < max_duration:
            prev["end"] = seg["end"]
            prev["text"] = prev["text"].rstrip() + " " + seg["text"].lstrip()
        else:
            merged.append(seg.copy())

    for index, seg in enumerate(merged):
        seg["id"] = f"seg_{index:04d}"
    return merged
