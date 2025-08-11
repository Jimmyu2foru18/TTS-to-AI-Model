import os
import time
import subprocess
import logging
import uuid
import yaml

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("wakeword")

with open("config.yaml","r") as f:
    cfg = yaml.safe_load(f)

SAMPLE_RATE = cfg.get("sample_rate", 16000)
FRAME_LENGTH = 512
RECORD_SECONDS_AFTER_WAKE = 8

def record_audio_to_wav(out_path, duration=8, sample_rate=16000):
    import pyaudio, wave
    pa = pyaudio.PyAudio()
    stream = pa.open(format=pyaudio.paInt16, channels=1, rate=sample_rate, input=True, frames_per_buffer=FRAME_LENGTH)
    frames = []
    start = time.time()
    while time.time() - start < duration:
        data = stream.read(FRAME_LENGTH, exception_on_overflow=False)
        frames.append(data)
    stream.stop_stream()
    stream.close()
    pa.terminate()
    wf = wave.open(out_path, 'wb')
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(sample_rate)
    wf.writeframes(b''.join(frames))
    wf.close()
    return out_path

def on_wake_detected():
    logger.info("Wake detected; recording user speech")
    out = f"recorded_{uuid.uuid4().hex}.wav"
    record_audio_to_wav(out, duration=RECORD_SECONDS_AFTER_WAKE, sample_rate=SAMPLE_RATE)
    # send to server via websocket
    try:
        import websocket, json
        ws = websocket.create_connection("ws://127.0.0.1:8000/ws")
        msg = json.dumps({"cmd":"transcribe_and_ask","path":out})
        ws.send(msg)
        while True:
            m = ws.recv()
            print("WS>", m)
            try:
                o = json.loads(m)
                if o.get("type")=="done":
                    break
            except Exception:
                pass
        ws.close()
    except Exception as e:
        logger.exception("Failed to send to server: %s", e)

def vosk_keyword_loop(vosk_model_path):
    from vosk import Model, KaldiRecognizer
    import pyaudio, json
    model = Model(vosk_model_path)
    pa = pyaudio.PyAudio()
    stream = pa.open(format=pyaudio.paInt16, channels=1, rate=SAMPLE_RATE, input=True, frames_per_buffer=FRAME_LENGTH)
    rec = KaldiRecognizer(model, SAMPLE_RATE)
    logger.info("VOSK wakeword fallback listening (phrase spotting)")
    try:
        while True:
            data = stream.read(FRAME_LENGTH, exception_on_overflow=False)
            if rec.AcceptWaveform(data):
                res = json.loads(rec.Result())
                text = res.get("text","').lower()
                if "hey deepseek" in text or "hey deep seek" in text:
                    logger.info("VOSK detected wakephrase in: %s", text)
                    on_wake_detected()
            else:
                part = json.loads(rec.PartialResult())
                if "partial" in part and part["partial"] and "hey deepseek" in part["partial"].lower():
                    logger.info("VOSK partial detected wakephrase: %s", part["partial"])
                    on_wake_detected()
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()

def main():
    if cfg.get("use_porcupine", False) and os.path.exists(cfg.get("porcupine_ppn","")):
        # Porcupine mode (requires porcupine package and .ppn file)
        try:
            from porcupine import Porcupine
            import pyaudio
            porcupine = Porcupine(access_key=cfg.get("picovoice_access_key",""), keyword_paths=[cfg.get("porcupine_ppn")])
            pa = pyaudio.PyAudio()
            stream = pa.open(rate=SAMPLE_RATE, channels=1, format=pyaudio.paInt16, input=True, frames_per_buffer=FRAME_LENGTH)
            while True:
                pcm = stream.read(FRAME_LENGTH, exception_on_overflow=False)
                pcm_int16 = memoryview(pcm).cast('h')
                res = porcupine.process(pcm_int16)
                if res >= 0:
                    logger.info("Porcupine detected wakeword")
                    on_wake_detected()
        except Exception:
            logger.exception("Porcupine unavailable; falling back to VOSK")
            vosk_keyword_loop(cfg.get("vosk_model_path"))
    else:
        vosk_keyword_loop(cfg.get("vosk_model_path"))

if __name__ == "__main__":
    main()
