# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lo que deben cumplir los seis widgets: nombres, ajustes, idioma, informe y memoria."""
from _util import check, fin
from _qt import abre, app, cierra, espera, eventos, mensajes

from _claves_i18n import NO_SE_TRADUCEN

import gc
import inspect
import os
import weakref

from AnyQt.QtCore import QEvent
from AnyQt.QtSvg import QSvgRenderer
from AnyQt.QtWidgets import QScrollArea
from Orange.data import Table
from Orange.widgets.settings import Setting
from Orange.widgets.widget import OWWidget

from orangecontrib.orange_gualbe_green import i18n, widgets
from orangecontrib.orange_gualbe_green.widgets import _common as c
from orangecontrib.orange_gualbe_green.widgets._i18n_qt import switch_language
from orangecontrib.orange_gualbe_green.widgets.owalgorithmrecommender import \
    OWAlgorithmRecommender
from orangecontrib.orange_gualbe_green.widgets.owdatasetcatalog import OWDatasetCatalog
from orangecontrib.orange_gualbe_green.widgets.owgreenevaluation import OWGreenEvaluation
from orangecontrib.orange_gualbe_green.widgets.owknowledgebase import OWKnowledgeBase
from orangecontrib.orange_gualbe_green.widgets.owmetafeatures import OWMetaFeatures
from orangecontrib.orange_gualbe_green.widgets.owrecommendationmodels import \
    OWRecommendationModels

TODOS = [OWDatasetCatalog, OWKnowledgeBase, OWRecommendationModels, OWMetaFeatures,
         OWAlgorithmRecommender, OWGreenEvaluation]
CON_DATOS = (OWMetaFeatures, OWAlgorithmRecommender, OWGreenEvaluation)
heart = Table("heart_disease")

# - declaración -
carpeta_widgets = os.path.dirname(widgets.__file__)
check([w.name for w in sorted(TODOS, key=lambda w: w.priority)] == [
    "Dataset Catalog", "Knowledge Base", "Recommendation Models", "Meta-Features",
    "Algorithm Recommender", "Green Evaluation"], "nombres y orden")
for w in TODOS:
    ruta = os.path.join(carpeta_widgets, w.icon)
    svg = open(ruta, encoding="utf-8").read() if os.path.exists(ruta) else ""
    check(QSvgRenderer(ruta).isValid() and 'viewBox="0 0 48 48"' in svg, "icono de " + w.name)
check(QSvgRenderer(os.path.join(carpeta_widgets, widgets.ICON)).isValid(), "icono de la categoría")

# - trampa 8: ni ajustes ni atributos con nombre de método de Qt -
metodos = {n for n, v in inspect.getmembers(OWWidget) if callable(v)}
for cls in TODOS:
    propios = {n for n, v in vars(cls).items() if isinstance(v, Setting)}
    check(not propios & metodos, "%s: ajustes sin nombre de método" % cls.name)

# - formatos en los dos idiomas -
i18n.set_language("en", persist=False)
ingles = [c.num(1234.5, 1), c.seconds(.0123), c.seconds(90), c.seconds(600), c.energy(2e-6),
          c.grams(1500), c.percent(.123, 1), c.num(float("nan")), c.size(3 * 2 ** 20), c.count(1e5)]
check(ingles == ["1,234.5", "12 ms", "90 s", "10 min", "2.0 mWh", "1.5 kg", "12.3 %", "–",
                 "3.0 MB", "100k"], "formatos en inglés %s" % ingles)
i18n.set_language("es", persist=False)
check([c.num(1234.5, 1), c.num(-.5, 1), c.short(.012345)] == ["1.234,5", "−0,5", "0,0123"],
      "y en español")
i18n.set_language("en", persist=False)

# - tabla: orden, selección y huecos al final -
t = c.RowsTable([c.Column("Name", lambda r: r[0]), c.Column("Value", lambda r: r[1])],
                key=lambda r: r[0])
