import os
import json
import base64
import uuid
import logging
from typing import Optional

import yaml
import requests
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from tts_coqui import TTSWrapper
from transcribe_whispercpp import transcribe_file_whispercpp

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("deepseek-agent")

with open("config.yaml", "r") as f:
    cfg = yaml.safe_load(f)

OLLAMA_URL = cfg.get("ollama_url", "http://127.0.0.1:11434/api/generate")
OLLAMA_MODEL = cfg.get("ollama_model", "deepseek-r1:8b")
STATIC_AUDIO_DIR = "generated_audio"
os.makedirs(STATIC_AUDIO_DIR, exist_ok=True)

tts_wrapper = TTSWrapper(use_coqui=cfg.get("use_coqui_tts", True),
                         coqui_model_name=cfg.get("coqui_model_name"))

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

def call_ollama(prompt: str, max_tokens: int = 512, temperature: float = 0.2, stream: bool=False, timeout: int=60):
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": stream
    }
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=timeout, stream=stream)
        r.raise_for_status()
        if not stream:
            data = r.json()
            if isinstance(data, dict):
                if "choices" in data and len(data["choices"])>0:
                    return data["choices"][0].get("text") or data["choices"][0].get("content") or json.dumps(data)
                return data.get("text") or json.dumps(data)
            return str(data)
        else:
            return r.iter_lines()
    except Exception as e:
        logger.exception("Ollama call failed")
        return f"[LLM error: {e}]"

@app.post("/tts")
async def tts_endpoint(req: Request):
    body = await req.json()
    text = body.get("text","")
    if not text:
        return JSONResponse({"error":"no_text"}, status_code=400)
    out_name = f"{uuid.uuid4().hex}.wav"
    out_path = os.path.join(STATIC_AUDIO_DIR, out_name)
    try:
        tts_wrapper.synthesize_to_file(text, out_path)
    except Exception as e:
        logger.exception("TTS failed")
        return JSONResponse({"error":"tts_failed","details":str(e)}, status_code=500)
    return {"audio_file": f"/audio/{out_name}"}

@app.get("/audio/{name}")
def get_audio(name: str):
    p = os.path.join(STATIC_AUDIO_DIR, name)
    if not os.path.exists(p):
        return JSONResponse({"error":"not_found"}, status_code=404)
    return FileResponse(p, media_type="audio/wav")

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    logger.info("WS connected")
    try:
        while True:
            msg = await ws.receive_text()
            try:
                obj = json.loads(msg)
            except Exception:
                await ws.send_text(json.dumps({"type":"error","message":"bad_json"}))
                continue

            cmd = obj.get("cmd")
            if cmd == "transcribe_and_ask":
                wav_path = obj.get("path")
                if not wav_path or not os.path.exists(wav_path):
                    await ws.send_text(json.dumps({"type":"error","message":"wav_not_found", "path":wav_path}))
                    continue
                await ws.send_text(json.dumps({"type":"info","message":"transcribing"}))
                try:
                    user_text = transcribe_file_whispercpp(wav_path,
                                                          bin_path=cfg.get("whispercpp_bin"),
                                                          model_path=cfg.get("whispercpp_model"))
                except Exception as e:
                    logger.exception("transcription failed")
                    await ws.send_text(json.dumps({"type":"error","stage":"stt","message":str(e)}))
                    continue
                await ws.send_text(json.dumps({"type":"transcript","text":user_text}))
                system_prompt = ("You are a helpful local assistant connected to local tools. " 
                                 "If you ask the system to perform an action, use a JSON object with a top-level __actions array.")
                prompt = f"{system_prompt}\n\nUser: {user_text}\n\nAssistant:"
                await ws.send_text(json.dumps({"type":"info","message":"calling_ollama"}))
                llm_out = call_ollama(prompt)
                await ws.send_text(json.dumps({"type":"llm_text","text":llm_out}))
                try:
                    out_file = f"{uuid.uuid4().hex}.wav"
                    out_path = os.path.join(STATIC_AUDIO_DIR, out_file)
                    tts_wrapper.synthesize_to_file(llm_out, out_path)
                    with open(out_path, "rb") as f:
                        audio_b = f.read()
                    audio_b64 = base64.b64encode(audio_b).decode("ascii")
                    await ws.send_text(json.dumps({"type":"audio","format":"wav","data_base64":audio_b64}))
                    await ws.send_text(json.dumps({"type":"done"}))
                except Exception as e:
                    logger.exception("tts or sending failed")
                    await ws.send_text(json.dumps({"type":"error","stage":"tts_or_send","message":str(e)}))
            elif cmd == "text":
                user_text = obj.get("text","")
                prompt = f"You are a helpful assistant. User: {user_text}\nAssistant:"
                llm_out = call_ollama(prompt)
                await ws.send_text(json.dumps({"type":"llm_text","text":llm_out}))
            else:
                await ws.send_text(json.dumps({"type":"error","message":"unknown_cmd","cmd":cmd}))
    except WebSocketDisconnect:
        logger.info("WS disconnected")
    except Exception:
        logger.exception("WS endpoint error")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
