from __future__ import annotations

import subprocess
from pathlib import Path

from .config import COOKIES_FILE, TEMP_DIR


def download_video(url: str, task_id: str) -> Path:
    task_dir = TEMP_DIR / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    output_template = str(task_dir / "video.%(ext)s")

    base_cmd = [
        "yt-dlp",
        "--format", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080][ext=mp4]/bv*+ba/b",
        "--concurrent-fragments", "1",
        "--merge-output-format", "mp4",
        "--output", output_template,
        "--no-playlist",
        url,
    ]
    if COOKIES_FILE.is_file():
        base_cmd[1:1] = ["--cookies", str(COOKIES_FILE)]

    candidate_cmds = [
        ["yt-dlp", "--remote-components", "ejs:github", *base_cmd[1:]],
        base_cmd,
    ]

    try:
        result = None
        last_error = ""
        for cmd in candidate_cmds:
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if result.returncode == 0:
                break
            last_error = result.stderr.strip()
            if "no such option: --remote-components" not in last_error:
                break
    except FileNotFoundError as exc:
        raise RuntimeError("未找到 yt-dlp，请先安装 yt-dlp") from exc

    if result is None or result.returncode != 0:
        raise RuntimeError(f"yt-dlp 下载失败: {last_error}")

    videos = [
        path for path in task_dir.glob("video.*")
        if path.suffix in (".mp4", ".mkv", ".webm") and ".part" not in path.name
    ]
    if not videos:
        raise RuntimeError(f"下载完成但未找到视频文件: {task_dir}")
    videos.sort(key=lambda item: (0 if item.suffix == ".mp4" else 1, item.name))
    return videos[0]
