# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Experimentos en subprocesos: resultados, límites, fallos con su causa y reanudación."""
from _util import carpeta, check, fin, lanza, tabla

import os
import threading
import time

import numpy as np

from orangecontrib.orange_gualbe_green.core import experiments as ex
from orangecontrib.orange_gualbe_green.core.cancel import Cancelled
from orangecontrib.orange_gualbe_green.core.knowledge import KnowledgeBase


def base(nombre):
    return KnowledgeBase.create(os.path.join(carpeta(), nombre + ".greenkb"), nombre)


item = lambda t, f="": ex.Item(t.name, lambda: t, f, {"source": "test"})

if __name__ == "__main__":
    y = np.r_[np.zeros(90), np.ones(10)]
    f = ex.make_folds(y, "classification", 5, 2, 0)
    check(all((f[0][y == 1] == k).sum() == 2 for k in range(5)), "pliegues estratificados")
    check((f[0] != f[1]).any(), "cada repetición reparte distinto")

    # lo normal, en las dos tareas
    b = base("normal")
    vistos = []
    rapidos = ("majority", "logistic", "tree", "mean", "ridge", "xgboost")
    conf = ex.Config(workers=4)
    tablas = [tabla(300, "c"), tabla(1200, "r", 1)]
    n = ex.run(b, map(item, tablas), conf, rapidos, vistos.append)
    runs = b.runs()
    check(n == 8 and all(r["status"] == "ok" for r in runs), "mide lo pedido (%d)" % n)
    check({r["folds_done"] for r in runs} == {15, 10}, "repeticiones según las filas")
    check(all(r["fit_cpu"] >= 0 and r["speed"] > 0 and r["memory_mb"] >= 0 for r in runs),
          "guarda CPU, velocidad y memoria")
    arbol = next(r for r in runs if r["algorithm"] == "tree" and "mcc" in r["quality"])
    check(set(arbol["quality"]) == {"mcc", "accuracy", "balanced_accuracy", "auc"}
          and len(arbol["fold_quality"]["mcc"]) == 15, "guarda las métricas por pliegue")
    check([e.kind for e in vistos].count("dataset") == 2 and vistos[-1].done == 8, "avisa")
    check(ex.run(b, map(item, tablas), conf, rapidos) == 0, "repetir no vuelve a medir")
    check(ex.run(b, map(item, tablas), conf, rapidos + ("naive_bayes",)) == 1, "solo lo nuevo")

    # fallos: cada uno con su causa y sin afectar a los demás
    b = base("fallos")
    t = tabla(12, "c", clases=2)
    ex.run(b, [item(t)], conf, ("knn", "tree"))
    r = {x["algorithm"]: x for x in b.runs()}
    check(r["knn"]["status"] == "error" and r["knn"]["cause"] == "ValueError"
          and "neighbors" in r["knn"]["message"] and r["tree"]["status"] == "ok",
          "un error guarda tipo y mensaje, y el resto sigue")

    errores = []
    ex.run(b, [ex.Item("roto", lambda: 1 / 0), item(tabla(40, "c", 5))], conf, ("tree",),
           lambda e: e.kind == "dataset_error" and errores.append(e))
    check(len(errores) == 1 and "ZeroDivisionError" in str(errores[0].message)
          and len(b.datasets()) == 2, "un conjunto que no se carga no para los demás")

    b = base("tiempo")
    lento = item(tabla(6000, "c", clases=8))
    corto = ex.Config(workers=2, time_limit=1.0)
    t0 = time.time()
    ex.run(b, [lento], corto, ("catboost", "tree"))
    r = {x["algorithm"]: x for x in b.runs()}
    check(r["catboost"]["status"] == "timeout" and r["tree"]["status"] == "ok"
          and time.time() - t0 < 25, "límite de tiempo (%s)" % r["catboost"]["cause"])
    check(ex.run(b, [lento], corto, ("catboost",)) == 0, "un fallo por tiempo no se repite")
    largo = ex.Config(workers=2, time_limit=120)
    check(ex.run(b, [lento], largo, ("catboost",)) == 1
          and b.runs()[-1]["status"] == "ok", "salvo con un límite mayor, y sustituye al fallo")
    check(len(b.runs()) == 2, "sin medidas duplicadas")

    if ex.psutil is not None:
        b = base("memoria")
        ex.run(b, [item(tabla(300, "c"))], ex.Config(workers=1, memory_limit_mb=60), ("tree",))
        check(b.runs()[0]["status"] == "memory", "límite de memoria")

        b = base("muerto")

        def matar(e):
            if e.kind == "started":
                for h in ex.psutil.Process().children():
                    h.kill()
        ex.run(b, [item(tabla(300, "c"))], ex.Config(workers=1), ("tree",), matar)
        check(b.runs()[0]["status"] == "crash", "un proceso muerto (%s)" % b.runs()[0]["cause"])

    b = base("limites")
    ex.run(b, [item(tabla(21000, "c", clases=2))], ex.Config(workers=2), ("svm_rbf",))
    check(b.runs()[0]["status"] == "refused" and "20000" in b.runs()[0]["message"],
          "los límites se aplican sin gastar nada")

    # cancelar
    b = base("cancelar")
    parar = threading.Event()
    threading.Timer(3, parar.set).start()
    t0 = time.time()
    lanza(Cancelled, lambda: ex.run(b, [item(tabla(20000, "c", s, 8)) for s in range(4)],
                                    ex.Config(workers=3), ("tree", "catboost", "random_forest"),
                                    should_stop=parar.is_set), "cancelar")
    check(time.time() - t0 < 8, "para enseguida (%.1f s)" % (time.time() - t0))
    if ex.psutil is not None:
        check(not ex.psutil.Process().children(), "no deja procesos")
    hechas = len(b.runs())
    check(all(r["status"] == "ok" for r in b.runs()), "lo medido antes se conserva (%d)" % hechas)

    # BLAS en otro hilo mientras se lanzan procesos: con fork se bloqueaba en macOS
    fuera = threading.Event()

    def blas():
        a = np.random.rand(700, 700)
        while not fuera.is_set():
            a @ a
    hilo = threading.Thread(target=blas, daemon=True)
    hilo.start()
    b = base("blas")
    fin_hilo = threading.Timer(90, lambda: (print("FAIL bloqueado con BLAS"), os._exit(1)))
    fin_hilo.daemon = True
    fin_hilo.start()
    ex.run(b, [item(tabla(60, "c", s)) for s in range(5)], ex.Config(workers=6),
           ("tree", "lda", "majority"))
    fin_hilo.cancel()
    fuera.set()
    check(len(b.runs()) == 15, "no se bloquea si otro hilo usa BLAS")
    fin()
