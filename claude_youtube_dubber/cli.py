from __future__ import annotations

import argparse
import sys

from .command_parser import parse_youtube_command
from .pipeline import run_pipeline
from .voices import format_supported_voices


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Local Claude YouTube dubber")
    parser.add_argument("--command", help="原始命令，例如: /youtube https://www.youtube.com/watch?v=xxx 东北口音")
    parser.add_argument("--url", help="YouTube 视频链接")
    parser.add_argument("--voice", help="音色别名或直接传火山 voice code")
    parser.add_argument("--task-id", help="指定任务 ID 以便断点复用")
    parser.add_argument("--list-voices", action="store_true", help="列出支持的音色")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_voices:
        print(format_supported_voices())
        return 0

    if args.command:
        parsed = parse_youtube_command(args.command)
        url = parsed.url
        voice = parsed.voice_alias
    else:
        url = args.url
        voice = args.voice

    if not url:
        parser.error("需要提供 --command 或 --url")

    try:
        result = run_pipeline(url=url, voice_alias=voice, task_id=args.task_id)
    except Exception as exc:
        print(f"\n✗ Failed: {exc}", file=sys.stderr)
        return 1

    print("\n✓ Done")
    print(f"Final video: {result.final_video}")
    print(f"Task dir: {result.task_dir}")
    print(f"Voice: {result.voice_label} ({result.voice_code})")
    print(f"Elapsed: {result.elapsed_sec:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
