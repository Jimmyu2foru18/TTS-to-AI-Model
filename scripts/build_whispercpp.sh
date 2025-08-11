#!/usr/bin/env bash
set -e
if [ ! -d "whisper.cpp" ]; then
  git clone https://github.com/ggerganov/whisper.cpp
fi
cd whisper.cpp
cmake -B build
cmake --build build -j
echo "Built whisper.cpp in whisper.cpp/build (main binary under build)"
