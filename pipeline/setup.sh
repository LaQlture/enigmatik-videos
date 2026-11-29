#!/usr/bin/env bash
# Installe ce qu'il faut pour fabriquer les vidéos (idempotent, quelques secondes).
# La voix vient d'ElevenLabs (connecteur) : plus besoin de voix locale.
set -euo pipefail
pip install --break-system-packages -q numpy pillow soundfile pycairo 2>&1 | grep -v -i warning || true
command -v ffmpeg >/dev/null || { echo "ffmpeg manquant"; exit 1; }
python3 -c "import cairo, numpy, PIL" && echo "OK : prêt à fabriquer les vidéos"
