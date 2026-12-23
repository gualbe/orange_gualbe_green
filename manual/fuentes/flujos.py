# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Dibujos del manual: los workflows, los iconos, el esquema de la idea y los ejemplos.

    python flujos.py CARPETA_DE_CAPTURAS        (con el Python de Orange, en macOS o Windows)
"""
import glob
import os

from lienzo import CAPTURAS, DATA, RAIZ, REGISTRO, _oculta, dibuja, errores, pausa

from AnyQt.QtCore import QPointF, QRectF, Qt
from AnyQt.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF
from AnyQt.QtSvg import QSvgRenderer
from AnyQt.QtWidgets import QWidget
from orangecanvas.preview import previewdialog, previewmodel
from orangecanvas.registry import set_global_registry

SUAVES = QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing


def icono(nombre):
    svg = QSvgRenderer(os.path.join(RAIZ, "orangecontrib", "orange_gualbe_green", "widgets",
                                    "icons", nombre + ".svg"))
    im = QImage(360, 360, QImage.Format.Format_ARGB32)
    im.fill(0)
    p = QPainter(im)
    p.setRenderHints(SUAVES)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#7CB342"))
    p.drawEllipse(4, 4, 352, 352)
    svg.render(p, QRectF(62, 62, 236, 236))
    p.end()
    im.save(os.path.join(CAPTURAS, "icono_%s.png" % nombre))


def idea():
    cajas = (("Sus datos", "una tabla con objetivo", "#FFD39F"),
             ("Descripción", "unos 30 números", "#DCEDC8"),
             ("Experiencia", "387 conjuntos medidos", "#DCEDC8"),
             ("Estimación", "pérdida, tiempo, riesgo", "#DCEDC8"),
             ("Tres algoritmos", "que se complementan", "#7CB342"))
    ancho, alto, hueco, k = 206, 92, 38, 3
    im = QImage((len(cajas) * (ancho + hueco) - hueco + 8) * k, (alto + 8) * k,
                QImage.Format.Format_RGB32)
    im.fill(QColor("white"))
    p = QPainter(im)
    p.setRenderHints(SUAVES)
    p.scale(k, k)
    for i, (titulo, texto, color) in enumerate(cajas):
        x = 4 + i * (ancho + hueco)
        p.setPen(QPen(QColor("#558B2F"), 1.5))
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(x, 4, ancho, alto), 10, 10)
        p.setPen(QColor("#1B1B1B"))
        for tam, negrita, y, t in ((20, True, 14, titulo), (16, False, 50, texto)):
            f = QFont("Arial")
            f.setPixelSize(tam)
            f.setBold(negrita)
            p.setFont(f)
            p.drawText(QRectF(x, y, ancho, 32), Qt.AlignmentFlag.AlignCenter, t)
        if i:
            y = 4 + alto / 2
            p.setPen(QPen(QColor("#555555"), 3))
            p.drawLine(QPointF(x - hueco + 5, y), QPointF(x - 14, y))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#555555"))
            p.drawPolygon(QPolygonF([QPointF(x - 4, y), QPointF(x - 16, y - 7),
                                     QPointF(x - 16, y + 7)]))
    p.end()
    im.save(os.path.join(CAPTURAS, "idea.png"))


def ejemplos():
    """El cuadro Help → Example Workflows con los del add-on, sin la ruta de este ordenador."""
    set_global_registry(REGISTRO)               # con él dibuja las miniaturas
    d = previewdialog.PreviewDialog()
    d.setModel(previewmodel.PreviewModel(items=[previewmodel.PreviewItem(path=p) for p in sorted(
        glob.glob(os.path.join(RAIZ, "orangecontrib", "orange_gualbe_green", "tutorials", "*.ows")))]))
    _oculta(d)
    d.model().delayedScanUpdate()
    pausa(3)
    d.setCurrentIndex(2)
    pausa(1)
    for nombre in ("path-label", "path-text"):
        d.findChild(QWidget, nombre).hide()     # si Orange les cambia el nombre, falla aquí
    pausa(.3)
    d.grab().toImage().save(os.path.join(CAPTURAS, "ejemplos.png"))
    d.hide()


def workflows():
    tres = ("First Learner", "Second Learner", "Third Learner")
    sample, rest, rec = "Data Sample", "Remaining Data", "Recommendation"
    dibuja("wf_mapa", {
        "f": ("File", 330, 30), "m": ("MF", 560, -60), "a": ("AR", 560, 170), "t": ("TS", 840, 250),
        "g": ("GE", 840, 90), "c": ("Cat", 0, 250), "k": ("KB", 165, 250), "r": ("RM", 340, 250)},
           [("f", DATA, "m", DATA), ("f", DATA, "a", DATA), ("f", DATA, "g", DATA),
            ("a", tres[0], "t", "Learner"), ("a", rec, "g", rec), ("c", "Datasets", "k", "Datasets"),
            ("k", "Knowledge Base", "r", "Knowledge Base"), ("r", "Model", "a", "Model")])
    dibuja("wf1", {"f": ("File", 0, 0), "a": ("AR", 190, 110), "t": ("TS", 480, 0)},
           [("f", DATA, "a", DATA), ("f", DATA, "t", DATA)]
           + [("a", o, "t", "Learner") for o in tres])
    dibuja("wf2", {"f": ("File", 0, 0), "a": ("AR", 190, 90), "g": ("GE", 420, 0)},
           [("f", DATA, "a", DATA), ("f", DATA, "g", DATA), ("a", rec, "g", rec)])
    dibuja("wf4", {"f": ("File", 0, 0), "a": ("AR", 190, 0), "t": ("Table", 400, 0)},
           [("f", DATA, "a", DATA), ("a", "Ranking", "t", DATA)])
    dibuja("wf5", {
        "f": ("File", 0, 0, "File (heart_disease)"), "g": ("File", 0, 130, "File (brown-selected)"),
        "a": ("MF", 190, 0), "b": ("MF", 190, 130, "Meta-Features (1)"), "c": ("Concat", 470, 65),
        "t": ("Table", 650, 65)},
           [("f", DATA, "a", DATA), ("g", DATA, "b", DATA),
            ("a", "Meta-Features", "c", "Additional Data"),
            ("b", "Meta-Features", "c", "Additional Data"), ("c", DATA, "t", DATA)])
    dibuja("wf6", {"c": ("Cat", 0, 60), "a": ("AR", 210, 0), "t": ("Table", 210, 125)},
           [("c", DATA, "a", DATA), ("c", DATA, "t", DATA)])
    dibuja("wf7", {"f": ("File", 0, 0, "File (zoo)"), "g": ("File", 0, 110, "File (brown-selected)"),
                   "h": ("File", 0, 220, "File (housing)"), "k": ("KB", 210, 110)},
           [(x, DATA, "k", DATA) for x in "fgh"])
    dibuja("wf8", {"k": ("KB", 0, 0), "m": ("RM", 230, 0)},
           [("k", "Knowledge Base", "m", "Knowledge Base")])
    dibuja("wf9", {"f": ("File", 0, 100), "s": ("Sampler", 150, 100), "a": ("AR", 340, -10),
                   "g": ("GE", 560, 60), "t": ("TS", 760, 190)},
           [("f", DATA, "s", DATA), ("s", sample, "a", DATA), ("s", sample, "g", DATA),
            ("a", rec, "g", rec), ("g", "Best Learner", "t", "Learner"), ("s", sample, "t", DATA),
            ("s", rest, "t", "Test Data")])
    dibuja("wf9b", {"g": ("GE", 0, 0), "s": ("Sampler", 0, 130), "c": ("Cal", 230, 0),
                    "p": ("Pred", 440, 130)},
           [("g", "Best Learner", "c", "Base Learner"), ("s", sample, "c", DATA),
            ("c", "Model", "p", "Predictors"), ("s", rest, "p", DATA)])


if __name__ == "__main__":
    for n in ("recommender", "greenevaluation", "metafeatures", "datasetcatalog", "knowledgebase",
              "recommendationmodels"):
        icono(n)
    idea()
    workflows()
    ejemplos()
    assert not errores
