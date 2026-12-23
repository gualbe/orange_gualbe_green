# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Recommendation Models, Meta-Features y Algorithm Recommender."""
from _util import carpeta, check, fin, tabla
from _qt import abre, cierra, espera, eventos, mensajes
from _datos import llenar

import os

import numpy as np
from Orange.evaluation import CrossValidation

from orangecontrib.orange_gualbe_green import api
from orangecontrib.orange_gualbe_green.widgets._common import expectations, verdict
from orangecontrib.orange_gualbe_green.widgets._shared import bus, store
from orangecontrib.orange_gualbe_green.widgets.owalgorithmrecommender import \
    OWAlgorithmRecommender
from orangecontrib.orange_gualbe_green.widgets.owmetafeatures import OWMetaFeatures
from orangecontrib.orange_gualbe_green.widgets.owrecommendationmodels import \
    OWRecommendationModels

s = store()
for nombre, tarea in (("Prueba", "classification"), ("Vacía", None)):
    clave, base = s.create_knowledge(nombre)
    if tarea:
        llenar(base, 40)
    base.close()

# - un recomendador abierto a la vez, para ver que se entera de los cambios -
rec, sale = abre(OWAlgorithmRecommender)
datos = tabla(300)
rec.set_data(datos)
rec.handleNewSignals()
espera(rec)
r = rec.outcome
check([x.name for x in (sale["first"], sale["second"], sale["third"])] ==
      [rec.advice.learner(k).name for k in r.portfolio], "envía los tres del trío")
check(len(sale["ranking"]) == len(r.candidates) == 12 and sale["advice"] is rec.advice,
      "clasificación completa")
res = CrossValidation(k=3)(datos, [sale["first"], sale["second"], sale["third"]])
check(not any(res.failed) and res.predicted.shape == (3, 300), "listos para Test & Score")
orden = lambda: [x["c"].algorithm for x in rec.table.rows_model.rows]
antes = orden()
rec.slider.setValue(100)
check(orden() != antes and rec.time_weight == 100 and rec.task is None,
      "el deslizador reordena sin volver a calcular")
rec.slider.setValue(0)
check(orden() == antes, "y vuelve")
rec._metric_chosen(rec.metric_combo.findData(rec.advice.metrics[1]))
check(rec.outcome.metric == rec.advice.metrics[1] and rec.metric_combo.currentIndex() == 1,
      "otra medida")
rec._metric_chosen(0)
rec.send_what = "chosen"
rec.table.select_keys(["knn", "tree"])
eventos()
check({sale["first"].name, sale["second"].name} == {rec.advice.learner(k).name
                                                    for k in ("knn", "tree")}
      and sale["third"] is None, "los elegidos en la tabla")
rec.table.selectAll()
eventos()
check("Only the first three" in rec.sent_note.text(), "más de tres se avisa")
rec.send_what = "trio"
raro = tabla(60, clases=2, ausentes=.97)
rec.set_data(raro)
rec.handleNewSignals()
espera(rec)
check(rec.Warning.note.is_shown() or rec.Error.failure.is_shown(),
      "un conjunto raro se avisa: %s" % mensajes(rec))
sin = tabla(50)[:, :-1]
rec.set_data(datos.transform(type(datos.domain)(datos.domain.attributes)))
rec.handleNewSignals()
espera(rec)
check(rec.Error.failure.is_shown() and sale["first"] is None and sale["advice"] is None,
      "sin objetivo: %s" % mensajes(rec))
rec.set_data(datos)
rec.handleNewSignals()
espera(rec)
check(not rec.Error.active and sale["first"] is not None, "y se recupera")

# - modelos -
w, out = abre(OWRecommendationModels)
check([r["name"] for r in w.rows] == ["Built-in model"] and out.get("model") is None or
      out["model"].model == "factory", "el de fábrica")
w.read()
check(out["model"].model == "factory" and not w.buttons["Delete…"].isEnabled()
      and not w.train_button.isEnabled(), "que no se borra")
