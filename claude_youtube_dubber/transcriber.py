from __future__ import annotations

import base64
import datetime
import hashlib
import hmac
import json
import uuid
from pathlib import Path

import requests

from .config import (
    ASR_ACCESS_KEY,
    ASR_APP_KEY,
    TOS_BUCKET,
    TOS_ENDPOINT,
    TOS_SECRET_KEY,
    TOS_ACCESS_KEY,
    require_env,
)

ASR_URL = "https://openspeech.bytedance.com/api/v3/auc/bigmodel/recognize/flash"
MAX_DIRECT_SIZE = 10 * 1024 * 1024


def _upload_to_tos(file_path: Path) -> str:
    require_env("TOS_ACCESS_KEY", TOS_ACCESS_KEY)
    require_env("TOS_SECRET_KEY", TOS_SECRET_KEY)
    require_env("TOS_BUCKET", TOS_BUCKET)

    object_key = f"asr/{file_path.stem}_{uuid.uuid4().hex[:8]}{file_path.suffix}"
    url = f"https://{TOS_BUCKET}.{TOS_ENDPOINT}/{object_key}"

    data = file_path.read_bytes()
    content_md5 = base64.b64encode(hashlib.md5(data).digest()).decode()
    content_type = "audio/wav"
    now = datetime.datetime.utcnow()
    date_str = now.strftime("%a, %d %b %Y %H:%M:%S GMT")
    string_to_sign = f"PUT\n{content_md5}\n{content_type}\n{date_str}\n/{TOS_BUCKET}/{object_key}"
    signature = base64.b64encode(
        hmac.new(TOS_SECRET_KEY.encode(), string_to_sign.encode(), hashlib.sha1).digest()
    ).decode()

    headers = {
        "Content-Type": content_type,
        "Content-MD5": content_md5,
        "Date": date_str,
        "Authorization": f"TOS {TOS_ACCESS_KEY}:{signature}",
        "x-tos-acl": "public-read",
    }
    response = requests.put(url, data=data, headers=headers, timeout=300)
    if response.status_code not in (200, 201):
        raise RuntimeError(f"TOS 上传失败 ({response.status_code}): {response.text[:200]}")
    return url


def _call_asr(audio_data: dict) -> dict:
    require_env("ASR_APP_KEY", ASR_APP_KEY)
    require_env("ASR_ACCESS_KEY", ASR_ACCESS_KEY)

    headers = {
        "X-Api-App-Key": ASR_APP_KEY,
        "X-Api-Access-Key": ASR_ACCESS_KEY,
        "X-Api-Resource-Id": "volc.bigasr.auc_turbo",
        "X-Api-Request-Id": str(uuid.uuid4()),
    }
    body = {
        "user": {"uid": ASR_APP_KEY},
        "audio": audio_data,
        "request": {"model_name": "bigmodel"},
    }
    response = requests.post(ASR_URL, json=body, headers=headers, timeout=300)
    response.raise_for_status()
    return response.json()


def _parse_utterances(asr_result: dict) -> list[dict]:
    utterances = asr_result.get("result", {}).get("utterances", [])
    if not utterances:
        raise RuntimeError("ASR 未返回有效的 utterances 数据")

    segments: list[dict] = []
    for index, utt in enumerate(utterances):
        segments.append({
            "id": f"seg_{index:04d}",
            "start": utt["start_time"] / 1000.0,
            "end": utt["end_time"] / 1000.0,
            "text": utt["text"].strip(),
        })
    return segments


def transcribe(audio_path: Path, task_dir: Path) -> list[dict]:
    cache_path = task_dir / "transcript.json"
    if cache_path.exists():
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached.get("result", {}).get("utterances"):
            return _parse_utterances(cached)

    if audio_path.stat().st_size <= MAX_DIRECT_SIZE:
        audio_b64 = base64.b64encode(audio_path.read_bytes()).decode("utf-8")
        audio_data = {"data": audio_b64}
    else:
        audio_url = _upload_to_tos(audio_path)
        audio_data = {"url": audio_url}

    result = _call_asr(audio_data)
    cache_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return _parse_utterances(result)
