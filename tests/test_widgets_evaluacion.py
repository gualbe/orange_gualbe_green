# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Green Evaluation: medir, comparar con lo previsto y añadir a una base."""
from _util import check, fin, tabla
from _qt import abre, cierra, espera, eventos, mensajes

import numpy as np

from orangecontrib.orange_gualbe_green import api
from orangecontrib.orange_gualbe_green.widgets._shared import active_model, store
from orangecontrib.orange_gualbe_green.widgets.owgreenevaluation import OWGreenEvaluation

original = api.evaluate
api.evaluate = lambda data, keys, config, predicted, **k: original(
    data, keys, api.Config(folds=3, repeats=1, idle_wait=1, attempts=1, time_limit=config.time_limit),
    predicted, **k)

w, out = abre(OWGreenEvaluation)
datos = tabla(200)
w.set_data(datos)
w.handleNewSignals()
espera(w)
filas = lambda: {r["m"].algorithm: r for r in w.table.rows_model.rows}
check(len(filas()) == 12 and all(r["m"].status == "predicted" for r in filas().values())
      and out["results"] is None and w.run_button.isEnabled(), "antes de medir, solo previsiones")
check(not w.add_button.isEnabled(), "nada que añadir")
uno = filas()["tree"]
w._energy_changed()
for clave, w_ in (("desktop", 8.13), ("server", 4.17)):
    w.power_key = clave
    w._energy_changed()
    check(np.isclose(w.energy_model().watts_per_core, w_) and not w.watts_spin.isEnabled(),
          "potencia: " + clave)
w.power_key, w.zone_key = "custom", "custom"
w._energy_changed()
w.watts_spin.setValue(10)
w.intensity_spin.setValue(100)
e = w.energy_model()
check((e.watts_per_core, e.carbon_intensity) == (10, 100) and w.watts_spin.isEnabled(),
      "valores propios")
r = filas()["tree"]
check(np.isclose(r["grams"], r["kwh"] * 100) and np.isclose(
    r["kwh"], r["m"].predicted_seconds * 10 / 3.6e6), "energía y CO₂ de lo previsto")
w.what = "chosen"
w.table.select_keys(["tree", "naive_bayes"])
eventos()
check(set(w.keys()) == {"tree", "naive_bayes"}, "los elegidos en la tabla")
w.measure_now()
check(w.stop_button.isEnabled() and not w.run_button.isEnabled(), "midiendo")
espera(w)
medidos = {k for k, r in filas().items() if r["m"].status == "ok"}
check(medidos == {"tree", "naive_bayes"} and out["best"] is not None
      and len(out["results"]) == 12, "medidos: %s" % mensajes(w))
check("saved" in w.head.text() and "The best" in w.head.text(), "titular: " + w.head.text())
t = out["results"]
estado = t.get_column("status")
check(np.isfinite(t.get_column("CPU seconds")).sum() == 2 and (estado == 0).sum() == 2, "tabla")
clave, base = store().create_knowledge("Destino")
base.close()
w._fill_bases()
check(w.add_button.isEnabled(), "se puede añadir")
w.add_to_base()
w.add_to_base()
with store().open_knowledge(clave) as base:
    check(base.summary()["datasets"] == {"classification": 1} and len(base.runs()) == 2,
          "añadido una sola vez")

# - con una recomendación conectada -
otra = tabla(150, "r", semilla=4)
bien, mal = (api.Advice.of(t, active_model()) for t in (otra, datos))
w.set_data(otra)
w.set_advice(bien)
w.handleNewSignals()
check(w.task is None and w.advice is bien and w.trio == bien.recommend().portfolio,
      "usa la recomendación conectada")
w.set_advice(mal)
w.handleNewSignals()
espera(w)
check(w.advice is not mal and w.advice.task == "regression" and w.Warning.note.is_shown(),
      "si es de otros datos, se avisa y se calcula")
w.what = "trio"
w.measure_now()
w.halt()
check(w.task is None and w.evaluation is None, "parar")
w.set_data(datos.transform(type(datos.domain)(datos.domain.attributes)))
w.handleNewSignals()
espera(w)
check(w.Error.failure.is_shown() and not w.run_button.isEnabled(), "sin objetivo: %s" % mensajes(w))
cierra(w)
fin()