t.set_rows([("b", 2.0), ("a", None), ("c", 1.0), ("d", float("nan"))])
t.select_keys(["c"])
cambios = []
t.changed.connect(lambda: cambios.append(1))
t.sortByColumn(1, c.Qt.SortOrder.DescendingOrder)
nombres = lambda: [r[0] for r in t.rows_model.rows]
check(nombres()[:2] == ["b", "c"] and set(nombres()[2:]) == {"a", "d"}
      and t.selected_keys() == ["c"], "ordenar deja los huecos al final y lo elegido igual")
t.set_rows([("c", 5.0), ("e", 9.0)])
check(t.selected_keys() == ["c"] and nombres() == ["e", "c"] and not cambios,
      "cambiar las filas conserva el orden y la selección, sin avisar")
t.deleteLater()

# - el panel izquierdo no recorta sus textos, que llegan después de abrirse -
for idioma in ("es", "en"):
    i18n.set_language(idioma, persist=False)
    for cls in TODOS:
        for datos in (heart, Table("housing")) if cls in CON_DATOS else (None,):
            w, _ = abre(cls)
            w.show()
            eventos()
            if datos is not None:
                w.set_data(datos)
                w.handleNewSignals()
            espera(w)
            w.resize(w.sizeHint())      # más baja, Orange resta el hueco de la barra
            eventos()
            panel = w.controlArea
            while not isinstance(panel, QScrollArea):
                panel = panel.parentWidget()
            check(w.controlArea.width() <= panel.viewport().width(), "%s (%s, %s): cabe (%d en %d)" % (
                cls.name, idioma, datos and datos.name, w.controlArea.width(),
                panel.viewport().width()))
            cierra(w)

# - ajustes que no valen -
MALOS = {
    OWDatasetCatalog: dict(source_key="otra", min_rows="x", max_mb=-3, only_open=[], suite=5,
                           chosen_by_source={"openml": 4, "z": ["a"]}, search_text=None),
    OWKnowledgeBase: dict(base_key="no-existe", minutes=float("nan"), max_rows=None, workers=-4,
                          current_tab=99),
    OWRecommendationModels: dict(ticked=5, chosen_model=("no", 3), thorough="sí"),
    OWMetaFeatures: dict(landmarks="x", splitter_state=b"basura"),
    OWAlgorithmRecommender: dict(time_weight=400, measure="nada", send_what=3),
    OWGreenEvaluation: dict(what="?", watts=-1, zone_key="XX", power_key="z", pue=None,
                            intensity=float("inf"), target_base=7)}
for cls, malos in MALOS.items():
    w, out = abre(cls, malos)
    if cls in CON_DATOS:
        w.set_data(heart)
        w.handleNewSignals()
    w.show()
    bien = espera(w)
    eventos()
    check(bien and not w.Error.active, "%s: se abre con ajustes no válidos %s" % (
        cls.name, mensajes(w)))
    cierra(w)

# - idioma en caliente, informe, quitar los datos, cierre y memoria -
for cls in TODOS:
    w, out = abre(cls)
    w.show()
    if cls in CON_DATOS:
        w.set_data(heart)
        w.handleNewSignals()
    espera(w)
    switch_language("es")
    espera(w)
    titulos = {b.title() for b in w.controlArea.findChildren(c.QWidget.__mro__[0])
               if hasattr(b, "title") and callable(b.title)}
    check(titulos and titulos <= set(i18n.ES.values()), "%s: en español %s" % (
        cls.name, sorted(titulos)[:3]))
    check(w.locale().toString(1.5) == "1,5", "%s: coma decimal" % cls.name)
    w.create_report_html()
    w.send_report()
    check(True, "%s: informe" % cls.name)
    switch_language("en")
    espera(w)
    if cls in CON_DATOS:
        w.set_data(None)
        w.handleNewSignals()
        espera(w)
        check(all(v is None for v in out.values()), "%s: sin datos no envía nada" % cls.name)
        w.set_data(heart)
        w.handleNewSignals()          # se cierra con una tarea en marcha
    ref = weakref.ref(w)
    cierra(w)
    del w, out
    for _ in range(3):
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        eventos()
        gc.collect()
    check(ref() is None, "%s: no se queda en memoria" % cls.name)
faltan = set(i18n.missing_keys()) - NO_SE_TRADUCEN
check(not faltan, "nada sin traducir %s" % faltan)
fin()
