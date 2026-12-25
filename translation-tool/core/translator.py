"""
Translation Engine - FREE, no API key required.

Tries several providers in order and falls back automatically:
  1. Google Translate (public web endpoint, via requests)
  2. Google Translate (via deep-translator, if installed)
  3. MyMemory
  4. Lingva (open-source Google Translate front-end)

Long text is split into small chunks, requests are throttled, and every
failure is turned into a short, human-readable message.
"""
import logging
import re
import threading
import time
from urllib.parse import quote

import requests

try:
    from deep_translator import GoogleTranslator
except Exception:  # deep-translator is optional now
    GoogleTranslator = None

try:
    from langdetect import detect, DetectorFactory
    DetectorFactory.seed = 0
except Exception:  # langdetect is optional now
    detect = None

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------- helpers
class ProviderError(Exception):
    """Raised by a provider. `kind` is one of: network, rate, other."""

    def __init__(self, message, kind="other"):
        super().__init__(message)
        self.kind = kind


def normalize_code(code: str) -> str:
    """Normalise language codes ('zh-cn' -> 'zh-CN', 'EN' -> 'en')."""
    if not code:
        return "auto"
    code = code.strip().replace("_", "-")
    low = code.lower()
    if low in ("zh-cn", "zh", "zh-hans"):
        return "zh-CN"
    if low in ("zh-tw", "zh-hant"):
        return "zh-TW"
    return low


def to_google(code: str) -> str:
    return {"he": "iw", "fil": "tl"}.get(code, code)


def to_lingva(code: str) -> str:
    return {"zh-CN": "zh", "zh-TW": "zh_HANT", "he": "iw"}.get(code, code)


_SENTENCE_END = re.compile(r"(?<=[.!?\u3002\uff01\uff1f\u061f\u06d4\n])")


def split_text(text: str, limit: int) -> list:
    """Split text into chunks <= limit chars, preferring sentence/line ends."""
    if len(text) <= limit:
        return [text]
    chunks, cur = [], ""
    for part in _SENTENCE_END.split(text):
        while len(part) > limit:  # hard split very long sentences
            cut = part.rfind(" ", 0, limit)
            if cut <= 0:
                cut = limit
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(part[:cut])
            part = part[cut:]
        if len(cur) + len(part) > limit:
            if cur:
                chunks.append(cur)
            cur = part
        else:
            cur += part
    if cur:
        chunks.append(cur)
    return chunks


