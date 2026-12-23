# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Recomendación: aprende, avisa de lo que no conoce y se valida sin fugas."""
from _util import carpeta, check, fin, lanza, tabla
from _datos import llenar

import os
from dataclasses import replace

import numpy as np

from orangecontrib.orange_gualbe_green import api
from orangecontrib.orange_gualbe_green.core.recommender import Candidate, ModelError, TaskModel, rank
from orangecontrib.orange_gualbe_green.core.validation import (family_folds, fit,
                                                                fixed_portfolio, validate)

b = llenar(api.KnowledgeBase.create(os.path.join(carpeta(), "a.greenkb"), "a"), 120)
datos = api.training_data([b], "classification")
check(datos.features.shape[0] == 120 and not any(k.startswith("mark_") for k in datos.feature_keys),
      "datos de entrenamiento")
j = datos.algorithms.index("catboost")
check(datos.failed[:, j].any() and np.isnan(datos.quality["mcc"][datos.failed[:, j], j]).all(),
      "un fallo no es un 0")
check(api.training_data([b, b], "classification").features.shape[0] == 120,
      "un conjunto repetido entra una vez")
lanza(ModelError, lambda: api.training_data([b], "regression"), "sin datos de la otra tarea")

m = TaskModel(datos, n_trees=100)
claves = list(datos.feature_keys)
x = np.full(len(claves), .5)
x[claves.index("log_rows")], x[claves.index("log_encoded")] = 3, 1
lineal, arbol = x.copy(), x.copy()
lineal[claves.index("info_max")], arbol[claves.index("info_max")] = .9, .1
a, z = m.recommend(lineal), m.recommend(arbol)
check(a.candidates[0].algorithm in ("logistic", "lda")
      and z.candidates[0].algorithm in ("random_forest", "hist_gb", "catboost"), "aprende qué gana")
c = a.candidates[0]
check(c.loss_low <= c.loss <= c.loss_high and c.support > 3, "con intervalo y respaldo")
check(len(a.portfolio) == 3 and {"logistic", "lda"} & set(a.portfolio)
      and {"random_forest", "hist_gb", "catboost"} & set(a.portfolio),
      "los tres elegidos se complementan: %s" % a.portfolio)
grande = arbol.copy()
grande[claves.index("log_rows")] = 4.8
riesgo = {c.algorithm: c.failure_risk for c in m.recommend(grande).candidates}
check(riesgo["catboost"] > .5 > .1 > riesgo["hist_gb"], "riesgo de fallo")
t = {c.algorithm: c.seconds for c in m.recommend(grande).candidates}
real = 10 ** 4.8 * 1e-5
check(.5 < t["logistic"] / real < 2 and t["hist_gb"] > 5 * t["logistic"], "tiempos previstos")
check(m.recommend(arbol, time_weight=1).candidates[0].algorithm in ("logistic", "lda"),
      "solo el tiempo")
check("hist_gb" not in [c.algorithm for c in m.recommend(arbol, exclude=["hist_gb"]).candidates],
      "excluir")
check(sum(s[2] for s in a.similar) <= 1.0001 and a.similar[0][2] >= a.similar[-1][2], "parecidos")
check(not a.unusual, "un conjunto normal no se marca")
raro = m.recommend(x * 40)
check(raro.unusual and raro.outside and raro.novelty == 1, "avisa si no se parece a nada")
hueco = lineal.copy()
hueco[3] = np.nan
check(m.recommend(hueco).candidates, "admite una meta-característica que falta")
lanza(ModelError, lambda: m.recommend(x, metric="auc") if np.isnan(
    datos.quality["auc"]).all() and not m.recommend(x, metric="auc").candidates
    else m.recommend(x, metric="zzz"), "métrica sin datos")

r = [Candidate("a", 0, 0, 0, 0, 10, .00, 1), Candidate("b", 0, 0, 0, 0, 1, .05, 1),
     Candidate("c", 0, 0, 0, 0, 20, .06, 1)]
rank(r)
check([c.algorithm for c in r] == ["a", "b", "c"] and [c.pareto for c in r] == [True, True, False],
      "orden y frontera de Pareto")

# validación
f = family_folds(datos.families, 10)
check(all(len({f[i] for i in range(120) if datos.families[i] == g}) == 1
          for g in set(datos.families)), "una familia nunca se reparte")
v, detalle = validate(datos, folds=5, n_trees=100)
check(v.top1 < v.fixed1 < v.random1 and v.top3 <= v.top1 and v.gain1_low > 0
      and v.verdict == "better", "mejora la referencia y se dice: %.3f < %.3f" % (v.top1, v.fixed1))
