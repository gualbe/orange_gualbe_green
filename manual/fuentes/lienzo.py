# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Workflows de Orange de verdad, sin enseñar ventanas: crear, conectar, esperar y capturar.

Los ajustes, el idioma y el almacén son temporales (tests/_util.py) y la red está cortada.
"""
import json
import os
import re
import socket
import sys
import time
import traceback

os.environ["QT_QPA_PLATFORM"] = "cocoa" if sys.platform == "darwin" else "windows"
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "tests"))
import _util  # noqa: E402,F401  pylint: disable=wrong-import-position,unused-import

from AnyQt.QtCore import QPoint, QRectF, Qt
from AnyQt.QtGui import QColor, QImage, QPainter
from AnyQt.QtWidgets import QAbstractButton, QApplication, QGroupBox, QWidget
from orangecanvas import config
from orangecanvas.document.editlinksdialog import EditLinksDialog
from orangecanvas.document.schemeedit import SchemeEditWidget
from orangecanvas.registry import CategoryDescription, WidgetRegistry
from orangecanvas.registry.qt import QtWidgetRegistry
from orangecanvas.scheme import Scheme, SchemeLink, SchemeNode
from orangewidget.workflow.discovery import WidgetDiscovery
from orangewidget.workflow.widgetsscheme import WidgetsScheme

app = QApplication.instance() or QApplication(["manual"])

from Orange.canvas.config import Config  # noqa: E402
from orangecontrib.orange_gualbe_green import i18n  # noqa: E402

i18n.set_language("es", persist=False)
config.set_default(Config())
CAPTURAS = os.path.abspath(sys.argv[1])
os.makedirs(CAPTURAS, exist_ok=True)
DATA = "Data"
NUESTRO = "orangecontrib.orange_gualbe_green.widgets.ow"
MODULOS = {
    "File": "data.owfile", "Table": "data.owtable", "Sampler": "data.owdatasampler",
    "Concat": "data.owconcatenate", "TS": "evaluate.owtestandscore",
    "Pred": "evaluate.owpredictions", "Cal": "model.owcalibratedlearner",
    "Cat": "datasetcatalog", "KB": "knowledgebase", "RM": "recommendationmodels",
    "MF": "metafeatures", "AR": "algorithmrecommender", "GE": "greenevaluation"}
MODULOS = {k: "Orange.widgets." + m if "." in m else NUESTRO + m for k, m in MODULOS.items()}
COLORES = {"Data": "#FFD39F", "Transform": "#FF9D5E", "Evaluate": "#C3F3F3", "Model": "#FAC1D9",
           "Green Computing": "#7CB342"}


def _registro():
    plano = WidgetRegistry()
    for name, color in COLORES.items():
        plano.register_category(CategoryDescription(name, background=color))
    descubre = WidgetDiscovery(plano)
    for m in MODULOS.values():
        descubre.process_widget_module(m, category_name="Data")
    registro = QtWidgetRegistry(plano)
    out = {}
    for d in registro.widgets():
        m = d.qualified_name.rsplit(".", 1)[0]
        if m.startswith(NUESTRO):
            d.category = "Green Computing"
        elif m.endswith(("owdatasampler", "owconcatenate")):
            d.category = "Transform"
        else:
            d.category = m.split(".")[2].capitalize()
        out[m] = d
    return registro, {k: out[m] for k, m in MODULOS.items()}


REGISTRO, TIPOS = _registro()
errores = []


def _apunta(tipo, valor, traza):
    errores.append("".join(traceback.format_exception(tipo, valor, traza)))
    print(errores[-1], flush=True)


def _sin_red(*_, **__):
    raise OSError("este guion no usa la red")


sys.excepthook = _apunta
socket.socket.connect = _sin_red


def pausa(s=.4):
    t = time.monotonic()
    while time.monotonic() - t < s:
        app.processEvents()
        time.sleep(.005)


def hasta(condicion, s=1800):
    t = time.monotonic()
    while not condicion():
        if time.monotonic() - t > s:
            raise TimeoutError("no se cumple en %d s" % s)
        app.processEvents()
        time.sleep(.005)


def listo(w):
    """Espera a que el widget no tenga ninguna tarea en marcha."""
    pausa(.4)
    hasta(lambda: w.task is None)
    pausa(.3)


class Flujo:
    def __init__(self):
        self.esquema, self.nodos = WidgetsScheme(), {}
        manager = self.esquema.widget_manager
        manager.set_creation_policy(manager.Immediate)

    def pon(self, clave, tipo):
        self.nodos[clave] = SchemeNode(TIPOS[tipo], position=(150 + 90 * len(self.nodos), 150))
        self.esquema.add_node(self.nodos[clave])
        return self.w(clave)

    def w(self, clave):
        return self.esquema.widget_for_node(self.nodos[clave])

    def archivo(self, clave, nombre):
        import Orange
        w = self.w(clave) if clave in self.nodos else self.pon(clave, "File")
        w.add_path(os.path.join(os.path.dirname(Orange.__file__), "datasets", nombre))
        w.load_data()
        pausa(.3)

    def une(self, *enlaces):
        for de, salida, a, entrada in enlaces:
            de, a = self.nodos[de], self.nodos[a]
            self.esquema.add_link(SchemeLink(de, de.output_channel(salida), a,
                                             a.input_channel(entrada)))
            pausa(.1)


def _oculta(w):
    w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    w.show()
    pausa(.3)


def foto(w, nombre, tam=None):
    """Captura del widget y, en un JSON, dónde está cada control (para rotular y recortar)."""
    _oculta(w)
    w.resize(*(tam or (w.sizeHint().width(), w.sizeHint().height())))
    pausa(.6)
    im = w.grab().toImage()
    im.save(os.path.join(CAPTURAS, nombre + ".png"))
    k, sitio = im.width() / w.width(), {}

    def apunta(clave, x):
        if x.isVisible() and x is not w:
            q = x.mapTo(w, QPoint(0, 0))
            sitio[clave] = [round(v * k) for v in (q.x(), q.y(), x.width(), x.height())]
    for clave, v in vars(w).items():
        if isinstance(v, QWidget):
            apunta(clave, v)
    if "splitter" in sitio and w.splitter.count() > 1:
        apunta("splitter_abajo", w.splitter.widget(1))
    for g in w.findChildren(QGroupBox):
        apunta("caja:" + g.title(), g)
    for b in w.findChildren(QAbstractButton):
        if b.text():
            apunta("boton:" + b.text(), b)
    with open(os.path.join(CAPTURAS, nombre + ".json"), "w", encoding="utf-8") as f:
        json.dump(sitio, f, ensure_ascii=False, indent=0)
    print("captura", nombre, im.width(), im.height(), flush=True)


def foto_enlaces(a, b, nombre, enlaces):
    """El cuadro de Orange para elegir conexiones."""
    d = EditLinksDialog()
    d.setNodes(a, b)
    d.setLinks([(a.output_channel(o), b.input_channel(i)) for o, i in enlaces])
    _oculta(d)
    d.adjustSize()
    pausa(.3)
    d.grab().toImage().save(os.path.join(CAPTURAS, nombre + ".png"))
    d.hide()


def dibuja(nombre, nodos, enlaces):
    """Un workflow como se ve en el lienzo. ``nodos`` = {clave: (tipo, x, y[, título])}."""
    s, n = Scheme(), {}
    for k, (tipo, x, y, *titulo) in nodos.items():
        n[k] = SchemeNode(TIPOS[tipo], title=titulo[0] if titulo else TIPOS[tipo].name,
                          position=(x + 300, y + 300))
        s.add_node(n[k])
    for a, o, b, i in enlaces:
        s.add_link(SchemeLink(n[a], n[a].output_channel(o), n[b], n[b].input_channel(i)))
    e = SchemeEditWidget()
    e.setRegistry(REGISTRO)
    e.setScheme(s)
    e.resize(1400, 900)
    _oculta(e)
    escena = e.scene()
    escena.clearSelection()
    pausa(.2)
    r = escena.itemsBoundingRect().adjusted(-6, -4, 6, 4)
    im = QImage(int(r.width() * 3), int(r.height() * 3), QImage.Format.Format_RGB32)
    im.fill(QColor("white"))
    p = QPainter(im)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
                     | QPainter.RenderHint.SmoothPixmapTransform)
    escena.render(p, QRectF(im.rect()), r)
    p.end()
    im.save(os.path.join(CAPTURAS, nombre + ".png"))
    e.hide()
    print("workflow", nombre, flush=True)


def limpio(html):
    return re.sub("<[^>]+>", " ", html)


def filas(tabla):
    """Imprime lo que se lee en una tabla."""
    m = getattr(tabla, "rows_model", None) or tabla.model
    for i in range(m.rowCount()):
        print("  ", [m.data(m.index(i, j)) for j in range(m.columnCount())])
    sys.stdout.flush()
