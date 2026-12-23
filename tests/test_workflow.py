# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Los seis widgets en un workflow de Orange, como en el lienzo: crear, conectar, medir, guardar
y volver a abrir. Los tests que crean el widget a mano no ven los fallos del lienzo."""
import ast
import io
import os
import sys
import time
import traceback

import _qt
from _util import check, fin

from AnyQt.QtWidgets import QDialog
from Orange.canvas.config import Config
from Orange.widgets.widget import OWWidget
from orangecanvas import config
from orangecanvas.registry import WidgetRegistry
from orangecanvas.scheme import SchemeLink, SchemeNode, compatible_channels
from orangecanvas.scheme.readwrite import scheme_load
from orangewidget.workflow.discovery import WidgetDiscovery
from orangewidget.workflow.widgetsscheme import WidgetsScheme

NUESTRO = "orangecontrib.orange_gualbe_green"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORANGE = ["Orange.widgets." + m for m in (
    "evaluate.owtestandscore", "evaluate.owpredictions", "model.owcalibratedlearner",
    "data.owfile")]
MODULOS = ["_fuente"] + ORANGE[:1] + [
    NUESTRO + ".widgets.ow" + m for m in (
        "datasetcatalog", "knowledgebase", "recommendationmodels", "metafeatures",
        "algorithmrecommender", "greenevaluation")]
# lo que un widget de Orange redefine a propósito
A_PROPOSITO = {"Error", "Warning", "Information", "Inputs", "Outputs", "name", "description",
               "icon", "priority", "keywords", "settingsHandler", "sizeHint", "handleNewSignals",
               "onDeleteWidget", "send_report"}
# (los de ``vars(k)`` incluyen los ajustes; los de ``vars(w)``, los atributos)


def esquema_de_la_ayuda():
    """Orange admite cada enlace que dibuja doc/images/workflow.svg."""
    guion = os.path.join(RAIZ, "assets", "esquema_flujo.py")
    if not os.path.exists(guion):               # el sdist no lleva assets/
        return
    with open(guion, encoding="utf-8") as f:
        enlaces = next(ast.literal_eval(n.value) for n in ast.parse(f.read()).body
                       if isinstance(n, ast.Assign) and n.targets[0].id == "ENLACES")
    registro = WidgetRegistry()
    descubre = WidgetDiscovery(registro)
    for m in ORANGE + MODULOS[2:]:
        descubre.process_widget_module(m, category_name="Prueba")
    tipos = {w.name.replace(" and ", " & "): w for w in registro.widgets()}
    for de, a, senal in enlaces:
        de_, a_ = SchemeNode(tipos[de]), SchemeNode(tipos[a])
        salidas = [c for c in de_.output_channels()
                   if c.name == senal or senal == "Learners" and c.name.endswith(" Learner")]
        posibles = [(o, i) for o in salidas for i in a_.input_channels() if compatible_channels(o, i)]
        check(salidas and {o.name for o, _ in posibles} == {o.name for o in salidas},
              "el esquema de la ayuda es posible: %s → %s (%s)" % (de, a, senal))


def main():
    errores = []

    def apunta(tipo, valor, traza):
        errores.append("".join(traceback.format_exception(tipo, valor, traza)))
    sys.excepthook = apunta             # lo que falla dentro de una señal de Qt acaba aquí

    config.set_default(Config())
    registro = WidgetRegistry()
    descubre = WidgetDiscovery(registro)
    for m in MODULOS:
        descubre.process_widget_module(m, category_name="Prueba")
    widgets = {w.qualified_name.rsplit(".", 1)[-1]: w for w in registro.widgets()}
    check(len(widgets) == len(MODULOS), "Orange descubre todos los widgets")

    def abre():
        s = WidgetsScheme()
        s.widget_manager.set_creation_policy(s.widget_manager.Immediate)
        return s

    def el(esquema, clase):
        return esquema.widget_for_node(next(
            n for n in esquema.nodes if n.description.qualified_name.endswith("." + clase)))

    def hasta(condicion, segundos=30):
        t = time.monotonic()
        while not condicion() and time.monotonic() - t < segundos:
            _qt.app.processEvents()
            time.sleep(.005)
        return condicion()

    s = abre()
    nodos = {k: SchemeNode(w) for k, w in widgets.items()}
    for n in nodos.values():
        s.add_node(n)
    check(not errores, "el lienzo crea los seis widgets sin errores")
    for de, salida, a, entrada in (
            ("OWFuente", "Data", "OWMetaFeatures", "Data"),
            ("OWFuente", "Data", "OWAlgorithmRecommender", "Data"),
            ("OWFuente", "Data", "OWGreenEvaluation", "Data"),
            ("OWFuente", "Data", "OWTestAndScore", "Data"),
            ("OWAlgorithmRecommender", "First Learner", "OWTestAndScore", "Learner"),
            ("OWAlgorithmRecommender", "Second Learner", "OWTestAndScore", "Learner"),
            ("OWAlgorithmRecommender", "Third Learner", "OWTestAndScore", "Learner"),
            ("OWAlgorithmRecommender", "Recommendation", "OWGreenEvaluation", "Recommendation"),
            ("OWDatasetCatalog", "Datasets", "OWKnowledgeBase", "Datasets"),
            ("OWKnowledgeBase", "Knowledge Base", "OWRecommendationModels", "Knowledge Base"),
            ("OWRecommendationModels", "Model", "OWAlgorithmRecommender", "Model"),
            ("OWRecommendationModels", "Model", "OWMetaFeatures", "Model")):
        s.add_link(SchemeLink(nodos[de], nodos[de].output_channel(salida),
                              nodos[a], nodos[a].input_channel(entrada)))
    rec, eva = el(s, "OWAlgorithmRecommender"), el(s, "OWGreenEvaluation")
    prueba = el(s, "OWTestAndScore")
    check(hasta(lambda: rec.outcome is not None),
          "Algorithm Recommender recomienda")
    check(hasta(lambda: eva.given is not None and eva.given is rec.advice),
          "la recomendación llega a Green Evaluation")
    check(hasta(lambda: el(s, "OWMetaFeatures").outcome is not None), "Meta-Features describe")
    check(hasta(lambda: len(prueba.learners) == 3), "Test & Score recibe los tres Learner")
    eva.what = "chosen"
    eva.table.select_keys(["naive_bayes"])
    eva.measure_now()
    t = time.monotonic()                # con el ordenador ocupado tarda casi un minuto
    check(hasta(lambda: eva.task is None, 120) and eva.evaluation.best() is not None,
          "Green Evaluation mide dentro del workflow (%.0f s)" % (time.monotonic() - t))

    eva.minutes = 7.5
    archivo = io.BytesIO()
    s.sync_node_properties()
    s.save_to(archivo, pretty=True, pickle_fallback=True)
    check(NUESTRO.encode() in archivo.getvalue(), "el workflow se guarda")
    archivo.seek(0)
    otro, fallos = abre(), []
    scheme_load(otro, archivo, registry=registro, error_handler=fallos.append)
    check(not fallos and len(otro.links) == len(s.links) and
          el(otro, "OWGreenEvaluation").minutes == 7.5, "y se vuelve a abrir con sus ajustes")

    for clase in (c for c in widgets if NUESTRO in widgets[c].qualified_name):
        w = el(s, clase)
        propios = {n for k in type(w).__mro__ if k.__module__.startswith(NUESTRO)
                   for n in vars(k) if not n.startswith("__")}
        tapados = {n for n in propios if hasattr(OWWidget, n)} - A_PROPOSITO
        tapados |= {n for n in vars(w) if hasattr(QDialog, n)}
        check(not tapados, "%s no tapa nada de Qt ni de Orange %s" % (clase, sorted(tapados)))
    for e in errores:
        print(e)
    check(not errores, "ningún error en todo el recorrido")
    s.clear()
    otro.clear()
    _qt.eventos()


if __name__ == "__main__":
    try:
        esquema_de_la_ayuda()
        main()
    except Exception:
        check(False, traceback.format_exc())      # main() cambia el excepthook
    fin()