check(v.failure_auc > .9 and v.time_error < 1.5 and .5 < v.coverage <= 1, "fallos, tiempo, intervalo")

# al primero solo se le pide más margen que al trío para dar su mejora por clara
caso = lambda uno, tres: replace(v, gain1=.005, gain1_low=uno, gain3=.003, gain3_low=tres).verdict
check([caso(.001, .001), caso(-.001, .001), caso(.001, -.001), caso(.004, -.001),
       caso(-.001, -.001)] == ["better", "better", "unclear", "better", "unclear"],
      "el primero solo necesita más margen")

# varias particiones: medias, y un intervalo que no se estrecha por repetir
v3, detalle = validate(datos, folds=5, n_trees=60, repeats=3)
sueltas = [validate(datos, folds=5, n_trees=60, seed=i)[0] for i in range(3)]
check(v3.repeats == 3 and np.isclose(v3.top1, np.mean([x.top1 for x in sueltas]))
      and v3.gain1_high - v3.gain1_low > .5 * (v.gain1_high - v.gain1_low),
      "validación repetida")

# la referencia fija no paga por un algoritmo que los límites no dejaron probar: usa el siguiente
limitada = datos.subset(range(120))
fijo = list(datos.algorithms).index(v.fixed_name)
limitada.quality = {m: q.copy() for m, q in datos.quality.items()}
limitada.quality["mcc"][:30, fijo] = np.nan
limitada.failed = datos.failed.copy()
limitada.failed[:30, fijo] = False
_, d = validate(limitada, folds=5, n_trees=60)
q = limitada.quality["mcc"][:30]
perdidas = np.nanmax(q, 1, keepdims=True) - q
print("     fijo", d["fixed1"][:30].mean(), "peor", np.nanmax(perdidas, 1).mean(),
      "al azar", np.nanmean(perdidas))
check(d["fixed1"][:30].mean() < np.nanmean(perdidas),
      "la referencia fija juega con las mismas reglas")
puede = np.arange(4) != 0
pago = np.array([[0, .1, .3, .2], [0, .2, .3, .1]])
check(list(fixed_portfolio(pago)[:1]) == [0] and 0 not in fixed_portfolio(pago, allowed=puede)
      and list(fixed_portfolio(pago, allowed=np.arange(4) == 2)) == [2, 2, 2],
      "los fijos, solo entre lo que se pudo probar")

# sin relación entre meta-características y resultados, no puede presumir de mejorar
azar = datos.subset(range(120))
azar.features = np.random.RandomState(5).uniform(size=azar.features.shape)
v, _ = validate(azar, folds=5, n_trees=100)
check(v.verdict != "better", "con ruido no dice que mejora (%s)" % v.verdict)
check(fit(azar, n_trees=60).params["prior"] > fit(datos, n_trees=60).params["prior"]
      and v.top1 < v.fixed1 + .02, "y se acerca a «siempre lo mismo»: %.3f y %.3f" % (
          v.top1, v.fixed1))

# fuga: la familia es la única pista
rng = np.random.RandomState(0)
fuga = datos.subset(range(120))
fuga.features = np.repeat(rng.uniform(size=(60, fuga.features.shape[1])), 2, 0) \
    + rng.normal(0, 1e-3, fuga.features.shape)
q = np.repeat(rng.uniform(size=(60, len(datos.algorithms))), 2, 0)
fuga.quality = {"mcc": q}
fuga.failed = np.zeros_like(fuga.failed)
con, _ = validate(fuga, folds=10, n_trees=60)
fuga.families = list(map(str, range(120)))
sin, _ = validate(fuga, folds=10, n_trees=60)
check(sin.top1 < .6 * con.top1, "las familias evitan la fuga: %.2f, y sin ellas %.2f"
      % (con.top1, sin.top1))
pocos = datos.subset(range(10))
lanza(ModelError, lambda: TaskModel(pocos), "pocos conjuntos")

# de principio a fin con una tabla
rec = api.train([b], validate_with=0, n_trees=50)
consejo = api.recommend(tabla(500, "c"), rec)
check(consejo.candidates and consejo.candidates[0].seconds > 0, "recomendar para una tabla")
grande = api.recommend(tabla(500, "c"), rec, speed=2.0)
check(np.isclose(grande.candidates[0].seconds * 2, consejo.candidates[0].seconds),
      "el tiempo depende de la velocidad del ordenador")
lanza(ModelError, lambda: api.recommend(tabla(500, "r"), rec), "tarea sin modelo")
b.close()
fin()
