# -*- coding: utf-8 -*-
"""
Edge TTS Voice Guide Service with Local SHA-256 Audio Caching
Supports zh-TW, en, ja, ko natural neural voices.
"""
import asyncio
import hashlib
from pathlib import Path

import edge_tts

from config import TTS_CACHE_DIR

VOICE_MAP = {
    "zh-TW": "zh-TW-HsiaoChenNeural",
    "en": "en-US-AriaNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "vi": "vi-VN-HoaiMyNeural",
}


async def _synthesize(text: str, voice: str, out_path: Path):
    communicate = edge_tts.Communicate(text=text, voice=voice, rate="+2%")
    await communicate.save(str(out_path))


def get_or_create_tts_audio(text: str, lang: str = "zh-TW") -> Path:
    clean_text = " ".join(text.strip().split())[:1200]
    voice = VOICE_MAP.get(lang, VOICE_MAP["zh-TW"])
    cache_key = hashlib.sha256(f"{voice}::{clean_text}".encode("utf-8")).hexdigest()[:24]
    out_path = TTS_CACHE_DIR / f"{lang}_{cache_key}.mp3"

    if out_path.exists() and out_path.stat().st_size > 1000:
        return out_path

    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_synthesize(clean_text, voice, out_path))
    finally:
        loop.close()

    return out_path
