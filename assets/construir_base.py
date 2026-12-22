# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Construye la base de conocimiento de fábrica con el catálogo aprobado.

    python assets/construir_base.py descargar | comprobar | todo | modelo | paquete | estado

``todo`` encadena tiempos, comprobación de tiempos, calidad y modelo (véase ``PASOS``). Se
puede parar cuando sea, también apagando el ordenador, y repetir: sigue por donde iba. Mide los
tiempos con el ordenador para él solo. Los datos se quedan en
``~/Library/Caches/orange_gualbe_green`` (o en ``GREEN_TRABAJO``). Al repo solo pasan, con
``paquete``, la base terminada y el modelo, que van con el add-on.
"""
import json
import os
import shutil
import sqlite3
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import replace
from multiprocessing import get_context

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
REPETIDAS = os.path.join(TRABAJO, "muestra.json")
ESTADO = os.path.join(TRABAJO, "estado.json")
MODELO = os.path.join(TRABAJO, "modelo")
FABRICA = os.path.join(REPO, "orangecontrib", "orange_gualbe_green", "factory")
MAX_MB, MUESTRA, SEMILLAS = 250, 50, 5
CONF = api.Config(time_workers=2, idle_wait=1800)      # véase piloto_tiempos.py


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


def _pares():
    with open(os.path.join(AQUI, "descartes_contenido.json"), encoding="utf-8") as f:
        fuera = set(json.load(f))
    return [(s, e) for s, e in catalogo() if e.key not in fuera]


def _items(pares):
    return [api.item(s, e, max_mb=MAX_MB) for s, e in pares]


def _base():
    return (api.KnowledgeBase.open(BASE) if os.path.exists(BASE) else api.KnowledgeBase.create(
        BASE, "Factory knowledge base", "Catalogue of 2026-12-15, measured from 2026-12-22"))


def _avisos():
    t0, cuenta, sucias = time.time(), Counter(), [0]

    def aviso(e):
        if e.kind == "dataset_error":
            print("CONJUNTO", e.dataset, e.message, flush=True)
        elif e.kind == "waiting":
            print(round(time.time() - t0), "s: espero, carga ajena", e.message, flush=True)
        elif e.kind == "result":
            r = e.result
            cuenta[r["status"]] += 1
            if not r.get("clean", True):
                sucias[0] += 1
                print("DUDOSA %s %s carga %.1f velocidad %.2f" % (
                    e.dataset[:40], e.algorithm, r.get("load") or 0, r.get("speed") or 0),
                    flush=True)
            if r["status"] not in ("ok", "refused", "timeout"):
                print(e.dataset[:40], e.algorithm, r["status"], r.get("cause"),
                      str(r.get("message", ""))[:160], flush=True)
            if e.done % 200 == 0:
                print(round(time.time() - t0), "s", e.phase, e.done, dict(cuenta), "dudosas",
                      sucias[0], flush=True)
    return aviso


def tiempos():
    """Tiempos y memoria. En orden al azar: los grandes no coinciden todos a la vez."""
    pares = _pares()
    orden = np.random.RandomState(0).permutation(len(pares))
    with _base() as base:
        print(api.run(base, _items([pares[i] for i in orden]), CONF, on_event=_avisos(),
                      phases=("time",)), "tiempos")


def muestra():
    """Vuelve a medir parejas al azar: ¿salen los mismos tiempos?"""
    from orangecontrib.orange_gualbe_green.core.experiments import time_pairs
    with _base() as base:
        claves = {d["id"]: "%s:%s" % (d["info"]["source"], d["info"]["id"])
                  for d in base.datasets()}
        antes = {(claves[t["dataset"]], t["algorithm"]): t for t in base.timings()
                 if t["status"] == "ok"}
    todas = sorted(antes)
    elegidas = [todas[i] for i in np.random.RandomState(1).permutation(len(todas))[:MUESTRA]]
    hechas = []
    if os.path.exists(REPETIDAS):
        with open(REPETIDAS, encoding="utf-8") as f:
            hechas = json.load(f)
    vistas = {(r["key"], r["algorithm"]) for r in hechas}
    faltan = {}
    for k, a in elegidas:
        if (k, a) not in vistas:
            faltan.setdefault(k, []).append(a)

    def resultado(clave, algoritmo, r):
        t = antes[clave, algoritmo]
        hechas.append({"key": clave, "algorithm": algoritmo, "before": t, "after": r})
        with open(REPETIDAS, "w", encoding="utf-8") as f:
            json.dump(hechas, f)

    fichas = {e.key: (s, e) for s, e in _pares()}
    items = [api.Item(k, lambda k=k: fichas[k][0].load(fichas[k][1], MAX_MB)) for k in faltan]
    time_pairs(items, faltan, CONF, CONF.time_workers, resultado)
    cpu = lambda t: t["fit_cpu"] + t["predict_cpu"]
    d = np.array([np.log(cpu(r["after"]) / cpu(r["before"])) for r in hechas
                  if r["after"]["status"] == "ok"])
    print("muestra: %d parejas, sesgo %+.1f %%, diferencia típica %.1f %%, p90 %.1f %%, máxima "
          "%.1f %%" % (len(d), 100 * np.median(d), 100 * np.median(abs(d)),
                       100 * np.quantile(abs(d), .9), 100 * abs(d).max()))


def calidad():
    """Validación cruzada con todos los núcleos. Los grandes primero: así no queda al final
    un solo ajuste largo."""
    pares = sorted(_pares(), key=lambda p: -(min(p[1].rows, 50_000) * p[1].columns))
    with _base() as base:
        print(api.run(base, _items(pares), CONF, on_event=_avisos(), phases=("quality",)),
              "validaciones")
        print(json.dumps(base.summary(), ensure_ascii=False))


def _validar(tarea, marcas):
    with api.KnowledgeBase.open(BASE, read_only=True) as base:
        datos = api.training_data([base], tarea, marcas)
        return api.validate(datos, repeats=SEMILLAS)[0].as_dict()


def modelo():
    """Valida con y sin referencias baratas, con varias semillas, y entrena el modelo."""
    from orangecontrib.orange_gualbe_green.core.recommender import DEFAULT_LANDMARKS
    casos = [(t, m) for t in DEFAULT_LANDMARKS for m in (False, True)]
    with ProcessPoolExecutor(len(casos), get_context("spawn")) as pool:
        hechas = dict(zip(casos, pool.map(_validar, *zip(*casos))))
    for (tarea, marcas), v in hechas.items():
        print(tarea, "con" if marcas else "sin", "referencias:", " ".join(
            "%s=%.4f" % (k, v[k]) for k in (
                "top1", "fixed1", "top3", "fixed3", "random1", "gain1_low", "gain1_high",
                "gain3_low", "gain3_high", "time_saved_fixed1", "time_saved_fixed3")), flush=True)
    with _base() as base:
        final = api.train([base], validate_with=0)
    final.validation = {t: hechas[t, m] for t, m in DEFAULT_LANDMARKS.items()}
    with open(os.path.join(TRABAJO, "validacion.json"), "w", encoding="utf-8") as f:
        json.dump({"%s/%s" % (t, "con" if m else "sin"): v for (t, m), v in hechas.items()},
                  f, indent=1)
    shutil.rmtree(MODELO, ignore_errors=True)
    almacen = api.Store(MODELO)
    ref = almacen.save_model(final, name="Factory model")
    carpeta = os.path.join(almacen.models_dir, ref.model)
    print("modelo de %.2f MB" % (sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in
                                     os.walk(carpeta) for f in fs) / 1e6))


def paquete():
    """Copia el modelo y la base a ``factory/``, de donde los lee el add-on."""
    modelos = os.path.join(MODELO, "models")
    destino = os.path.join(FABRICA, "model")
    shutil.rmtree(destino, ignore_errors=True)
    os.makedirs(FABRICA, exist_ok=True)
    shutil.copytree(os.path.join(modelos, os.listdir(modelos)[0]), destino)
    base = os.path.join(FABRICA, "knowledge.greenkb")
    with api.KnowledgeBase.open(BASE, read_only=True) as origen:
        origen.export(base)
    with open(os.path.join(REPO, "doc", "catalogo-propuesto.json"), encoding="utf-8") as f:
        licencias = {"%s:%s" % (d["source"], d["id"]): d["licence"] for d in json.load(f)}
    db = sqlite3.connect(base)           # con cada conjunto va su licencia
    for i, info in db.execute("SELECT id, info FROM datasets").fetchall():
        info = json.loads(info)
        info["licence"] = licencias["%s:%s" % (info["source"], info["id"])] or ""
        db.execute("UPDATE datasets SET info = ? WHERE id = ?",
                   (json.dumps(info, ensure_ascii=False, sort_keys=True), i))
    db.commit()
    db.close()
    for d, carpetas, ficheros in os.walk(FABRICA):       # los temporales nacen privados
        os.chmod(d, 0o755)
        for f in ficheros:
            os.chmod(os.path.join(d, f), 0o644)
            print(os.path.relpath(os.path.join(d, f), REPO),
                  round(os.path.getsize(os.path.join(d, f)) / 1e6, 2), "MB")


PASOS = (("tiempos", tiempos), ("muestra", muestra), ("calidad", calidad), ("modelo", modelo))


def _estado():
    try:
        with open(ESTADO, encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return {}


def todo():
    for nombre, paso in PASOS:
        e = _estado()
        yo = e.setdefault(nombre, {"segundos": 0, "arranques": 0, "hecho": False})
        if yo["hecho"]:
            continue
        yo["arranques"] += 1
        previo, t0 = yo["segundos"], time.time()

        def guardar(hecho=False):
            yo.update(segundos=round(previo + time.time() - t0), hecho=hecho)
            with open(ESTADO + ".tmp", "w", encoding="utf-8") as f:
                json.dump(e, f, indent=1)
            os.replace(ESTADO + ".tmp", ESTADO)

        guardar()
        print("==", nombre, time.strftime("%d-%m-%Y %H:%M:%S"), flush=True)
        # el tiempo gastado se apunta cada minuto: si se apaga el ordenador, no se pierde
        parar = threading.Event()
        reloj = threading.Thread(target=lambda: [guardar() for _ in iter(
            lambda: parar.wait(60), True)], daemon=True)
        reloj.start()
        try:
            paso()
        finally:
            parar.set()
            reloj.join()
        guardar(True)
        print("==", nombre, "hecho en", yo["segundos"], "s", flush=True)
    print("== TODO HECHO", time.strftime("%d-%m-%Y %H:%M:%S"), flush=True)


def estado():
    print(json.dumps(_estado(), indent=1))
    if os.path.exists(BASE):
        with api.KnowledgeBase.open(BASE, read_only=False) as base:
            r = base.summary()
            print({k: r[k] for k in ("datasets", "timings", "doubtful_timings", "runs",
                                     "cpu_hours")})


if __name__ == "__main__":
    {"descargar": descargar, "comprobar": comprobar, "todo": todo, "estado": estado,
     "modelo": modelo, "paquete": paquete}[
        sys.argv[1]]()
