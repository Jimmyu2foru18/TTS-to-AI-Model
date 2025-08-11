import os
import subprocess

def transcribe_file_whispercpp(wav_path, bin_path="./whisper.cpp/main", model_path="models/ggml-base.en.bin", timeout=120):
    if not os.path.exists(bin_path):
        raise FileNotFoundError(f"whisper.cpp binary not found at {bin_path}")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"ggml model not found at {model_path}")
    proc = subprocess.run([bin_path, "-m", model_path, "-f", wav_path, "-otxt"],
                          capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"whisper.cpp failed: {proc.stderr}")
    txt_file = wav_path + ".txt"
    if os.path.exists(txt_file):
        with open(txt_file, "r", encoding="utf-8") as f:
            txt = f.read().strip()
            return txt
    return proc.stdout.strip()
