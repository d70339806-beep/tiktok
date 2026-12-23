#!/bin/bash
# Einmal pro Sitzung: Python-Pakete und Sprachmodelle holen (ca. 600 MB)
set -e; cd "$(dirname "$0")"
[ -d env ] || python3 -m venv --system-site-packages env
env/bin/pip install -q sherpa-onnx==2.0.4 pyworld soundfile numpy scipy
B=https://github.com/k2-fsa/sherpa-onnx/releases/download; mkdir -p modelle/stimme modelle/asr
[ -s modelle/stimme/vocoder.int8.onnx ] || curl -fsSL $B/tts-models/sherpa-onnx-supertonic-3-tts-int8-2026-05-11.tar.bz2 | tar xj -C modelle/stimme --strip-components=1
[ -s modelle/asr/encoder.int8.onnx ] || curl -fsSL $B/asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2 | tar xj -C modelle/asr --strip-components=1
env/bin/python -c "import sherpa_onnx,pyworld,soundfile;print('Sprachausgabe bereit')"