w.insert_base(0, api.KnowledgeRef("vacia", "Vacía"))
w.handleNewSignals()
check(w.bases_to_use() == ["vacia"], "la base conectada manda")
w.name_edit.setText("Nada")
w.train()
espera(w)
check(w.Error.failure.is_shown() and len(w.rows) == 1, "sin datos no hay modelo: %s" % mensajes(w))
w.set_base(0, api.KnowledgeRef("prueba", "Prueba"))
w.handleNewSignals()
w.train()
espera(w)
check(len(w.rows) == 2 and out["model"].label == "Nada · v1" and w.Information.note.is_shown(),
      "entrenar: %s" % mensajes(w))
espera(rec)
check(rec.advice.model.model == "factory", "el que está en uso no cambia solo")
w.use()
espera(rec)
check(rec.advice.model.label == "Nada · v1", "usarlo cambia los demás widgets")
check([r["key"] for r in w.rows if r["active"]] == ["nada"] and out["model"].model == "nada", "en uso")
w.target_combo.setCurrentIndex(w.target_combo.findData("nada"))
check(w.name_edit.isHidden() and w.train_button.isEnabled(), "versión nueva")
w.train()
espera(w)
check([(r["key"], r["version"]) for r in w.rows] == [("factory", 1), ("nada", 1), ("nada", 2)],
      "dos versiones")
espera(rec)
w.annotate("con más datos")
w.rename("Mi modelo")
check(w.current()["notes"] == "con más datos" and w.current()["name"] == "Mi modelo",
      "renombrar y anotar")
w.table.selectAll()
eventos()
check("only be compared" in w.texts["classification"].text(), "comparar varios")
w.table.select_keys([("nada", 1)])
eventos()
w.use()
check(s.active().version == 1, "volver a una versión anterior")
ruta = os.path.join(carpeta(), "m.greenmodel")
w.export(ruta)
w.import_file(ruta)
check(w.current()["key"] not in ("nada", "factory") and len(w.rows) == 4, "exportar e importar")
w.delete()
check(len(w.rows) == 3, "borrar")
with open(ruta, "wb") as f:
    f.write(b"PK nada")
w.import_file(ruta)
check(w.Error.failure.is_shown() and len(w.rows) == 3, "archivo ajeno que no vale")
w.table.select_keys([("factory", 1)])
eventos()
check(out["model"].model == "factory", "la salida sigue a la selección")
espera(rec)
rec.set_model(out["model"])
rec.handleNewSignals()
espera(rec)
check(rec.advice.model.model == "factory" and s.active().model == "nada",
      "un modelo conectado manda sobre el que está en uso")
cierra(w, rec)

# - meta-características -
m, sale = abre(OWMetaFeatures)
s.activate("factory")
for t in (datos, tabla(200, "r")):
    m.set_data(t)
    m.handleNewSignals()
    espera(m)
    v = api.extract(api.prepare(t).table, landmarks=False).values
    x = sale["meta"]
    check(len(x) == 1 and [a.name for a in x.domain.attributes] == list(v)
          and np.allclose(x.X[0], list(v.values()), equal_nan=True), "tabla de una fila")
    check(all(0 <= r["place"] <= 1 for r in m.table.rows_model.rows if r["place"] == r["place"]
              and r["place"] is not None) and len(m.table.rows_model.rows) == len(v), "su sitio")
s.activate("nada", 1)
bus.models.emit()
espera(m)
check(m.outcome["model"] is None and "no datasets" in m.model_note.text(),
      "el modelo en uso no sabe de esta tarea y se dice")
m.landmarks = True
m.restart()
espera(m)
check(any(r["key"].startswith("mark_") and np.isfinite(r["value"])
          for r in m.table.rows_model.rows), "modelos rápidos")
cierra(m)

# lo que se dice de un modelo: a la mejora del primero solo se le pide más margen
v = store().load_model("factory").validation
check("clear for the three together; for the first one alone, only likely"
      in expectations(v["classification"], "classification"), "clasificación: claro, el trío")
check("no proven difference" in expectations(v["regression"], "regression"), "regresión: nada claro")
seguro = dict(v["classification"], gain1_low=.004)
check("both for the first one alone and" in expectations(seguro, "classification"), "los dos claros")
check("only clear for the first" in expectations(dict(seguro, gain3_low=-.001), "classification"),
      "solo el primero, claro")
solo = dict(v["classification"], gain3_low=-.001)
check("likely" in expectations(solo, "classification") and verdict(solo) == "unclear",
      "solo el primero: probable, y el veredicto no presume")
fin()
