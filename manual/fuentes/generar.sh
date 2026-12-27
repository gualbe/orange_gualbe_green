#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
#
# Rehace el manual en PDF (manual/) y su versión web (docs/). Solo en macOS. Hace también el Word del
# que sale el PDF y con el que se compara la web: se queda en este equipo, no se sube.
#
#   manual/fuentes/generar.sh             con las capturas ya hechas: menos de un minuto
#   manual/fuentes/generar.sh --capturas  repite antes los ejercicios y las capturas: unos 6 minutos,
#                                         con el ordenador tranquilo, porque salen tiempos medidos
#
# Necesita Orange.app y LibreOffice. Las capturas van a $CAPTURAS, y lo demás, a $TRABAJO.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
ORANGE=/Applications/Orange.app/Contents/MacOS/python
CAPTURAS="${CAPTURAS:-$HOME/Library/Caches/orange_gualbe_green/manual}"
TRABAJO="${TRABAJO:-${TMPDIR:-/tmp}/manual_orange_gualbe_green}"
PY="$TRABAJO/venv/bin/python"
mkdir -p "$TRABAJO" "$CAPTURAS"

if [ ! -x "$PY" ]; then
    echo "Entorno de Python"
    python3 -m venv "$TRABAJO/venv"
fi
"$PY" -m pip -q --disable-pip-version-check install python-docx pypdf pillow docutils

if [ "${1:-}" = --capturas ]; then
    echo "Ejercicios y capturas (el registro, en $TRABAJO/capturas.log)"
    # En una pantalla que no es Retina las capturas saldrían a la mitad de resolución
    escala=$("$ORANGE" -c "from AnyQt.QtWidgets import QApplication as A; a = A([]); print(max(1, round(2 / a.primaryScreen().devicePixelRatio())))")
    # Las cifras que imprime ejercicios.py se contrastan a mano con ejercicios_texto.py
    { export QT_SCALE_FACTOR=$escala
      "$ORANGE" ejercicios.py "$CAPTURAS"
      "$ORANGE" flujos.py "$CAPTURAS"
      QT_QPA_PLATFORM=cocoa "$ORANGE" ../../assets/generar_ejemplos.py --imagenes "$CAPTURAS"
    } > "$TRABAJO/capturas.log" 2>&1 < /dev/null || { tail -20 "$TRABAJO/capturas.log"; exit 1; }
fi

echo "Word y PDF"
"$PY" generar_manual.py "$CAPTURAS" ..
echo "Versión web"
"$PY" manual_web.py "$CAPTURAS" ../../docs
"$PY" web/comprobar.py ../../docs ../Manual_usuario_orange_gualbe_green.docx
