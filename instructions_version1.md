# DeepSeek R1 Voice Agent — Version 1 (Offline Desktop Agent)

## Overview
This version runs entirely on your desktop. It listens for a wake word ("Hey DeepSeek"), transcribes your speech locally, sends it to your locally hosted DeepSeek R1 via Ollama, and replies with high-quality TTS — all offline.

---

## Prerequisites
- Python **3.10+**
- [Ollama](https://ollama.ai/download) installed & running
- DeepSeek R1 8B model pulled locally:
  ```bash
  ollama pull deepseek-r1:8b
  ```
- `whisper.cpp` compiled locally for speech-to-text
- [Coqui TTS](https://github.com/coqui-ai/TTS) installed locally for voice output
- A working microphone and speakers

---

## Installation
```bash
# Clone your repo
git clone <your-github-repo-url>
cd deepseek-voice-agent

# Create venv
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Build whisper.cpp
git clone https://github.com/ggerganov/whisper.cpp
cd whisper.cpp
make
# Download a model (e.g., base.en)
bash ./models/download-ggml-model.sh base.en
cd ..
```

---

## Running
1. **Start Ollama**
   ```bash
   ollama serve
   ```
2. **Start the wake word listener + agent**
   ```bash
   python server.py
   ```
3. Say **"Hey DeepSeek"** → Speak → Hear spoken reply.

---

## Troubleshooting
- **Mic not detected** → Check `pyaudio` or `sounddevice` config
- **Speech recognition fails** → Test whisper.cpp directly:
  ```bash
  ./main -f samples/jfk.wav -m models/ggml-base.en.bin
  ```
- **No TTS output** → Check Coqui model path in `config.yaml`
