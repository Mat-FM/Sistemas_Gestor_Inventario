#!/usr/bin/env bash
# Compila main.tex con XeLaTeX dentro de la imagen oficial de TeX Live (no hace falta instalar LaTeX).
# Uso: herramientas/compilar.sh [carpeta de salida]   (por omisión, ./salida)
# El procesador y la memoria se limitan para no alterar mediciones de rendimiento que corran al mismo tiempo.
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SALIDA="${1:-$AQUI/salida}"
mkdir -p "$SALIDA"
docker run --rm --cpus=1 --memory=1g \
  -v "$AQUI:/work" -v "$SALIDA:/out" -w /work \
  texlive/texlive:latest \
  latexmk -xelatex -interaction=nonstopmode -halt-on-error -outdir=/out main.tex
echo "PDF: $SALIDA/main.pdf"
