# DeepSeek R1 Voice Agent — Version 2 (Tailscale Mobile Access)

## Overview
This version lets you access your DeepSeek R1 agent from your phone using a secure, private connection via Tailscale. The backend still runs locally on your desktop, but the mic and speaker are from your phone.

---

## Prerequisites
- Python **3.10+**
- [Ollama](https://ollama.ai/download) installed & running
- DeepSeek R1 8B model pulled locally:
  ```bash
  ollama pull deepseek-r1:8b
  ```
- `whisper.cpp` compiled locally for STT
- [Coqui TTS](https://github.com/coqui-ai/TTS) installed locally for TTS
- [Tailscale](https://tailscale.com/download) installed on:
  - Your **desktop PC**
  - Your **phone** (iOS/Android)
- Both devices logged into the same Tailnet

---

## Installation
```bash
# Clone Tailscale-enabled repo
git clone <your-github-repo-url>
cd deepseek-voice-agent-tailscale

# Create venv
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Build whisper.cpp
git clone https://github.com/ggerganov/whisper.cpp
cd whisper.cpp
make
bash ./models/download-ggml-model.sh base.en
cd ..
```

---

## Running
1. **Start Ollama**
   ```bash
   ollama serve
   ```
2. **Start the backend**
   ```bash
   python server.py --token YOUR_SECRET_TOKEN
   ```
3. **Find your desktop’s Tailscale IP**
   ```bash
   tailscale ip
   ```
   Example: `100.101.102.103`

4. **On your phone** (with Tailscale active), open:  
   ```
   http://100.101.102.103:8000/client?token=YOUR_SECRET_TOKEN
   ```
5. Tap 🎤 **Talk** → Speak → Receive voice reply.

---

## Security Notes
- Token auth prevents other Tailnet devices from connecting
- For stricter access, configure Tailscale ACLs to allow only your phone

---

## Troubleshooting
- **Phone can’t connect** → Ensure firewall allows inbound port 8000, verify Tailscale IP reachability
- **Mic permission denied** → Allow in phone browser settings
- **Playback fails** → Ensure browser supports `AudioContext` and `Blob` audio
