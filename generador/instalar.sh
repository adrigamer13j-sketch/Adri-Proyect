#!/usr/bin/env bash
# Instala dependencias y descarga la voz en español (solo hace falta una vez).
set -e
cd "$(dirname "$0")"
pip install shapely cairosvg piper-tts pyyaml numpy pillow
mkdir -p assets/voz assets/geo assets/fonts
[ -f assets/voz/es-carlfm-x-low.onnx ] || curl -fL https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-es-carlfm-x-low.tar.gz | tar xz -C assets/voz
[ -f assets/geo/countries.geojson ] || curl -fL -o assets/geo/countries.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson
[ -f assets/fonts/Anton-Regular.ttf ] || curl -fL -o assets/fonts/Anton-Regular.ttf https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf
command -v ffmpeg >/dev/null || echo "AVISO: instala ffmpeg (p. ej. sudo apt install ffmpeg)"
echo "Listo. Prueba: python3 mapavideo.py guiones/ejemplo_iberia.yaml -o salida/ejemplo.mp4"
