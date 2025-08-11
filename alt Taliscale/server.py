import os, sys, json, base64, uuid, logging, subprocess, asyncio, signal
from typing import Optional
import yaml, requests
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from tts_coqui import TTSWrapper
from transcribe_whispercpp import transcribe_file_whispercpp

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("deepseek-tailscale")

# load config
with open("config.yaml","r") as f:
    cfg = yaml.safe_load(f)

OLLAMA_URL = cfg.get("ollama_url")
OLLAMA_MODEL = cfg.get("ollama_model")
STATIC_AUDIO_DIR = "generated_audio"
os.makedirs(STATIC_AUDIO_DIR, exist_ok=True)

# API token comes from environment variable DS_API_TOKEN (recommended)
API_TOKEN = os.environ.get("DS_API_TOKEN", None)
if not API_TOKEN:
    logger.warning("No DS_API_TOKEN env var found. It's recommended to set DS_API_TOKEN for auth.")

# TTS wrapper
tts = TTSWrapper(use_coqui=cfg.get("use_coqui_tts", True), coqui_model_name=cfg.get("coqui_model_name"))

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# serve client static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/client", response_class=HTMLResponse)
async def client_page():
    # serve the client.html from static
    with open("static/client.html","r",encoding="utf-8") as f:
        return HTMLResponse(f.read())

@app.get("/health")
async def health():
    return {"status":"ok"}

def call_ollama(prompt: str, max_tokens: int = 512, temperature: float = 0.2, timeout: int=60):
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "max_tokens": max_tokens, "temperature": temperature, "stream": False}
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, dict):
            if "choices" in data and len(data["choices"])>0:
                return data["choices"][0].get("text") or data["choices"][0].get("content") or json.dumps(data)
            return data.get("text") or json.dumps(data)
        return str(data)
    except Exception as e:
        logger.exception("Ollama call failed")
        return f"[LLM error: {e}]"

# WebSocket endpoint for streaming audio chunks from client (push-to-talk)
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    # token auth via query param
    token = ws.query_params.get("token")
    if API_TOKEN and token != API_TOKEN:
        await ws.close(code=4001)
        return
    await ws.accept()
    logger.info("WS connection accepted")
    # Collect incoming raw PCM chunks (16-bit little-endian) and write to a WAV for transcription
    audio_bytes = bytearray()
    sample_rate = cfg.get("sample_rate",16000)
    try:
        while True:
            msg = await ws.receive()
            if isinstance(msg, bytes):
                # binary chunk: append
                audio_bytes.extend(msg)
                # echo back a simple ack or partial indicator if desired
                # await ws.send_text(json.dumps({"type":"rec_ack","len":len(audio_bytes)}))
            else:
                data = msg.get("text")
                try:
                    obj = json.loads(data)
                except Exception:
                    obj = {"cmd":"unknown","data":data}
                cmd = obj.get("cmd")
                if cmd == "finalize":
                    # write PCM16LE bytes to WAV file then transcribe
                    wav_path = f"recorded_{uuid.uuid4().hex}.wav"
                    # create wav using python's wave module
                    import wave, struct
                    with wave.open(wav_path, 'wb') as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(sample_rate)
                        wf.writeframes(bytes(audio_bytes))
                    logger.info("Saved recording to %s", wav_path)
                    # clear buffer for next utterance
                    audio_bytes = bytearray()
                    # transcribe using whisper.cpp (CLI)
                    await ws.send_text(json.dumps({"type":"info","message":"transcribing"}))
                    try:
                        transcript = transcribe_file_whispercpp(wav_path, bin_path=cfg.get("whispercpp_bin"), model_path=cfg.get("whispercpp_model"))
                    except Exception as e:
                        logger.exception("Transcription failed")
                        await ws.send_text(json.dumps({"type":"error","stage":"stt","message":str(e)}))
                        continue
                    await ws.send_text(json.dumps({"type":"transcript","text":transcript}))
                    # call LLM
                    prompt = f"You are a helpful assistant. User: {transcript}\nAssistant:"
                    await ws.send_text(json.dumps({"type":"info","message":"calling_ollama"}))
                    llm_out = call_ollama(prompt)
                    await ws.send_text(json.dumps({"type":"llm_text","text":llm_out}))
                    # synthesize TTS and send audio back as base64
                    out_name = f"{uuid.uuid4().hex}.wav"
                    out_path = os.path.join(STATIC_AUDIO_DIR, out_name)
                    try:
                        tts.synthesize_to_file(llm_out, out_path)
                        with open(out_path, 'rb') as f:
                            audio_b = f.read()
                        audio_b64 = base64.b64encode(audio_b).decode('ascii')
                        await ws.send_text(json.dumps({"type":"audio","format":"wav","data_base64":audio_b64}))
                    except Exception as e:
                        logger.exception("TTS failed")
                        await ws.send_text(json.dumps({"type":"error","stage":"tts","message":str(e)}))
                elif cmd == "ping":
                    await ws.send_text(json.dumps({"type":"pong"}))
                else:
                    await ws.send_text(json.dumps({"type":"info","message":"unknown_cmd","cmd":cmd}))
    except WebSocketDisconnect:
        logger.info("WS disconnected")
    except Exception as e:
        logger.exception("WS error: %s", e)
        try:
            await ws.send_text(json.dumps({"type":"error","message":str(e)}))
        except:
            pass
