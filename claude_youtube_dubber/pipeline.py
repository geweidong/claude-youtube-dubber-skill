from __future__ import annotations

import json
import subprocess
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from .audio import extract_audio
from .config import MAX_VIDEO_DURATION_SECONDS, OUTPUT_DIR, TEMP_DIR, validate_runtime_env
from .downloader import download_video
from .segmenter import merge_segments
from .subtitles import generate_srt
from .mixer import build_dubbed_audio, merge_audio_video
from .transcriber import transcribe
from .translator import translate_segments
from .tts import synthesize_segments
from .voices import get_voice_spec, resolve_voice_code

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "www.youtu.be",
}


@dataclass(frozen=True)
class PipelineResult:
    task_id: str
    final_video: Path
    task_dir: Path
    voice_code: str
    voice_label: str
    elapsed_sec: float


def _is_valid_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except Exception:
        return False
    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() in YOUTUBE_HOSTS


def _find_existing_video(task_dir: Path) -> Path | None:
    candidates = [
        path for path in task_dir.glob("video.*")
        if path.suffix in (".mp4", ".mkv", ".webm") and ".part" not in path.name
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda item: (0 if item.suffix == ".mp4" else 1, item.name))
    return candidates[0]


def _get_video_duration(video_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 ffprobe，请先安装 ffmpeg") from exc
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe 获取视频时长失败: {result.stderr.strip()}")
    return float((result.stdout or "0").strip() or 0)


def _clear_tts_cache(task_dir: Path) -> None:
    (task_dir / "tts_result.json").unlink(missing_ok=True)
    (task_dir / "tts_meta.json").unlink(missing_ok=True)
    tts_dir = task_dir / "tts"
    if tts_dir.exists():
        for old_file in tts_dir.glob("*.mp3"):
            old_file.unlink(missing_ok=True)


def run_pipeline(url: str, voice_alias: str | None = None, task_id: str | None = None) -> PipelineResult:
    validate_runtime_env()
    if not _is_valid_youtube_url(url):
        raise RuntimeError("仅支持 YouTube 单条视频链接")

    selected_voice = resolve_voice_code(voice_alias)
    voice_spec = get_voice_spec(selected_voice)
    task_id = task_id or uuid.uuid4().hex[:8]
    task_dir = TEMP_DIR / task_id
    task_dir.mkdir(parents=True, exist_ok=True)

    start = time.time()
    print(f"Task ID: {task_id}")
    print(f"URL: {url}")
    print(f"Voice: {voice_spec.label if voice_spec else selected_voice} ({selected_voice})")

    print("[1/6] Downloading video...")
    video_path = _find_existing_video(task_dir)
    if video_path is None:
        video_path = download_video(url, task_id)
    else:
        print(f"  使用缓存视频: {video_path}")

    duration = _get_video_duration(video_path)
    if duration > MAX_VIDEO_DURATION_SECONDS:
        limit_minutes = int(MAX_VIDEO_DURATION_SECONDS / 60)
        raise RuntimeError(f"视频时长超限，当前限制 {limit_minutes} 分钟")

    print("[2/6] Extracting audio...")
    audio_path = extract_audio(video_path, task_dir)

    print("[3/6] Transcribing speech...")
    merged_path = task_dir / "segments_merged.json"
    if merged_path.exists():
        segments = json.loads(merged_path.read_text(encoding="utf-8"))
        print(f"  使用缓存分段: {merged_path}")
    else:
        segments = merge_segments(transcribe(audio_path, task_dir))
        merged_path.write_text(json.dumps(segments, ensure_ascii=False, indent=2), encoding="utf-8")

    print("[4/6] Translating to Chinese...")
    trans_path = task_dir / "translated.json"
    segments = translate_segments(segments, checkpoint_path=trans_path, resume_from_checkpoint=True)

    print("[5/6] Synthesizing Chinese speech...")
    tts_path = task_dir / "tts_result.json"
    tts_meta_path = task_dir / "tts_meta.json"
    cache_matches_voice = False
    if tts_meta_path.exists():
        try:
            cache_meta = json.loads(tts_meta_path.read_text(encoding="utf-8"))
            cache_matches_voice = cache_meta.get("voice_type") == selected_voice
        except Exception:
            cache_matches_voice = False

    if tts_path.exists() and cache_matches_voice:
        try:
            cached_tts = json.loads(tts_path.read_text(encoding="utf-8"))
            if isinstance(cached_tts, list) and len(cached_tts) == len(segments):
                segments = cached_tts
                print(f"  使用缓存 TTS: {tts_path}")
            else:
                _clear_tts_cache(task_dir)
                segments = synthesize_segments(segments, task_dir, voice_type=selected_voice)
        except Exception:
            _clear_tts_cache(task_dir)
            segments = synthesize_segments(segments, task_dir, voice_type=selected_voice)
    else:
        _clear_tts_cache(task_dir)
        segments = synthesize_segments(segments, task_dir, voice_type=selected_voice)

    tts_path.write_text(json.dumps(segments, ensure_ascii=False, indent=2), encoding="utf-8")
    tts_meta_path.write_text(json.dumps({"voice_type": selected_voice}, ensure_ascii=False, indent=2), encoding="utf-8")

    print("[6/6] Mixing audio and building final video...")
    dubbed_audio = build_dubbed_audio(segments, audio_path, task_dir)
    srt_path = generate_srt(segments, task_dir)
    out_video = OUTPUT_DIR / f"{task_id}_dubbed.mp4"
    merge_audio_video(video_path, dubbed_audio, out_video, srt_path=srt_path)

    elapsed = time.time() - start
    return PipelineResult(
        task_id=task_id,
        final_video=out_video,
        task_dir=task_dir,
        voice_code=selected_voice,
        voice_label=voice_spec.label if voice_spec else selected_voice,
        elapsed_sec=elapsed,
    )
