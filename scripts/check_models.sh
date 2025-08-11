#!/usr/bin/env bash
python - <<'PY'
import os, yaml
cfg = yaml.safe_load(open("config.yaml"))
errs = []
for k in ["whispercpp_model","vosk_model_path"]:
    p = cfg.get(k)
    if p and not os.path.exists(p):
        errs.append(f"Missing {k} -> {p}")
if errs:
    print("Missing model files:")
    for e in errs:
        print("  -", e)
    exit(1)
print("Models present (or not configured).")
PY
