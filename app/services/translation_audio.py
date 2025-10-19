import logging
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

try:
    from googletrans import Translator as GTTranslator
    _translator = GTTranslator()
    def translate_text(text: str, dest: str = "en") -> str:
        try:
            if not text:
                return text
            trans = _translator.translate(text, dest=dest)
            return trans.text
        except Exception:
            logger.exception("Translation failed, returning original text.")
            return text
except Exception:
    def translate_text(text: str, dest: str = "en") -> str:
        return text

try:
    from gtts import gTTS
    def synthesize_voice(text: str, lang: str = "en", out_path: str = "/tmp/out.mp3") -> Optional[str]:
        try:
            tts = gTTS(text=text, lang=lang)
            tts.save(out_path)
            return out_path
        except Exception:
            logger.exception("gTTS failed.")
            return None
except Exception:
    try:
        import pyttsx3
        def synthesize_voice(text: str, lang: str = "en", out_path: str = "/tmp/out.mp3") -> Optional[str]:
            try:
                engine = pyttsx3.init()
                engine.save_to_file(text, out_path)
                engine.runAndWait()
                return out_path
            except Exception:
                logger.exception("pyttsx3 TTS failed.")
                return None
    except Exception:
        def synthesize_voice(text: str, lang: str = "en", out_path: str = "/tmp/out.mp3") -> Optional[str]:
            logger.warning("No TTS backend available.")
            return None
