"""
Voice Interface — Whisper STT + TTS pipeline.
Microphone → Whisper → (event bus) → TTS → Speaker

Requires: openai-whisper, pyaudio, TTS or piper (install separately)
"""

import asyncio
import logging
import uuid

import config
from core.event_bus import get_event_bus

logger = logging.getLogger("interface.voice")


class VoiceInterface:
    """
    Full voice pipeline:
        1. Record audio from microphone (pyaudio)
        2. Transcribe with Whisper STT
        3. Publish to event bus as user.input
        4. Receive user.output event
        5. Synthesize speech (TTS)
        6. Play through speaker
    """

    def __init__(self) -> None:
        self.bus = get_event_bus()
        self.session_id = str(uuid.uuid4())[:8]
        self._response_event = asyncio.Event()
        self._last_response = ""
        self._whisper_model = None
        self._tts = None

    async def start(self) -> None:
        if not config.VOICE_ENABLED:
            logger.warning("Voice is disabled. Set VOICE_ENABLED=true to enable.")
            return

        await self._load_models()
        await self.bus.subscribe("user.output", self._on_response)
        logger.info("VoiceInterface started. Say something...")

        while True:
            try:
                audio = await asyncio.get_event_loop().run_in_executor(
                    None, self._record_audio
                )
                if audio is None:
                    continue

                text = await asyncio.get_event_loop().run_in_executor(
                    None, self._transcribe, audio
                )
                if not text.strip():
                    continue

                logger.info("STT: %s", text)
                self._response_event.clear()

                await self.bus.publish("user.input", {
                    "session_id": self.session_id,
                    "content": text,
                    "source": "voice",
                })

                try:
                    await asyncio.wait_for(self._response_event.wait(), timeout=60.0)
                    await asyncio.get_event_loop().run_in_executor(
                        None, self._speak, self._last_response
                    )
                except asyncio.TimeoutError:
                    logger.warning("No response within timeout.")

            except KeyboardInterrupt:
                logger.info("Voice interface stopped.")
                break

    async def _load_models(self) -> None:
        """Load Whisper STT model."""
        loop = asyncio.get_event_loop()
        try:
            import whisper
            self._whisper_model = await loop.run_in_executor(
                None, whisper.load_model, config.WHISPER_MODEL
            )
            logger.info("Whisper model '%s' loaded.", config.WHISPER_MODEL)
        except ImportError:
            logger.error("openai-whisper not installed. Run: pip install openai-whisper")

    def _record_audio(self, duration: float = 5.0, sample_rate: int = 16000) -> bytes | None:
        """Record audio from the default microphone."""
        try:
            import pyaudio
            import numpy as np

            pa = pyaudio.PyAudio()
            stream = pa.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=sample_rate,
                input=True,
                frames_per_buffer=1024,
            )
            frames = []
            for _ in range(int(sample_rate / 1024 * duration)):
                frames.append(stream.read(1024, exception_on_overflow=False))
            stream.stop_stream()
            stream.close()
            pa.terminate()
            return b"".join(frames)
        except ImportError:
            logger.error("pyaudio not installed.")
            return None
        except Exception as e:
            logger.error("Recording error: %s", e)
            return None

    def _transcribe(self, audio_bytes: bytes) -> str:
        """Transcribe audio bytes to text using Whisper."""
        if self._whisper_model is None:
            return ""
        try:
            import numpy as np
            audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            result = self._whisper_model.transcribe(audio_np, fp16=False)
            return result.get("text", "").strip()
        except Exception as e:
            logger.error("Transcription error: %s", e)
            return ""

    def _speak(self, text: str) -> None:
        """Convert text to speech and play it."""
        if not text:
            return
        try:
            if config.TTS_ENGINE == "coqui":
                self._speak_coqui(text)
            else:
                self._speak_pyttsx3(text)
        except Exception as e:
            logger.error("TTS error: %s", e)

    def _speak_pyttsx3(self, text: str) -> None:
        """Fallback TTS using pyttsx3 (built-in, no model download)."""
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except ImportError:
            logger.warning("pyttsx3 not installed. TTS silent.")

    def _speak_coqui(self, text: str) -> None:
        """TTS using Coqui TTS."""
        try:
            from TTS.api import TTS
            tts = TTS(model_name="tts_models/en/ljspeech/tacotron2-DDC", progress_bar=False)
            import tempfile, os
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp = f.name
            tts.tts_to_file(text=text, file_path=tmp)
            import simpleaudio
            wave_obj = simpleaudio.WaveObject.from_wave_file(tmp)
            play_obj = wave_obj.play()
            play_obj.wait_done()
            os.unlink(tmp)
        except Exception as e:
            logger.error("Coqui TTS error: %s", e)

    async def _on_response(self, data: dict) -> None:
        if data.get("session_id") == self.session_id:
            self._last_response = data.get("content", "")
            self._response_event.set()
