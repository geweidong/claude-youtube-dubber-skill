from __future__ import annotations

import subprocess
from pathlib import Path


BACKGROUND_VOLUME = 0.18
OUTPUT_GAIN = 2.4
LIMITER_LEVEL = 0.95


def _build_atempo_filter(speed: float) -> str:
    filters: list[str] = []
    remaining = speed
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    filters.append(f"atempo={remaining:.4f}")
    return ",".join(filters)


def build_dubbed_audio(segments: list[dict], background_path: Path, task_dir: Path) -> Path:
    output = task_dir / "dubbed_audio.wav"
    inputs = [background_path]
    filters = [f"[0:a]volume={BACKGROUND_VOLUME}[bg]"]
    mix_inputs = ["[bg]"]

    for index, seg in enumerate(segments, start=1):
        tts_path = seg.get("tts_path", "")
        if not tts_path or not Path(tts_path).exists():
            continue
        inputs.append(Path(tts_path))
        label = f"a{index}"
        chain: list[str] = []
        window = seg["end"] - seg["start"]
        tts_duration = float(seg.get("tts_duration", 0.0) or 0.0)
        if tts_duration > window * 1.05 and window > 0:
            speed = min(tts_duration / window, 1.5)
            chain.append(_build_atempo_filter(speed))
        delay_ms = max(int(seg["start"] * 1000), 0)
        chain.append(f"adelay={delay_ms}|{delay_ms}")
        filters.append(f"[{index}:a]{','.join(chain)}[{label}]")
        mix_inputs.append(f"[{label}]")

    if len(mix_inputs) == 1:
        cmd = [
            "ffmpeg",
            "-i", str(background_path),
            "-filter:a", f"volume={BACKGROUND_VOLUME},volume={OUTPUT_GAIN},alimiter=limit={LIMITER_LEVEL}",
            "-y", str(output),
        ]
    else:
        filter_complex = ";".join(filters + [
            (
                f"{''.join(mix_inputs)}"
                f"amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=0:normalize=0,"
                f"volume={OUTPUT_GAIN},alimiter=limit={LIMITER_LEVEL}[aout]"
            )
        ])
        cmd = ["ffmpeg"]
        for input_path in inputs:
            cmd.extend(["-i", str(input_path)])
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[aout]",
            "-y", str(output),
        ])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffmpeg，请先安装 ffmpeg") from exc
    if result.returncode != 0:
        raise RuntimeError(f"构建配音音轨失败: {result.stderr[-500:]}")
    return output


def merge_audio_video(video_path: Path, audio_path: Path, output_path: Path, srt_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    srt_escaped = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
    subtitle_filter = (
        "subtitles="
        f"filename='{srt_escaped}':"
        "charenc=UTF-8:"
        "force_style='FontName=Noto Sans CJK SC,FontSize=14,Outline=1,Shadow=0'"
    )
    cmd = [
        "ffmpeg",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-vf", subtitle_filter,
        "-map", "0:v:0",
        "-map", "1:a:0",
        "-shortest",
        "-y", str(output_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffmpeg，请先安装 ffmpeg") from exc
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg 合成失败: {result.stderr[-500:]}")
