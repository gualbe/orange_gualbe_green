# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""La base y el modelo que van con el add-on: completos, coherentes y de solo lectura."""
import hashlib
import json
import os

import numpy as np
from Orange.data import Table

from _util import carpeta, check, fin, lanza
from orangecontrib.orange_gualbe_green import api
from orangecontrib.orange_gualbe_green.core import store as st
from orangecontrib.orange_gualbe_green.core.recommender import DEFAULT_LANDMARKS


def huella():
    out = {}
    for d, _, ficheros in os.walk(st._FACTORY_DIR):
        for f in ficheros:
            with open(os.path.join(d, f), "rb") as g:
                out[os.path.relpath(os.path.join(d, f), st._FACTORY_DIR)] = \
                    hashlib.sha256(g.read()).hexdigest()
    return out


antes = huella()
check(set(antes) == {"knowledge.greenkb", "model/about.json", "model/v0001/model.json",
                     "model/v0001/arrays.npz"}, "ni falta ni sobra nada: %s" % sorted(antes))
peso = sum(os.path.getsize(os.path.join(st._FACTORY_DIR, f)) for f in antes) / 1e6
check(peso < 12, "ocupa poco: %.1f MB" % peso)

s = api.Store(carpeta())
check(s.active() == api.ModelRef("factory", 1), "sin elegir nada se usa el de fábrica")
check([a["id"] for a in s.models()] == ["factory"] and s.models()[0]["factory"], "en la lista")

# la base
(clave, resumen), = s.knowledge_bases()
check(clave == "factory" and resumen["factory"], "la base está en la lista")
check(resumen["datasets"] == {"classification": 262, "regression": 125}, "387 conjuntos")
check(resumen["doubtful_timings"] == 0, "ningún tiempo contaminado")
with s.open_knowledge("factory") as base:
    datos = {t: api.training_data([base], t) for t in DEFAULT_LANDMARKS}
    fichas = base.datasets()
    check(all(d["info"]["source"] in ("openml", "pmlb", "uci") and d["info"]["page"]
              for d in fichas), "cada conjunto dice de dónde sale")
    texto = json.dumps([[d["info"], d["notes"], d["name"]] for d in fichas]) + json.dumps(
        [r["message"] for r in base.runs()])
    check(not any(x in texto for x in ("/Users/", "/home/", "C:\\")), "sin rutas de nadie")
    lanza(Exception, lambda: base.set("name", "x"), "no se puede escribir en ella")

# el modelo
rec = s.load_model("factory")
for tarea, m in rec.tasks.items():
    d = datos[tarea]
    check(m.data.algorithms == d.algorithms and m.data.names == d.names
          and np.allclose(m.data.features, d.features, equal_nan=True),
          "%s: el modelo sale de la base que lo acompaña" % tarea)
    v = rec.validation[tarea]
    check(v["repeats"] >= 5 and v["top3"] < v["fixed3"] and v["top1"] < v["random1"] / 2,
          "%s: validado, y el trío no es peor que los fijos" % tarea)
for nombre in ("heart_disease", "housing"):
    r = api.recommend(Table(nombre), rec)
    check(len(r.portfolio) == 3 and all(c.seconds > 0 for c in r.candidates),
          "%s: %s" % (nombre, ", ".join(r.portfolio)))

# de solo lectura, pero se puede copiar y ampliar
lanza(st.StoreError, lambda: s.rename("factory", "x"), "el modelo no se renombra")
lanza(st.StoreError, lambda: s.save_model(rec, model="factory"), "ni admite versiones")
lanza(st.StoreError, lambda: s.delete_knowledge("factory"), "la base no se borra")
nueva, copia = s.copy_knowledge("factory", "Mi copia")
with copia:
    copia.remove_datasets([copia.datasets()[0]["id"]])
    check(sum(copia.summary()["datasets"].values()) == 386, "la copia se puede cambiar")
ref = s.save_model(rec, name="Copia")
check(s.active().model == "factory" and s.load_model(ref.model).tasks.keys() == rec.tasks.keys(),
      "el modelo se puede guardar aparte")
check(huella() == antes, "usarlos no los cambia")
fin()
