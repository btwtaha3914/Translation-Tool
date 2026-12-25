"""
Speech Recognition (STT) & Text-to-Speech (TTS)
All FREE - No API keys required. Fails gracefully if mic/TTS are unavailable.
"""
import threading
import logging

logger = logging.getLogger(__name__)

try:
    import speech_recognition as sr
except Exception:
    sr = None
try:
    import pyttsx3
except Exception:
    pyttsx3 = None
try:  # preferred microphone backend: installs with plain pip, no compiler needed
    import sounddevice as sd
except Exception:
    sd = None
try:
    import pyaudio  # noqa: F401  (optional alternative backend)
    HAS_PYAUDIO = True
except Exception:
    HAS_PYAUDIO = False

# Language code -> BCP-47 locale for speech recognition
STT_LOCALES = {
    "en": "en-US", "es": "es-ES", "fr": "fr-FR", "de": "de-DE", "it": "it-IT",
    "pt": "pt-PT", "ru": "ru-RU", "ja": "ja-JP", "ko": "ko-KR", "zh-CN": "zh-CN",
    "ar": "ar-SA", "hi": "hi-IN", "bn": "bn-BD", "ur": "ur-PK", "ta": "ta-IN",
    "te": "te-IN", "mr": "mr-IN", "gu": "gu-IN", "pa": "pa-guru-IN", "tr": "tr-TR",
    "vi": "vi-VN", "th": "th-TH", "nl": "nl-NL", "pl": "pl-PL", "sv": "sv-SE",
    "da": "da-DK", "fi": "fi-FI", "no": "nb-NO", "el": "el-GR", "he": "he-IL",
    "id": "id-ID", "ms": "ms-MY", "fa": "fa-IR", "sw": "sw-KE", "uk": "uk-UA",
}


def stt_locale(code: str) -> str:
    return STT_LOCALES.get(code, "en-US")


class SpeechEngine:
    """Handle voice input and text-to-speech"""

    def __init__(self):
        self.recognizer = sr.Recognizer() if sr else None
        self._tts_lock = threading.Lock()
        self._engine = None

    # ---------------------------------------------------------- STT
    def _record_sounddevice(self, timeout=6, max_seconds=20):
        """Record from the default mic using sounddevice (no PyAudio needed).
        Waits up to `timeout`s for speech, stops after ~1.2s of silence."""
        import array
        import math
        rate, block = 16000, 1600  # 0.1 s blocks
        frames, speech_started, silent_blocks, waited = [], False, 0, 0
        with sd.RawInputStream(samplerate=rate, channels=1, dtype="int16", blocksize=block) as stream:
            # calibrate on ambient noise for ~0.5 s
            levels = []
            for _ in range(5):
                data, _ = stream.read(block)
                levels.append(self._rms(array.array("h", bytes(data))))
            threshold = max(sum(levels) / len(levels) * 2.5, 350)
            for _ in range(int(max_seconds * 10)):
                data, _ = stream.read(block)
                raw = bytes(data)
                loud = self._rms(array.array("h", raw)) > threshold
                if not speech_started:
                    waited += 1
                    if loud:
                        speech_started = True
                        frames.append(raw)
                    elif waited > timeout * 10:
                        raise sr.WaitTimeoutError()
                else:
                    frames.append(raw)
                    silent_blocks = 0 if loud else silent_blocks + 1
                    if silent_blocks >= 12:
                        break
        return sr.AudioData(b"".join(frames), rate, 2)

    @staticmethod
    def _rms(samples):
        import math
        return math.sqrt(sum(x * x for x in samples) / len(samples)) if samples else 0

    def listen(self, language="en-US", timeout=6) -> dict:
        if sr is None:
            return {"success": False, "error": "Voice input needs the 'SpeechRecognition' package.\n\nInstall it with: pip install SpeechRecognition"}
        if sd is None and not HAS_PYAUDIO:
            return {"success": False, "error": "Voice input needs a microphone library.\n\nInstall it with: pip install sounddevice"}
        try:
            if sd is not None:
                audio = self._record_sounddevice(timeout=timeout)
            else:
                with sr.Microphone() as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.6)
                    audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=20)
            text = self.recognizer.recognize_google(audio, language=language)
            return {"success": True, "text": text}
        except sr.WaitTimeoutError:
            return {"success": False, "error": "No speech detected. Please try again and speak after the 'Listening' message."}
        except sr.UnknownValueError:
            return {"success": False, "error": "Sorry, I couldn't understand that. Please speak clearly and try again."}
        except sr.RequestError:
            return {"success": False, "error": "Speech service unavailable. Please check your internet connection."}
        except Exception as e:
            logger.exception("Voice input failed")
            msg = str(e).lower()
            if "device" in msg or "portaudio" in msg or isinstance(e, OSError):
                return {"success": False, "error": "No working microphone found.\n\nPlug one in and check Windows Settings > Privacy > Microphone (allow desktop apps)."}
            return {"success": False, "error": f"Voice input failed: {e}"}

    # ---------------------------------------------------------- TTS
    def speak(self, text: str, language: str = "en"):
        """Speak text in a background thread (a fresh engine each time avoids
        the 'run loop already started' error)."""
        if pyttsx3 is None:
            logger.error("pyttsx3 not installed")
            return

        def _speak():
            with self._tts_lock:
                com = None
                try:
                    try:  # Windows: threads need COM initialised
                        import comtypes
                        comtypes.CoInitialize()
                        com = comtypes
                    except Exception:
                        pass
                    engine = pyttsx3.init()
                    self._engine = engine
                    engine.setProperty("rate", 160)
                    engine.setProperty("volume", 1.0)
                    short = language.split("-")[0].lower()
                    for voice in engine.getProperty("voices"):
                        langs = " ".join(str(l) for l in (getattr(voice, "languages", None) or [])).lower()
                        if short in langs or f"/{short}" in str(voice.id).lower():
                            engine.setProperty("voice", voice.id)
                            break
                    engine.say(text)
                    engine.runAndWait()
                    engine.stop()
                except Exception as e:
                    logger.error(f"TTS error: {e}")
                finally:
                    self._engine = None
                    if com:
                        try:
                            com.CoUninitialize()
                        except Exception:
                            pass

        threading.Thread(target=_speak, daemon=True).start()

    def stop_speaking(self):
        try:
            if self._engine:
                self._engine.stop()
        except Exception:
            pass
