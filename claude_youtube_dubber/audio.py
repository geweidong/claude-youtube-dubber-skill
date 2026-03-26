from __future__ import annotations

import subprocess
from pathlib import Path


def extract_audio(video_path: Path, task_dir: Path) -> Path:
    audio_path = task_dir / "audio.wav"
    if audio_path.exists():
        return audio_path

    cmd = [
        "ffmpeg",
        "-i", str(video_path),
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        "-y",
        str(audio_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffmpeg，请先安装 ffmpeg") from exc

    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg 音频提取失败: {result.stderr.strip()}")
    return audio_path
