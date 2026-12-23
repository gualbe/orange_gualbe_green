# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lo que viaja entre los widgets y la evaluación verde, sin interfaz."""
from _util import carpeta, check, fin, lanza, tabla
from _datos import llenar

import json
import os
import socket

import numpy as np

from orangecontrib.orange_gualbe_green import api
from orangecontrib.orange_gualbe_green.core.recommender import ModelError


def prohibido(*_, **__):
    raise AssertionError("el test ha intentado usar la red")


socket.socket.connect = prohibido
s = api.Store()
fabrica = api.ModelInUse(s.load_model("factory"), "factory", "De fábrica", 1)
check(fabrica.label == "De fábrica · v1", "nombre del modelo en uso")

# - recomendación que se puede volver a ordenar -
datos = tabla(400)
a = api.Advice.of(datos, fabrica, 2.0)
r = a.recommend()
lento = api.Advice.of(datos, fabrica, 1.0)
check(np.allclose([2 * a.seconds()[k] for k in a.seconds()], list(lento.seconds().values())),
      "los segundos son los de este ordenador")
check(a.metrics[0] == "mcc" and len(a.metrics) > 1 and len(r.portfolio) == 3, "métricas y trío")
barato = a.recommend(time_weight=1.0)
orden = lambda x: [c.algorithm for c in x.candidates]
coste = lambda x: sum(a.seconds()[k] for k in x.portfolio)
check(orden(barato) != orden(r) and coste(barato) < coste(r),
      "con más peso al tiempo, el trío es más barato: %.3g < %.3g s" % (coste(barato), coste(r)))
check(orden(a.recommend()) == orden(r), "y volver al principio da lo mismo")
check(a.learner(r.portfolio[0]).name, "learner de Orange")
lanza(ModelError, lambda: api.Advice.of(tabla(100, "r"), api.ModelInUse(
    type("R", (), {"tasks": {"classification": 1}})(), "", "", 1)), "tarea sin modelo")

# - sitio entre los conocidos -
sitio = api.position(a.task_model, a.meta)
check(set(sitio) == set(a.task_model.data.feature_keys)
      and all(np.isnan(v) or 0 <= v <= 1 for v in sitio.values()), "percentiles")
puntos, aqui, parte = api.project(a.task_model, a.meta)
check(puntos.shape == (262, 2) and np.isfinite(aqui).all() and 0 < parte < 1, "mapa")
propio = a.task_model.data.features[7]
meta = type("M", (), {"vector": lambda self, keys: propio})()
check(np.allclose(api.project(a.task_model, meta)[1], puntos[7], atol=1e-6),
      "un conjunto de la base cae en su propio punto")

# - el listado recomendado no usa la red -
fuentes = api.online_sources(carpeta())
cur = api.Curated(fuentes)
fichas = cur.entries()
check(len(fichas) == 387 and {e.source for e in fichas} == {"openml", "pmlb", "uci"},
      "387 conjuntos recomendados")
check(all(e.rows and e.columns and e.task and e.family for e in fichas), "fichas completas")
check(not any(cur.is_downloaded(e) for e in fichas), "ninguno descargado")
check(all(f.cached_entries() is None for f in fuentes.values()),
      "sin listado guardado, None, y no se pide")

ficha = next(e for e in fichas if e.source == "openml")
pedido = []
fuentes["openml"].download = lambda *a: pedido.append(a) or a[0]
fuentes["openml"].load = lambda *a: "tabla"
avisa, para = (lambda *_: None), (lambda: False)
check(cur.download(ficha, 5, avisa, para) == ficha and cur.load(ficha, 5, avisa, para) == "tabla"
      and pedido[0] == (ficha, 5, avisa, para) and cur.load(ficha, should_stop=para) == "tabla",
      "la descarga la hace su fuente, con los mismos argumentos")

# - evaluación -
config = api.Config(idle_wait=1, folds=3, repeats=1)
pequeno = tabla(150)
previsto = api.Advice.of(pequeno, fabrica).seconds()
sucesos = []
e = api.evaluate(pequeno, ["naive_bayes", "tree"], config, previsto, on_event=sucesos.append)
nb, arbol, xgb = (e.measures[k] for k in ("naive_bayes", "tree", "xgboost"))
check([m.algorithm for m in e.chosen()] == [k for k in e.measures if k in ("naive_bayes", "tree")]
      and nb.status == "ok" and nb.measured and not xgb.measured, "solo se mide lo pedido")
check(e.fits == 3 and np.isclose(nb.cpu_seconds, 3 * nb.fit_seconds), "coste de toda la validación")
check(e.best().algorithm in ("naive_bayes", "tree") and e.best().quality["mcc"] ==
      max(nb.quality["mcc"], arbol.quality["mcc"]), "el mejor")
energia = api.EnergyModel(10, 200)
gasto, todo, sin = e.totals(energia)
check(0 < gasto < todo and sin == 0 and np.isclose(
    todo - gasto, sum(m.kwh(energia) for m in e.measures.values() if m.status == "predicted")),
    "lo gastado frente a probarlos todos")
doble = api.EnergyModel(20, 200, pue=1.0, memory_w_per_gb=0)
check(np.isclose(nb.kwh(doble), nb.cpu_seconds * 20 / 3.6e6), "energía de lo medido")
clave, base = s.create_knowledge("Prueba")
check(e.add_to(base) == (1, 2) and e.add_to(base) == (0, 0), "se añade a una base, una vez")
base.close()
check({x.kind for x in sucesos} >= {"started", "result"}, "avisa de lo que hace")
ruta = os.path.dirname(e.path)
e.close()
check(not os.path.exists(ruta), "no deja archivos")

# - un modelo ajeno con una validación inventada -
clave, base = s.create_knowledge("Inventada")
llenar(base)
modelo = api.train([base], validate_with=3)
ref = s.save_model(modelo, "Ajeno")
ruta = os.path.join(carpeta(), "x.greenmodel")
for nombre, cambio in (("texto por número", {"top1": "<b>0</b>"}), ("campo de más", {"otro": 1}),
                       ("algoritmo que no existe", {"fixed_name": "<img src=x>"}),
                       ("métrica que no existe", {"metric": "x"})):
    malo = {"classification": {**modelo.validation["classification"], **cambio}}
    texto, matrices = api.Recommender(modelo.tasks, malo, modelo.sources).to_bytes()
    check(api.Recommender.from_bytes(texto, matrices).validation == {},
          "validación rechazada: " + nombre)
texto, matrices = modelo.to_bytes()
otra = api.Recommender.from_bytes(texto, matrices)
check(otra.validation["classification"]["top1"] == modelo.validation["classification"]["top1"]
      and otra.sources == modelo.sources, "y la buena llega entera")
spec = json.loads(texto)
spec["sources"] = [{"name": "x", "datasets": "no", "families": {}}]
lanza(ModelError, lambda: api.Recommender.from_bytes(json.dumps(spec).encode(), matrices),
      "bases de origen no válidas")

# - un modelo ilegible no esconde los demás -
with open(os.path.join(s.models_dir, ref.model, "about.json"), "w", encoding="utf-8") as f:
    f.write("{")
fichas = {m["id"]: m for m in s.models()}
check("error" in fichas[ref.model] and fichas["factory"]["versions"]
      and s.active().model == "factory", "un modelo ilegible no esconde los demás")
base.close()
fin()
