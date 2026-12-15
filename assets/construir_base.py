# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Construye la base de conocimiento de fábrica con el catálogo aprobado.

    python assets/construir_base.py descargar | comprobar | medir

Cada paso se puede parar y repetir: sigue por donde iba. Los datos se quedan en
``~/Library/Caches/orange_gualbe_green`` (o en ``GREEN_TRABAJO``), nunca en el repo.
"""
import json
import os
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
sys.path.insert(0, REPO)
from orangecontrib.orange_gualbe_green import api  # noqa: E402
from orangecontrib.orange_gualbe_green.core.dataset import target  # noqa: E402

TRABAJO = os.environ.get("GREEN_TRABAJO") or os.path.expanduser(
    "~/Library/Caches/orange_gualbe_green")
INFORME = os.path.join(TRABAJO, "comprobacion.json")
BASE = os.path.join(TRABAJO, "fabrica.greenkb")
MAX_MB = 250


def catalogo():
    """``[(fuente, ficha)]`` de los conjuntos aprobados, con su familia."""
    with open(os.path.join(REPO, "doc", "catalogo-propuesto.json"), encoding="utf-8") as f:
        aprobados = json.load(f)
    fuentes = api.online_sources(TRABAJO)
    fichas = {(k, e.id): e for k, s in fuentes.items() for e in s.entries()}
    return [(fuentes[d["source"]], replace(fichas[d["source"], d["id"]], family=d["family"]))
            for d in aprobados]


def descargar():
    pares = catalogo()
    errores, hechos, t0 = [], 0, time.time()

    def uno(par):
        fuente, e = par
        try:
            fuente.download(e, MAX_MB)
            return None
        except Exception as x:  # pylint: disable=broad-except
            return e.key, e.name, "%s: %s" % (type(x).__name__, x)

    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(uno, pares):
            hechos += 1
            if r:
                errores.append(r)
                print("ERROR", *r, flush=True)
            if hechos % 50 == 0:
                print(hechos, "de", len(pares), round(time.time() - t0), "s", flush=True)
    print("fin: %d bien, %d con error, %d s" % (len(pares) - len(errores), len(errores),
                                                time.time() - t0))


def _mirar(i):
    """Lo que las fichas no dicen, con los datos delante."""
    fuente, e = catalogo()[i]
    out = {"key": e.key, "name": e.name, "task": e.task, "family": e.family}
    try:
        tabla = fuente.load(e, MAX_MB)
        y = target(tabla)
        out.update(rows=len(tabla), columns=len(tabla.domain.attributes), listed_rows=e.rows,
                   listed_columns=e.columns, levels=int(len(np.unique(y[~np.isnan(y)]))),
                   dropped=int(tabla.attributes.get("dropped_columns", 0)),
                   target=tabla.domain.class_var.name)
        listo = api.prepare(tabla, 50_000, 5)
        m = api.extract(listo.table)
        out.update(used=len(listo.table), notes=listo.notes, fingerprint=api.fingerprint(listo.table),
                   sketch=api.sketch(listo.table), features=m.values, seconds=m.seconds,
                   max_levels=max((len(a.values) for a in tabla.domain.attributes
                                   if a.is_discrete), default=0))
    except Exception as x:  # pylint: disable=broad-except
        out["error"] = "%s: %s" % (type(x).__name__, x)
    return out


def comprobar():
    from concurrent.futures import ProcessPoolExecutor
    n = len(catalogo())
    with ProcessPoolExecutor(6) as pool:
        filas = list(pool.map(_mirar, range(n)))
    with open(INFORME, "w", encoding="utf-8") as f:
        json.dump(filas, f, ensure_ascii=False)
    print(len(filas), "mirados;", sum("error" in r for r in filas), "con error")


def medir():
    with open(os.path.join(AQUI, "descartes_contenido.json"), encoding="utf-8") as f:
        fuera = set(json.load(f))
    pares = [(s, e) for s, e in catalogo() if e.key not in fuera]
    # los grandes primero: así no queda al final un solo ajuste largo
    pares.sort(key=lambda p: -(min(p[1].rows, 50_000) * p[1].columns))
    base = (api.KnowledgeBase.open(BASE) if os.path.exists(BASE) else api.KnowledgeBase.create(
        BASE, "Factory knowledge base", "Catalogue of 2026-12-15"))
    t0, cuenta = time.time(), Counter()

    def aviso(e):
        if e.kind == "dataset_error":
            print("CONJUNTO", e.dataset, e.message, flush=True)
        if e.kind == "result":
            cuenta[e.result["status"]] += 1
            if e.result["status"] not in ("ok", "refused"):
                print(round(time.time() - t0), e.dataset[:40], e.algorithm, e.result["status"],
                      e.result.get("cause"), str(e.result.get("message", ""))[:160], flush=True)
            if e.done % 200 == 0:
                print(round(time.time() - t0), "s", e.done, dict(cuenta), flush=True)

    n = api.run(base, [api.item(s, e, max_mb=MAX_MB) for s, e in pares], on_event=aviso)
    print("fin:", n, "medidas", round(time.time() - t0), "s", dict(cuenta))
    print(base.summary())


if __name__ == "__main__":
    {"descargar": descargar, "comprobar": comprobar, "medir": medir}[sys.argv[1]]()
