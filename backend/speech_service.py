import os
import logging
from typing import Optional, Dict, Any
import httpx
from backend.config import settings

logger = logging.getLogger(__name__)

async def speech_to_text_sarvam(audio_bytes: bytes, language_code: str = "hi-IN") -> Optional[str]:
    """
    Transcribes audio using Sarvam AI Speech-to-Text API if key is configured.
    """
    if not settings.SARVAM_API_KEY:
        return None

    try:
        url = "https://api.sarvam.ai/speech-to-text"
        headers = {"api-subscription-key": settings.SARVAM_API_KEY}
        files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
        data = {"language_code": language_code, "model": "saarika:v2"}

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, headers=headers, files=files, data=data)
            if response.status_code == 200:
                result = response.json()
                return result.get("transcript", "")
            else:
                logger.warning(f"Sarvam STT error {response.status_code}: {response.text}")
                return None
    except Exception as e:
        logger.error(f"Failed to call Sarvam STT: {e}")
        return None

async def text_to_speech_sarvam(text: str, target_language_code: str = "hi-IN") -> Optional[str]:
    """
    Synthesizes speech using Sarvam AI Text-to-Speech API.
    Returns base64 encoded audio string if successful.
    """
    if not settings.SARVAM_API_KEY:
        return None

    try:
        url = "https://api.sarvam.ai/text-to-speech"
        headers = {
            "api-subscription-key": settings.SARVAM_API_KEY,
            "Content-Type": "application/json"
        }
        payload = {
            "inputs": [text],
            "target_language_code": target_language_code,
            "speaker": "meera",
            "pitch": 0,
            "pace": 1.05,
            "loudness": 1.5,
            "speech_sample_rate": 8000,
            "enable_preprocessing": True,
            "model": "bulbul:v1"
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            if response.status_code == 200:
                result = response.json()
                audios = result.get("audios", [])
                if audios:
                    return audios[0]
            else:
                logger.warning(f"Sarvam TTS error {response.status_code}: {response.text}")
                return None
    except Exception as e:
        logger.error(f"Failed to call Sarvam TTS: {e}")
        return None
