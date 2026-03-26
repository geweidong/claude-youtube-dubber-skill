from __future__ import annotations

import json
import time
from pathlib import Path

import httpx

from .config import ARK_API_KEY, ARK_BASE_URL, ARK_MODEL, require_env

SYSTEM_PROMPT = (
    "你是专业的视频配音翻译。将英文翻译为自然流畅的中文口语，"
    "适合直接朗读配音。只输出译文，不加任何解释。"
)
MAX_RETRIES = 2


def _translate_batch(segments: list[dict]) -> list[str]:
    require_env("ARK_API_KEY", ARK_API_KEY)

    items_text = "\n".join(
        f"{index}. [{seg['start']:.1f}-{seg['end']:.1f}s] {seg['text']}"
        for index, seg in enumerate(segments)
    )
    user_content = (
        "将以下英文字幕逐条翻译为中文口语。按原顺序返回 JSON 数组，每个元素为翻译后的中文文本。\n\n"
        f"英文字幕（格式：[开始时间-结束时间] 内容）：\n{items_text}\n\n"
        "请返回纯 JSON 数组，如：[\"翻译1\", \"翻译2\"]"
    )

    body = {
        "model": ARK_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.3,
        "thinking": {"type": "disabled"},
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {ARK_API_KEY}",
    }

    last_err: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = httpx.post(
                f"{ARK_BASE_URL}/chat/completions",
                json=body,
                headers=headers,
                timeout=120,
                trust_env=False,
            )
            response.raise_for_status()
            response_text = response.json()["choices"][0]["message"]["content"].strip()
            if "```json" in response_text:
                response_text = response_text.split("```json", 1)[1].split("```", 1)[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```", 1)[1].split("```", 1)[0].strip()
            translations = json.loads(response_text)
            if isinstance(translations, list) and len(translations) == len(segments):
                return translations
            raise RuntimeError("翻译返回数量与原分段数量不一致")
        except Exception as exc:
            last_err = exc
            if attempt < MAX_RETRIES:
                time.sleep(1)
    raise RuntimeError(f"批量翻译失败: {last_err}")


def translate_segments(
    segments: list[dict],
    checkpoint_path: Path | None = None,
    resume_from_checkpoint: bool = False,
) -> list[dict]:
    total = len(segments)
    if checkpoint_path and resume_from_checkpoint and checkpoint_path.exists():
        try:
            cached = json.loads(checkpoint_path.read_text(encoding="utf-8"))
            if isinstance(cached, list):
                for index, item in enumerate(cached):
                    if index >= total:
                        break
                    zh_text = (item or {}).get("zh_text", "")
                    if not zh_text:
                        break
                    segments[index]["zh_text"] = zh_text
                if all(seg.get("zh_text") for seg in segments):
                    print(f"  使用缓存翻译: {checkpoint_path}")
                    return segments
        except Exception:
            pass

    translations = _translate_batch(segments)
    for index, seg in enumerate(segments):
        seg["zh_text"] = translations[index]
        print(f"  [{index + 1}/{total}] {seg['text'][:40]}... -> {translations[index][:40]}...")
    if checkpoint_path:
        checkpoint_path.write_text(json.dumps(segments, ensure_ascii=False, indent=2), encoding="utf-8")
    return segments
