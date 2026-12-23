# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Capturas de los widgets para la ayuda y el README, sin enseñar ventanas.

    PYTHONNOUSERSITE=1 /Applications/Orange.app/Contents/MacOS/python assets/capturas_ayuda.py es
    PYTHONNOUSERSITE=1 /Applications/Orange.app/Contents/MacOS/python assets/capturas_ayuda.py en

Con una carpeta detrás del idioma, las deja en ella en vez de en ``doc/images``. Usa un almacén
vacío: nada de los modelos o las bases del usuario sale en las imágenes.
"""
import os
import sys
import tempfile
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from AnyQt.QtCore import Qt                              # noqa: E402
from AnyQt.QtWidgets import QApplication                 # noqa: E402

from Orange.data import Table                            # noqa: E402

from orangecontrib.orange_gualbe_green import i18n       # noqa: E402
from orangecontrib.orange_gualbe_green.core import store as almacen  # noqa: E402

IDIOMA = sys.argv[1]
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "doc", "images")
TEMPORAL = tempfile.TemporaryDirectory()
almacen.default_root = lambda: TEMPORAL.name

from orangecontrib.orange_gualbe_green.widgets import (  # noqa: E402
    owalgorithmrecommender, owdatasetcatalog, owgreenevaluation, owknowledgebase,
    owmetafeatures, owrecommendationmodels)

app = QApplication([])
i18n.set_language(IDIOMA, persist=False)
os.makedirs(SALIDA, exist_ok=True)


def esperar(w, segundos=120):
    fin, quieto = time.time() + segundos, 0
    while quieto < 5 and time.time() < fin:
        app.processEvents()
        time.sleep(.01)
        quieto = 0 if w.task is not None else quieto + 1
    if w.task is not None:
        raise SystemExit("no ha terminado: " + w.name)


def abrir(clase, datos=None):
    w = clase()
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    w.show()
    if datos is not None:
        w.set_data(datos)
        w.handleNewSignals()
    esperar(w)
    return w


def captura(w, nombre):
    w.resize(w.sizeHint())                  # después de show(): antes no tiene efecto
    for _ in range(10):
        app.processEvents()
        time.sleep(.02)
    imagen = w.grab().toImage()
    if imagen.width() > 1600:               # las de pantalla Retina ocupan el triple
        imagen = imagen.scaledToWidth(1600, Qt.TransformationMode.SmoothTransformation)
    imagen.save(os.path.join(SALIDA, f"{nombre}_{IDIOMA}.png"), "PNG", 0)


datos = Table("heart_disease")

w = abrir(owdatasetcatalog.OWDatasetCatalog)
w.table.select_keys([e.key for e in w.entries if e.name == "wine_recognition"])
w._draw_map()
captura(w, "datasetcatalog")
w.onDeleteWidget()

w = abrir(owknowledgebase.OWKnowledgeBase)
for i, nombre in enumerate(("knowledgebase", "knowledgebase_algorithms",
                            "knowledgebase_diversity")):
    w.tabs.setCurrentIndex(i)
    captura(w, nombre)
w.onDeleteWidget()

w = abrir(owrecommendationmodels.OWRecommendationModels)
captura(w, "recommendationmodels")
w.onDeleteWidget()

for clase, nombre in ((owmetafeatures.OWMetaFeatures, "metafeatures"),
                      (owalgorithmrecommender.OWAlgorithmRecommender, "algorithmrecommender")):
    w = abrir(clase, datos)
    captura(w, nombre)
    w.onDeleteWidget()

w = abrir(owgreenevaluation.OWGreenEvaluation, datos)
w.measure_now()
esperar(w)
captura(w, "greenevaluation")
w.onDeleteWidget()