# ---------------------------------------------------------------- engine
class TranslationEngine:
    """Translation engine with multiple providers and automatic fallback."""

    TIMEOUT = 15
    MIN_INTERVAL = 0.35      # seconds between outgoing requests
    LINGVA_HOSTS = ["https://lingva.ml", "https://lingva.garudalinux.org"]

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/124.0 Safari/537.36")
        })
        self._lock = threading.Lock()
        self._last_call = 0.0
        self._cache = {}
        # (display name, function, max chars per request)
        self.providers = [
            ("Google Translate", self._google_gtx, 1500),
            ("Google Translate", self._google_deep, 1500),
            ("MyMemory", self._mymemory, 450),
            ("Lingva", self._lingva, 600),
        ]
        logger.info("Translation Engine initialized")

    # ------------------------------------------------------- utilities
    def _throttle(self):
        with self._lock:
            wait = self.MIN_INTERVAL - (time.time() - self._last_call)
            if wait > 0:
                time.sleep(wait)
            self._last_call = time.time()

    def _http(self, method, url, **kw):
        self._throttle()
        try:
            r = self.session.request(method, url, timeout=self.TIMEOUT, **kw)
        except (requests.ConnectionError, requests.Timeout) as e:
            raise ProviderError(str(e), "network")
        except requests.RequestException as e:
            raise ProviderError(str(e), "other")
        if r.status_code == 429:
            raise ProviderError("rate limited (HTTP 429)", "rate")
        if r.status_code in (403, 503):
            raise ProviderError(f"blocked (HTTP {r.status_code})", "rate")
        if r.status_code >= 400:
            raise ProviderError(f"HTTP {r.status_code}", "other")
        return r

    # ------------------------------------------------------- providers
    # Each provider: (text, src, tgt) -> (translated, detected_or_None)
    def _google_gtx(self, text, src, tgt):
        r = self._http(
            "POST", "https://translate.googleapis.com/translate_a/single",
            params={"client": "gtx", "sl": to_google(src), "tl": to_google(tgt),
                    "dt": "t"},
            data={"q": text},
        )
        try:
            data = r.json()
            out = "".join(seg[0] for seg in data[0] if seg and seg[0])
            detected = data[2] if len(data) > 2 and isinstance(data[2], str) else None
        except Exception:
            raise ProviderError("unexpected response", "other")
        if not out:
            raise ProviderError("empty response", "other")
        return out, detected

    def _google_deep(self, text, src, tgt):
        if GoogleTranslator is None:
            raise ProviderError("deep-translator not installed", "other")
        self._throttle()
        try:
            out = GoogleTranslator(source=to_google(src), target=to_google(tgt)).translate(text)
        except Exception as e:
            msg = str(e)
            kind = "rate" if "too many requests" in msg.lower() else (
                "network" if ("connection" in msg.lower() or "resolve" in msg.lower()) else "other")
            raise ProviderError(msg.splitlines()[0][:150], kind)
        if not out:
            raise ProviderError("empty response", "other")
        return out, None

    def _mymemory(self, text, src, tgt):
        pair_src = "Autodetect" if src == "auto" else src
        r = self._http("GET", "https://api.mymemory.translated.net/get",
                       params={"q": text, "langpair": f"{pair_src}|{tgt}"})
        try:
            data = r.json()
            out = data["responseData"]["translatedText"]
            status = int(data.get("responseStatus", 200))
        except Exception:
            raise ProviderError("unexpected response", "other")
        if status == 429 or "MYMEMORY WARNING" in (out or "").upper():
            raise ProviderError("daily free quota used up", "rate")
        if status != 200 or not out:
            raise ProviderError(f"status {status}", "other")
        return out, None

    def _lingva(self, text, src, tgt):
        last = None
        for host in self.LINGVA_HOSTS:
            try:
                r = self._http("GET", f"{host}/api/v1/{to_lingva(src)}/{to_lingva(tgt)}/{quote(text, safe='')}")
                out = r.json().get("translation")
                if out:
                    return out, None
                last = ProviderError("empty response", "other")
            except ProviderError as e:
                last = e
            except Exception:
                last = ProviderError("unexpected response", "other")
        raise last or ProviderError("no response", "other")

    # ------------------------------------------------------- public API
    def detect_language(self, text: str):
        """Best-effort language detection. Returns a code, or None."""
        if detect is None or not text or not text.strip():
            return None
        try:
            return normalize_code(detect(text))
        except Exception as e:
            logger.warning(f"Language detection failed: {e}")
            return None

    def translate(self, text: str, source: str = "auto", target: str = "en") -> dict:
        """
        Returns dict: success, translated_text, source_lang, target_lang,
        provider, original_text  (or success=False, error=<friendly message>)
        """
        if not text or not text.strip():
            return {"success": False, "error": "Please type or paste some text first."}

        source, target = normalize_code(source), normalize_code(target)
        if target == "auto":
            return {"success": False, "error": "Please choose a target language."}

        key = (text, source, target)
        if key in self._cache:
            return dict(self._cache[key])

        detected = None
        if source == "auto":
            detected = self.detect_language(text)
            if detected == target:
                return self._ok(text, text, detected, target, "No translation needed", text)
        elif source == target:
            return self._ok(text, text, source, target, "No translation needed", text)

        errors = []   # (provider, kind, message)
        for name, func, limit in self.providers:
            if func == self._google_deep and GoogleTranslator is None:
                continue  # optional provider not installed - skip silently
            try:
                translated, det = self._run_provider(func, text, source, detected, target, limit)
            except ProviderError as e:
                logger.warning(f"{name} failed: {e} [{e.kind}]")
                errors.append((name, e.kind, str(e)))
                continue
            except Exception as e:  # never let a provider crash the app
                logger.exception(f"{name} crashed")
                errors.append((name, "other", str(e)))
                continue
            shown_src = det or detected or (source if source != "auto" else "auto")
            result = self._ok(text, translated, normalize_code(shown_src), target, name, text)
            if len(self._cache) > 200:
                self._cache.clear()
            self._cache[key] = result
            return dict(result)

        return {"success": False, "error": self._friendly_error(errors),
                "technical": "; ".join(f"{n}: {m}" for n, _, m in errors)}

    def _run_provider(self, func, text, source, detected, target, limit):
        # Providers other than gtx need a concrete source language.
        src = source
        if source == "auto" and func.__name__ in ("_google_deep", "_lingva") and detected:
            src = detected
        outputs, found = [], None
        for chunk in split_text(text, limit):
            if not chunk.strip():
                outputs.append(chunk)
                continue
            out, det = self._retry(func, chunk, src, target)
            outputs.append(out)
            found = found or det
        return "".join(outputs), found

    def _retry(self, func, chunk, src, tgt, attempts=2):
        for i in range(attempts):
            try:
                return func(chunk, src, tgt)
            except ProviderError as e:
                # Rate limits: switch provider instead of waiting. Only retry transient errors.
                if e.kind == "rate" or i == attempts - 1:
                    raise
                time.sleep(0.8 * (i + 1))

    @staticmethod
    def _ok(original, translated, src, tgt, provider, _o):
        return {"success": True, "translated_text": translated, "source_lang": src,
                "target_lang": tgt, "provider": provider, "original_text": original}

    @staticmethod
    def _friendly_error(errors):
        kinds = [k for _, k, _ in errors]
        if "network" in kinds and "rate" not in kinds:
            return ("Can't reach the translation servers.\n\n"
                    "Please check your internet connection (or firewall/VPN) and try again.")
        if "rate" in kinds:
            return ("The free translation services are temporarily limiting requests "
                    "from your network.\n\nPlease wait about a minute and try again. "
                    "Translating shorter text, or switching networks, also helps.")
        return ("Sorry, the translation could not be completed right now.\n\n"
                "Please try again in a moment. Details are saved in data/logs/app.log.")

    def batch_translate(self, texts: list, source: str = "auto", target: str = "en") -> list:
        return [self.translate(t, source, target) for t in texts]

    def get_supported_languages(self) -> dict:
        if GoogleTranslator is None:
            return {}
        try:
            return GoogleTranslator().get_supported_languages(as_dict=True)
        except Exception:
            return {}
