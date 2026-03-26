from __future__ import annotations

import base64
import json
import re
import subprocess
import uuid
from pathlib import Path

import requests

from .config import ASR_ACCESS_KEY, ASR_APP_KEY, TTS_CLUSTER, TTS_VOICE_TYPE, require_env

TTS_URL = "https://openspeech.bytedance.com/api/v1/tts"
MAX_TTS_CHARS = 200


def _split_for_tts(text: str, max_chars: int = MAX_TTS_CHARS) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    parts = re.split(r"(?<=[。！？；])", text)
    if len(parts) == 1:
        parts = re.split(r"(?<=[，,、])", text)

    segments: list[str] = []
    current = ""
    for part in parts:
        if not part:
            continue
        if len(current) + len(part) <= max_chars:
            current += part
        else:
            if current:
                segments.append(current.strip())
            while len(part) > max_chars:
                segments.append(part[:max_chars])
                part = part[max_chars:]
            current = part
    if current.strip():
        segments.append(current.strip())
    return segments if segments else [text[:max_chars]]


def _request_tts_bytes(text: str, speed_ratio: float, voice_type: str) -> bytes:
    require_env("ASR_APP_KEY", ASR_APP_KEY)
    require_env("ASR_ACCESS_KEY", ASR_ACCESS_KEY)

    request_json = {
        "app": {
            "appid": ASR_APP_KEY,
            "token": "access_token",
            "cluster": TTS_CLUSTER,
        },
        "user": {"uid": ASR_APP_KEY},
        "audio": {
            "voice_type": voice_type,
            "encoding": "mp3",
            "speed_ratio": speed_ratio,
            "volume_ratio": 1.0,
            "pitch_ratio": 1.0,
        },
        "request": {
            "reqid": str(uuid.uuid4()),
            "text": text,
            "text_type": "plain",
            "operation": "query",
            "with_frontend": 1,
            "frontend_type": "unitTson",
        },
    }
    headers = {"Authorization": f"Bearer;{ASR_ACCESS_KEY}"}
    response = requests.post(TTS_URL, data=json.dumps(request_json), headers=headers, timeout=30)
    result = response.json()
    if "data" in result:
        return base64.b64decode(result["data"])
    raise RuntimeError(f"TTS 失败: {result.get('message', result)}")


def _tts_one(text: str, output_path: Path, speed_ratio: float, voice_type: str) -> None:
    output_path.write_bytes(_request_tts_bytes(text, speed_ratio=speed_ratio, voice_type=voice_type))


def _get_audio_duration(path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffprobe，请先安装 ffmpeg") from exc
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe 获取音频时长失败: {result.stderr.strip()}")
    return float((result.stdout or "0").strip() or 0.0)


def _concat_audio_files(inputs: list[Path], output_path: Path, task_dir: Path, segment_id: str) -> None:
    list_path = task_dir / f"{segment_id}_concat.txt"
    list_path.write_text(
        "\n".join(f"file '{path.resolve()}'" for path in inputs),
        encoding="utf-8",
    )
    cmd = [
        "ffmpeg",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_path),
        "-c", "copy",
        "-y", str(output_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffmpeg，请先安装 ffmpeg") from exc
    finally:
        list_path.unlink(missing_ok=True)
    if result.returncode != 0:
        raise RuntimeError(f"拼接 TTS 音频失败: {result.stderr[-400:]}")


def synthesize_segments(segments: list[dict], task_dir: Path, voice_type: str | None = None) -> list[dict]:
    selected_voice = (voice_type or TTS_VOICE_TYPE).strip() or TTS_VOICE_TYPE
    tts_dir = task_dir / "tts"
    tts_dir.mkdir(exist_ok=True)

    total = len(segments)
    for index, seg in enumerate(segments):
        output_path = tts_dir / f"{seg['id']}.mp3"
        if output_path.exists():
            seg["tts_path"] = str(output_path)
            seg["tts_duration"] = _get_audio_duration(output_path)
            print(f"  [{index + 1}/{total}] 已缓存: {seg['id']} ({seg['tts_duration']:.1f}s)")
            continue

        zh_text = seg.get("zh_text", "")
        if not zh_text:
            seg["tts_path"] = ""
            seg["tts_duration"] = 0.0
            continue

        chunks = _split_for_tts(zh_text)
        if len(chunks) == 1:
            _tts_one(chunks[0], output_path, speed_ratio=1.0, voice_type=selected_voice)
        else:
            chunk_paths: list[Path] = []
            for part_index, chunk in enumerate(chunks):
                chunk_path = tts_dir / f"{seg['id']}_chunk{part_index}.mp3"
                _tts_one(chunk, chunk_path, speed_ratio=1.0, voice_type=selected_voice)
                chunk_paths.append(chunk_path)
            _concat_audio_files(chunk_paths, output_path, task_dir, seg["id"])
            for chunk_path in chunk_paths:
                chunk_path.unlink(missing_ok=True)

        seg["tts_path"] = str(output_path)
        seg["tts_duration"] = _get_audio_duration(output_path)
        print(f"  [{index + 1}/{total}] {seg['id']}: \"{zh_text[:30]}...\" -> {seg['tts_duration']:.1f}s")
    return segments
