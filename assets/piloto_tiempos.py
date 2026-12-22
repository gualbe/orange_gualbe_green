# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Piloto: ¿cuántos tiempos se pueden medir a la vez sin que se estorben?

    python assets/piloto_tiempos.py medir [procesos ...] | resumen

Mide las mismas parejas de una en una (dos veces, para conocer el ruido) y con varios
procesos a la vez. Mientras quedan parejas por medir, los huecos se llenan con relleno, así
que la ocupación es la que se dice hasta el final.
"""
import json
import os
import sys
import time
from collections import defaultdict

import numpy as np

from construir_base import MAX_MB, TRABAJO, api, catalogo
from orangecontrib.orange_gualbe_green.core.cancel import Cancelled
from orangecontrib.orange_gualbe_green.core.experiments import time_pairs

SALIDA = os.path.join(TRABAJO, "piloto.json")
PAREJAS = {
    "pmlb:heart_disease_cleveland": ("logistic", "random_forest", "catboost"),
    "openml:31": ("svm_rbf", "xgboost", "naive_bayes"),
    "openml:1489": ("knn", "mlp", "hist_gb"),
    "openml:1590": ("logistic", "lda", "hist_gb"),
    "openml:23512": ("random_forest", "knn", "xgboost"),
    "openml:300": ("lda", "extra_trees", "svm_rbf"),
    "openml:40996": ("naive_bayes", "tree", "knn"),
    "pmlb:560_bodyfat": ("elastic_net", "svr_rbf", "extra_trees"),
    "openml:44957": ("catboost", "knn", "mlp"),
    "openml:44977": ("random_forest", "hist_gb", "ridge"),
    "openml:44963": ("extra_trees", "xgboost", "tree"),
    "openml:46300": ("ridge", "hist_gb", "catboost"),
}


def medir(tandas):
    fichas = {e.key: (s, e) for s, e in catalogo()}
    tablas = {k: api.prepare(fichas[k][0].load(fichas[k][1], MAX_MB), 50_000, 5).table
              for k in PAREJAS}
    todo = json.load(open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else []
    faltan_siempre = {(k, a) for k, v in PAREJAS.items() for a in v}
    for numero, procesos in enumerate(tandas):
        rs, vistos, t0 = np.random.RandomState(len(todo)), {}, time.time()
        ocupado = [0.0]

        def items():
            while True:
                for k in rs.permutation(list(PAREJAS)):
                    yield api.Item(str(k), lambda k=str(k): tablas[k])

        def resultado(nombre, clave, r):
            ocupado[0] += r.get("fit_cpu", 0) * r.get("repeats", 1)
            vistos.setdefault((nombre, clave), r)

        try:
            time_pairs(items(), PAREJAS, api.Config(idle_wait=600), procesos,
                       resultado, lambda: faltan_siempre <= set(vistos))
        except Cancelled:
            pass
        todo.append({"procesos": procesos, "segundos": time.time() - t0, "cpu": ocupado[0],
                     "medidas": [dict(r, par="%s/%s" % p) for p, r in vistos.items()]})
        with open(SALIDA, "w", encoding="utf-8") as f:
            json.dump(todo, f)
        print("tanda", numero, "con", procesos, "procesos:", round(time.time() - t0), "s",
              flush=True)


def resumen():
    with open(SALIDA, encoding="utf-8") as f:
        todo = json.load(f)
    cpu = lambda r: r["fit_cpu"] + r["predict_cpu"]
    solo = defaultdict(list)
    for t in todo:
        if t["procesos"] == 1:
            for r in t["medidas"]:
                solo[r["par"]].append(r)
    base = {k: np.exp(np.mean([np.log(cpu(r)) for r in v])) for k, v in solo.items()}
    corr = {k: np.exp(np.mean([np.log(cpu(r) * r["speed"]) for r in v])) for k, v in solo.items()}
    mem = {k: np.mean([r["memory_mb"] for r in v]) for k, v in solo.items()}
    print("solo: ruido entre tandas %.1f %% típico, %.1f %% máximo" % tuple(
        100 * f([abs(np.log(cpu(v[0]) / cpu(v[-1]))) for v in solo.values()])
        for f in (np.median, np.max)))
    for t in todo:
        r = {m["par"]: m for m in t["medidas"]}
        sin = np.array([np.log(cpu(r[k]) / base[k]) for k in base])
        con = np.array([np.log(cpu(r[k]) * r[k]["speed"] / corr[k]) for k in base])
        print("\n%2d procesos, %4.0f s | velocidad %.3f | carga ajena %.1f" % (
            t["procesos"], t["segundos"], np.median([m["speed"] for m in r.values()]),
            np.median([m["load"] for m in r.values()])))
        for nombre, e in (("sin corregir", sin), ("corregido", con)):
            print("   %-12s sesgo %+5.1f %% | error típico %4.1f %% | p90 %4.1f %% | máx %4.1f %%"
                  % (nombre, 100 * np.median(e), 100 * np.median(abs(e)),
                     100 * np.quantile(abs(e), .9), 100 * abs(e).max()))
        larga = np.array([base[k] for k in base])
        print("   sesgo por duración:", ", ".join("%s %+.1f %%" % (n, 100 * np.median(sin[m]))
              for n, m in (("<0,1 s", larga < .1), ("0,1-2 s", (larga >= .1) & (larga < 2)),
                           (">2 s", larga >= 2)) if m.any()))
        print("   memoria: error típico %.1f MB" % np.median(
            [abs(r[k]["memory_mb"] - mem[k]) for k in base]))
        peor = sorted(zip(sin, base), key=lambda p: -abs(p[0]))[:5]
        print("   peores:", ", ".join("%s %+.0f %% (%.2f s)" % (k.split(":")[1], 100 * e, base[k])
                                      for e, k in peor))


if __name__ == "__main__":
    if sys.argv[1] == "medir":
        medir([int(n) for n in sys.argv[2:]] or [1, 2, 4, 8, 11, 1])
    resumen()
