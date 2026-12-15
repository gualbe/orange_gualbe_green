# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Prueba sin interfaz gráfica del widget Ejemplo.

Se ejecuta con el Python de Orange (scripts/probar.sh lo hace con PYTHONPATH
apuntando al repo) y sale con 1 si alguna comprobación falla.
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from AnyQt.QtWidgets import QApplication
from Orange.data import Table

from orangecontrib.orange_gualbe_green.widgets.owejemplo import OWEjemplo

app = QApplication.instance() or QApplication([])
fallos = 0


def check(ok, msg):
    global fallos
    print(("OK   " if ok else "FAIL ") + msg)
    fallos += not ok


enviado = {}
w = OWEjemplo()
w.Outputs.data.send = lambda d: enviado.__setitem__("data", d)

iris = Table("iris")
w.set_data(iris)
check(enviado.get("data") is iris, "reenvía la tabla de entrada")
check("150 filas" in w.info_label.text(), "muestra el número de filas")

w.set_data(iris[:0])
check(w.Warning.sin_filas.is_shown(), "avisa si la tabla no tiene filas")

w.set_data(None)
check(enviado.get("data") is None, "sin datos no envía nada")

print("\nFALLOS:", fallos)
sys.exit(1 if fallos else 0)
