#!/usr/bin/env bash
# Generuje model 3D, rzuty, przekroje i PDF z model.py.
# Wymaga: python3, rsvg-convert (librsvg2-bin), pdfunite (poppler-utils).
set -euo pipefail
cd "$(dirname "$0")"
python3 model.py
python3 plans.py
python3 build_page.py
mkdir -p build
pdfunite plan_0.pdf plan_1.pdf plan_2.pdf plan_0_kanalizacja.pdf plan_0_instalacje.pdf plan_0_podlogowka.pdf przejscie_kanalizacja.pdf przekroj.pdf przekroj_B.pdf ogrod.pdf build/rzuty_przekroje_ogrod.pdf 2>/dev/null \
  || pdfunite plan_0.pdf plan_1.pdf plan_2.pdf plan_0_kanalizacja.pdf plan_0_instalacje.pdf plan_0_podlogowka.pdf przejscie_kanalizacja.pdf przekroj.pdf przekroj_B.pdf build/rzuty_przekroje_ogrod.pdf
cp index.html build/dom_3d.html
cp model.json build/
echo "Gotowe: build/rzuty_przekroje_ogrod.pdf, build/dom_3d.html"
