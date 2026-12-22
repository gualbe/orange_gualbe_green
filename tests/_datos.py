# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Bases de conocimiento inventadas, sin medir nada, para probar el recomendador."""
import numpy as np

from orangecontrib.orange_gualbe_green.core.algorithms import Profile
from orangecontrib.orange_gualbe_green.core.metafeatures import MetaFeatures, feature_keys


def llenar(base, n=60, tarea="classification", semilla=0, por_familia=2):
    """En cada conjunto, ``mark_linear`` / ``info_max`` deciden qué gana: los lineales o los
    árboles. CatBoost falla con más de 10.000 filas."""
    rng = np.random.RandomState(semilla)
    claves = feature_keys(tarea)
    m = "mcc" if tarea == "classification" else "r2"
    lineal, otro = ("logistic", "lda") if m == "mcc" else ("ridge", "elastic_net")
    env = base.environment_id()
    for i in range(n):
        v = dict(zip(claves, rng.uniform(size=len(claves))))
        v["log_rows"], v["log_encoded"] = rng.uniform(2, 5), rng.uniform(.5, 2)
        lin = v["info_max"] > .5
        filas = int(10 ** v["log_rows"])
        d = base.add_dataset(
            "conjunto %d" % i, "familia-%d" % (i // por_familia), tarea, "%064x" % (i + 1000 * semilla),
            {"columns": 3, "shapes": [[0, 0.0, float(i)]], "target": [1, 0.0, .5]},
            MetaFeatures(tarea, v), Profile(filas, 3, int(10 ** v["log_encoded"]), 2), filas)
        q = {lineal: .9 if lin else .5, otro: .88 if lin else .52, "random_forest": .6 if lin else .9,
             "hist_gb": .62 if lin else .91, "catboost": .61 if lin else .92}
        for a, valor in q.items():
            falla = a == "catboost" and filas > 10_000
            valor = float(np.clip(valor + rng.normal(0, .01), -1, 1))
            base.add_run(d, a, 1, "p", {
                "status": "timeout" if falla else "ok", "cause": "limit" if falla else "",
                "quality": {} if falla else {m: valor}, "folds_done": 5}, env, 600, 8000)
            base.add_timing(d, a, 1, "p", {
                "status": "timeout" if falla else "ok", "cause": "limit" if falla else "",
                "fit_cpu": filas * 1e-5 * (1 if a in (lineal, otro) else 20), "predict_cpu": 1e-4,
                "speed": 1.0, "memory_mb": 10.0, "load": .1, "repeats": 3}, env, 600, 8000)
    return base
