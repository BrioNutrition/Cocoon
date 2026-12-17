#!/bin/bash
# Construit le site à partir de source/assistant-du-foyer.html et met à jour la racine du dépôt (servie par GitHub Pages).
# Usage : bash outils/construire.sh        (ajoute « demo » pour régénérer aussi la démo dans /tmp/demo-foyer.html)
set -e; cd "$(dirname "$0")"
# compactage du site (esbuild) : installé une fois dans outils/node_modules (ignoré par git) si npm est là
[ -x node_modules/.bin/esbuild ] || command -v esbuild >/dev/null || npm i --no-save --prefix . esbuild@0.24.0 >/dev/null 2>&1 || true
rm -rf dist && python3 build.py ../source/assistant-du-foyer.html dist/
for f in index.html sw.js cocoon-runtime.js manifest.webmanifest apple-touch-icon.png icon-192.png icon-512.png icon-maskable.png; do cp dist/$f ../$f; done
# page de présentation : presentation/contenu.html (sans en-tête, publiable tel quel en artefact) → presentation/index.html
{ echo '<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"></head><body>'; cat ../presentation/contenu.html; echo '</body></html>'; } > ../presentation/index.html
if [ "$1" = "demo" ]; then python3 demo/make_demo.py ../source/assistant-du-foyer.html /tmp/demo-foyer.html; fi
echo "OK : site reconstruit"
