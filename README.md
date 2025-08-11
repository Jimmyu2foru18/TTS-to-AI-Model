# DeepSeek Voice Agent (Local)

This repository contains a fully-local voice agent that uses:
- Ollama (localhost:11434) with DeepSeek-R1 as the LLM backend
- Wake-word detection (Porcupine optional, VOSK fallback)
- STT using whisper.cpp CLI (fast CPU) with VOSK fallback
- TTS using Coqui TTS (with pyttsx3 fallback)
- FastAPI server with WebSocket endpoint for orchestration

## Structure
- server.py                # FastAPI server (WebSocket + /tts)
- wakeword_listener.py     # Wake-word loop (Porcupine opt., VOSK fallback)
- transcribe_whispercpp.py # wrapper to call whisper.cpp CLI
- tts_coqui.py             # Coqui TTS wrapper (pyttsx3 fallback)
- client.html              # Optional local browser UI
- scripts/*.sh             # helper scripts (build/check)
- config.yaml              # edit paths and options
- requirements.txt

## Quick start (high-level)
1. Install Ollama and pull DeepSeek-R1 model, ensure Ollama serves on 127.0.0.1:11434.
2. Build whisper.cpp (see `scripts/build_whispercpp.sh`) and put the ggml model at `models/ggml-base.en.bin`.
3. Download a VOSK model into `models/` (optional for fallback).
4. (Optional) Create Porcupine keyword `hey_deepseek.ppn` and place in `porcupine/`.
5. Create and activate a Python venv, then install packages:
   ```
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
6. Start the FastAPI server:
   ```
   uvicorn server:app --host 127.0.0.1 --port 8000 --reload
   ```
7. In a separate terminal, start the wakeword listener:
   ```
   python wakeword_listener.py
   ```
8. Speak the wake word ("Hey DeepSeek"), then ask a question. The flow will:
   - detect wake word
   - record your command
   - transcribe locally (whisper.cpp)
   - call Ollama (DeepSeek-R1) on localhost:11434
   - synthesize response locally with Coqui TTS
   - play response audio

## Notes
- All components are designed to be local/offline. Some components (Porcupine keyword generation) require a one-time console step to create the `.ppn` file.
- Edit `config.yaml` to point to your local binary/model paths.
- This repo provides a full starting point. You may wish to swap STT/TTS backends depending on performance and hardware.
