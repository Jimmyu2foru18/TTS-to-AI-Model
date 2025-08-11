import os
import logging
try:
    from TTS.api import TTS
except Exception:
    TTS = None
logger = logging.getLogger("tts")

class TTSWrapper:
    def __init__(self, use_coqui=True, coqui_model_name="tts_models/en/vctk/vits"):
        self.use_coqui = use_coqui and (TTS is not None)
        self.coqui_model_name = coqui_model_name
        self.tts = None
        if self.use_coqui:
            try:
                self.tts = TTS(coqui_model_name)
            except Exception:
                logger.exception("Coqui TTS init failed, falling back to pyttsx3")
                self.use_coqui = False
        if not self.use_coqui:
            import pyttsx3
            self.engine = pyttsx3.init()

    def synthesize_to_file(self, text, out_path):
        if self.use_coqui and self.tts:
            self.tts.tts_to_file(text=text, file_path=out_path)
        else:
            tmp = out_path + ".tmp.wav"
            self.engine.save_to_file(text, tmp)
            self.engine.runAndWait()
            os.replace(tmp, out_path)
