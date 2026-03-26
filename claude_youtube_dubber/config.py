from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")

ARK_API_KEY = os.getenv("ARK_API_KEY", "").strip()
ARK_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
ARK_MODEL = os.getenv("ARK_MODEL", "doubao-seed-2-0-lite-260215").strip()

ASR_APP_KEY = os.getenv("ASR_APP_KEY", "").strip()
ASR_ACCESS_KEY = os.getenv("ASR_ACCESS_KEY", "").strip()

TOS_ACCESS_KEY = os.getenv("TOS_ACCESS_KEY", "").strip()
TOS_SECRET_KEY = os.getenv("TOS_SECRET_KEY", "").strip()
TOS_ENDPOINT = os.getenv("TOS_ENDPOINT", "tos-cn-beijing.volces.com").strip()
TOS_REGION = os.getenv("TOS_REGION", "cn-beijing").strip()
TOS_BUCKET = os.getenv("TOS_BUCKET", "").strip()

TTS_VOICE_TYPE = os.getenv("TTS_VOICE_TYPE", "BV001_streaming").strip() or "BV001_streaming"
TTS_CLUSTER = os.getenv("TTS_CLUSTER", "volcano_tts").strip() or "volcano_tts"
MAX_VIDEO_DURATION_SECONDS = int(os.getenv("MAX_VIDEO_DURATION_SECONDS", "900"))

TEMP_DIR = REPO_ROOT / "temp"
OUTPUT_DIR = REPO_ROOT / "output"
COOKIES_FILE = REPO_ROOT / "cookies.txt"

TEMP_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def require_env(name: str, value: str) -> None:
    if not value:
        raise RuntimeError(f"缺少环境变量: {name}，请先配置 .env")


def validate_runtime_env() -> None:
    require_env("ARK_API_KEY", ARK_API_KEY)
    require_env("ASR_APP_KEY", ASR_APP_KEY)
    require_env("ASR_ACCESS_KEY", ASR_ACCESS_KEY)
