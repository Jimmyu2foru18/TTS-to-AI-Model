# DeepSeek Voice Agent — Tailscale Edition (Local + Mobile UI)

This version is tailored for **Option A (Tailscale)**: the FastAPI backend serves the mobile UI at `/client` and the phone accesses it via your desktop's Tailscale IP (no public exposure).

Features:
- Serve static client from backend (`/client`)
- WebSocket `/ws` for streaming audio chunks (push-to-talk)
- Token-based auth for WebSocket (query param `?token=...`)
- `/health` endpoint
- whisper.cpp (CLI) for STT and Coqui TTS for speech synthesis (local)
- Works fully offline; use Tailscale to access from your phone

## Quick start (high level)
1. Install Tailscale on desktop and phone and confirm both on same Tailnet.
2. Build whisper.cpp and put the ggml model at `models/ggml-base.en.bin`.
3. Download VOSK model into `models/` if you want wake-word fallback.
4. Create a Python venv and install requirements:
   ```bash
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
5. Start Ollama and ensure DeepSeek-R1 is served on `127.0.0.1:11434`.
6. Generate an API token and export it, e.g.
   ```bash
   export DS_API_TOKEN=$(openssl rand -hex 16)
   ```
7. Run the server:
   ```bash
   DS_API_TOKEN=$DS_API_TOKEN python server.py
   ```
8. On your phone, open `http://<TAILSCALE_IP>:8000/client` and press the **Talk** button.

See configuration in `config.yaml` and adjust paths for whisper.cpp/Coqui as needed.
