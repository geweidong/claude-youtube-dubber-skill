from __future__ import annotations

from dataclasses import dataclass

from .config import TTS_VOICE_TYPE


@dataclass(frozen=True)
class VoiceSpec:
    code: str
    label: str
    aliases: tuple[str, ...]
    hint: str


VOICE_SPECS: tuple[VoiceSpec, ...] = (
    VoiceSpec("BV001_streaming", "女声·通用", ("女声", "通用女声", "默认女声", "女生发音"), "默认，清晰稳定"),
    VoiceSpec("BV002_streaming", "男声·通用", ("男声", "通用男声", "默认男声", "男生发音"), "沉稳自然"),
    VoiceSpec("BV005_streaming", "活泼女声", ("活泼女声", "明亮女声"), "更轻快"),
    VoiceSpec("BV007_streaming", "亲切女声", ("亲切女声", "柔和女声"), "更柔和"),
    VoiceSpec("BV056_streaming", "阳光男声", ("阳光男声", "解说男声"), "视频解说常用"),
    VoiceSpec("BV033_streaming", "温柔小哥", ("温柔小哥", "温柔男声"), "轻声叙述"),
    VoiceSpec("BV034_streaming", "知性姐姐·双语", ("知性姐姐", "双语女声"), "中英混读"),
    VoiceSpec("BV051_streaming", "奶气萌娃", ("奶气萌娃", "童声", "萌娃"), "童声风格"),
    VoiceSpec("BV700_streaming", "灿灿", ("灿灿",), "高表现力，多情感"),
    VoiceSpec("BV701_streaming", "擎苍", ("擎苍",), "有声阅读、旁白"),
    VoiceSpec("BV102_streaming", "儒雅青年", ("儒雅青年",), "书卷感男声"),
    VoiceSpec("BV113_streaming", "甜宠少御", ("甜宠少御",), "轻剧情感"),
    VoiceSpec("BV115_streaming", "古风少御", ("古风少御", "古风"), "古风叙事"),
    VoiceSpec("BV119_streaming", "通用赘婿", ("通用赘婿", "赘婿"), "旁白感更强"),
    VoiceSpec("BV021_streaming", "东北老铁", ("东北口音", "东北话", "东北老铁"), "东北方言"),
    VoiceSpec("BV019_streaming", "重庆小伙", ("重庆口音", "川渝口音", "重庆话"), "川渝口音"),
    VoiceSpec("BV213_streaming", "广西表哥", ("广西口音", "广西普通话", "广西表哥"), "广西普通话"),
    VoiceSpec("BV503_streaming", "Ariana·英语女声", ("英语女声", "Ariana"), "美式英语"),
    VoiceSpec("BV504_streaming", "Jackson·英语男声", ("英语男声", "Jackson"), "美式英语"),
    VoiceSpec("BV522_streaming", "日语气质女声", ("日语女声", "日语气质女声"), "日语"),
    VoiceSpec("BV524_streaming", "日语男声", ("日语男声",), "日语"),
)

_ALIAS_TO_CODE = {}
for spec in VOICE_SPECS:
    _ALIAS_TO_CODE[spec.code.lower()] = spec.code
    _ALIAS_TO_CODE[spec.label.lower()] = spec.code
    for alias in spec.aliases:
        _ALIAS_TO_CODE[alias.lower()] = spec.code


DEFAULT_VOICE_CODE = TTS_VOICE_TYPE


def resolve_voice_code(raw: str | None) -> str:
    if not raw:
        return DEFAULT_VOICE_CODE
    normalized = raw.strip().lower()
    return _ALIAS_TO_CODE.get(normalized, raw.strip())


def get_voice_spec(code: str) -> VoiceSpec | None:
    for spec in VOICE_SPECS:
        if spec.code == code:
            return spec
    return None


def format_supported_voices() -> str:
    return "\n".join(f"- {spec.label}: {spec.code}（{spec.hint}）" for spec in VOICE_SPECS)
