# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Genera ``doc/catalogo-propuesto.md`` y ``.json`` a partir de ``seleccion_catalogo.txt``.

Solo consulta metadatos (fichas y cabeceras HTTP): no descarga ningún conjunto.

    python assets/generar_catalogo.py <carpeta de trabajo> [base.greenkb]

Con una base ya medida, ajusta de nuevo el modelo de tiempos (``tiempos_catalogo.json``).
"""
import json
import math
import os
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
sys.path.insert(0, REPO)
from orangecontrib.orange_gualbe_green import api  # noqa: E402
from orangecontrib.orange_gualbe_green.core.sources import SourceError  # noqa: E402

TAREA = {"c": "classification", "r": "regression"}
TITULO = {"classification": "Clasificación", "regression": "Regresión"}
TIEMPOS = os.path.join(AQUI, "tiempos_catalogo.json")
CONF = api.Config()
TRABAJADORES = 11
ARRANQUE = 1.5               # segundos de lanzar cada proceso, medidos
# Comprobado con los 155 conjuntos medidos: en los normales se gastaron 2,03 h y se preveían
# 2,18; en los 16 grandes, 5,52 y 3,26. El ajuste da el tiempo típico, no la media.
GRANDE, CORRECCION = 1_000_000, 1.7      # celdas, factor
APROVECHAMIENTO = .63        # de los núcleos, en la ejecución de 139 conjuntos
TRAMOS = ((0, 500, "150 a 499"), (500, 2000, "500 a 1.999"), (2000, 10_000, "2.000 a 9.999"),
          (10_000, 50_000, "10.000 a 49.999"), (50_000, 10 ** 9, "50.000 o más"))
DOMINIOS = {
    "medicina": "Medicina y salud", "biologia y quimica": "Biología y química",
    "finanzas y empresa": "Finanzas y empresa", "sociedad": "Sociedad, educación y deporte",
    "ingenieria e industria": "Ingeniería e industria",
    "informatica y seguridad": "Informática y seguridad", "informatica": "Informática y seguridad",
    "imagen": "Imagen", "texto, voz y sensores": "Texto, voz y sensores",
    "juegos y logica": "Juegos y lógica",
    "fisica, tierra y medio ambiente": "Física, Tierra y medio ambiente",
    "transporte": "Transporte", "sintetico o anonimo": "Sintéticos o anónimos"}
CONCURSOS = {"42742", "42570", "42571", "4134", "4135", "41162", "42563", "1111", "42343", "46932",
             "41540"}


def seleccion(fuentes):
    fichas = {(k, e.id): e for k, s in fuentes.items() for e in s.entries()}
    out = []
    with open(os.path.join(AQUI, "seleccion_catalogo.txt"), encoding="utf-8") as f:
        for linea in f:
            if linea.startswith("#") or not linea.strip():
                continue
            tarea, dominio, resto = (x.strip() for x in linea.split("|"))
            for palabra in resto.split():
                clave, familia = palabra.rsplit("=", 1)
                fuente = {"P:": "pmlb", "U:": "uci"}.get(clave[:2], "openml")
                clave = clave[2:] if fuente != "openml" else clave
                e = fichas[fuente, clave]
                assert e.task == TAREA[tarea], palabra
                out.append((dominio, replace(e, family=familia)))
    assert len({e.key for _, e in out}) == len(out), "hay conjuntos repetidos"
    return out


def completar(fuentes, par):
    dominio, e = par
    s = fuentes[e.source]
    e = s.details(e)
    if e.size is None and e.source == "openml":
        try:
            e = replace(e, size=s.http.size(e.extra["url"])[0])
        except SourceError:
            pass
    return dominio, e


def peso(e):
    """Bytes de la descarga y si son estimados (5 por celda, la media de los CSV)."""
    return (e.size, False) if e.size else (int(e.rows * (e.columns + 1) * 5), True)


# -- tiempos --------------------------------------------------------------------------

def base_tiempo(filas, columnas, clases):
    return np.array([1, math.log10(filas), math.log10(max(columnas, 1)),
                     math.log10(max(clases or 1, 1))])


def ajustar(ruta):
    """Ley de potencias por algoritmo, con los segundos del ordenador de referencia."""
    with api.KnowledgeBase.open(ruta) as b:
        conjuntos = {d["id"]: d for d in b.datasets()}
        grupos = defaultdict(list)
        for r in b.runs():
            d = conjuntos[r["dataset"]]
            if r["status"] == "timeout" and r["fit_cpu"] is None:
                # cortado: se sabe que cada pliegue habría pasado de esto
                r.update(fit_cpu=r["time_limit"] / CONF.folds, predict_cpu=0)
            if r["fit_cpu"] is not None:
                grupos[d["task"], r["algorithm"]].append((
                    base_tiempo(d["rows"], d["encoded"], d["classes"]),
                    math.log10(max((r["fit_cpu"] + r["predict_cpu"]) * (r["speed"] or 1), 1e-4))))
    out, errores = {}, []
    for (tarea, a), filas in grupos.items():
        x, y = np.array([f[0] for f in filas]), np.array([f[1] for f in filas])
        penal = np.diag([1e-6, .3, .3, .3])
        ajuste = lambda m: np.linalg.solve(x[m].T @ x[m] + penal, x[m].T @ y[m])
        todos = np.ones(len(y), bool)
        coef = ajuste(todos)
        for i in range(len(y)):                  # error dejando fuera cada conjunto
            m = todos.copy()
            m[i] = False
            errores.append(abs(y[i] - x[i] @ ajuste(m)))
        out["%s/%s" % (tarea, a)] = [round(float(c), 4) for c in coef]
    with open(TIEMPOS, "w", encoding="utf-8") as f:
        json.dump({"measurements": sum(map(len, grupos.values())), "datasets": len(conjuntos),
                   "typical_factor": round(float(10 ** np.median(errores)), 2),
                   "coefficients": out}, f, indent=1)


def segundos(e, tiempos):
    """CPU de medir un conjunto con todos los algoritmos, con los límites puestos."""
    filas = min(e.rows, CONF.max_rows)
    n = CONF.folds * CONF.repeats_for(filas)
    # sin los datos no se sabe cuántas categorías hay: se suponen 5 por columna categórica
    codificadas = e.columns + 3 * (e.categorical or 0)
    perfil = api.Profile(filas, e.columns, codificadas, e.classes or 0)
    total, cortados = 0.0, 0
    for a in api.algorithms(e.task):
        coef = tiempos["coefficients"].get("%s/%s" % (e.task, a.key))
        if coef is None or a.refusal(perfil) is not None:
            continue
        uno = 10 ** float(base_tiempo(filas, codificadas, e.classes) @ np.array(coef)) / .87
        if uno * n > CONF.time_limit:
            cortados += 1
            total += uno if uno * n > 1.2 * CONF.time_limit else CONF.time_limit
        else:
            total += uno * n
        total += ARRANQUE
    if filas * codificadas >= GRANDE:
        total *= CORRECCION
    return total, cortados


# -- documento ------------------------------------------------------------------------

def miles(v):
    return "{:,}".format(int(round(v))).replace(",", ".")


def coma(v, d=1):
    return ("%.*f" % (d, v)).replace(".", ",")


def tramo(filas):
    return next(t[2] for t in TRAMOS if t[0] <= filas < t[1])


def tabla(cabecera, filas, alinear=None):
    alinear = alinear or ["---"] + ["---:"] * (len(cabecera) - 1)
    return ["| " + " | ".join(cabecera) + " |", "|" + "|".join(alinear) + "|"] + [
        "| " + " | ".join(str(c) for c in f) + " |" for f in filas]


def main():
    trabajo = sys.argv[1]
    if len(sys.argv) > 2:
        ajustar(sys.argv[2])
    with open(TIEMPOS, encoding="utf-8") as f:
        tiempos = json.load(f)
    fuentes = api.online_sources(trabajo)
    elegidos = seleccion(fuentes)
    with ThreadPoolExecutor(2) as pool:
        elegidos = list(pool.map(lambda p: completar(fuentes, p), elegidos))
    malas = [(e.key, e.name, e.licence) for _, e in elegidos
             if api.licence_status(e.licence) != "open"]
    assert not malas, malas
    coste = {e.key: segundos(e, tiempos) for _, e in elegidos}
    datos = {"elegidos": elegidos, "coste": coste, "tiempos": tiempos, "fuentes": fuentes}
    with open(os.path.join(REPO, "doc", "catalogo-propuesto.json"), "w", encoding="utf-8") as f:
        json.dump([{"source": e.source, "id": e.id, "name": e.name, "task": e.task,
                    "family": e.family, "domain": DOMINIOS[d], "rows": e.rows,
                    "columns": e.columns, "classes": e.classes, "licence": e.licence,
                    "page": e.page, "bytes": peso(e)[0], "bytes_estimated": peso(e)[1]}
                   for d, e in elegidos], f, ensure_ascii=False, indent=0)
    with open(os.path.join(AQUI, "catalogo_plantilla.md"), encoding="utf-8") as f:
        texto = f.read()
    for clave, valor in piezas(datos).items():
        assert "{{%s}}" % clave in texto, clave
        texto = texto.replace("{{%s}}" % clave, valor)
    assert "{{" not in texto
    with open(os.path.join(REPO, "doc", "catalogo-propuesto.md"), "w", encoding="utf-8") as f:
        f.write(texto)
    print({k: v for k, v in piezas(datos).items() if len(v) < 40})


def piezas(datos):
    elegidos, coste = datos["elegidos"], datos["coste"]
    fichas = [e for _, e in elegidos]
    por = {t: [e for e in fichas if e.task == t] for t in TITULO}
    familias = {t: len({e.family for e in v}) for t, v in por.items()}
    bytes_ = sum(peso(e)[0] for e in fichas)
    estimados = sum(peso(e)[1] for e in fichas)
    cpu = {t: sum(coste[e.key][0] for e in v) / 3600 for t, v in por.items()}
    total = sum(cpu.values())
    repetidas = Counter((e.task, e.family) for e in fichas)
    cuenta = lambda clave, orden: [
        (o, *(sum(clave(p) == o and p[1].task == t for p in elegidos) for t in TITULO),
         sum(clave(p) == o for p in elegidos)) for o in orden]
    cab = lambda primero: [primero, "Clasificación", "Regresión", "Total"]
    listas = []
    for t in TITULO:
        listas += ["", "### %s (%d)" % (TITULO[t], len(por[t])), ""]
        for d in dict.fromkeys(DOMINIOS.values()):
            filas = sorted((e for k, e in elegidos if e.task == t and DOMINIOS[k] == d),
                           key=lambda e: (e.family, e.name))
            if not filas:
                continue
            listas += ["**%s** (%d)" % (d, len(filas)), ""] + tabla(
                ["Conjunto", "Fuente", "Filas", "Atributos"] + (
                    ["Clases"] if t == "classification" else []) + ["MB", "Licencia", "Familia"],
                [["[%s](%s)" % (e.name.strip().replace("|", "/")[:60], e.page),
                  {"openml": "OpenML", "pmlb": "PMLB", "uci": "UCI"}[e.source], miles(e.rows),
                  miles(e.columns)] + ([e.classes or "?"] if t == "classification" else [])
                 + [("≈" if peso(e)[1] else "") + (coma(peso(e)[0] / 1e6) if peso(e)[0] >= 5e4
                                                  else "<0,1"),
                    ("MIT (PMLB)" if e.source == "pmlb" else e.licence[:28])
                    + (" ⚑" if e.source == "openml" and e.id in CONCURSOS else ""),
                    e.family + (" ⧉" if repetidas[t, e.family] > 1 else "")] for e in filas],
                ["---", "---"] + ["---:"] * (3 if t == "classification" else 2)
                + ["---:", "---", "---"]) + [""]
    suites = defaultdict(int)
    for e in fichas:
        suites["Colección revisada de OpenML" if e.suites else
               {"openml": "OpenML, fuera de las colecciones", "pmlb": "PMLB", "uci": "UCI"}[
                   e.source]] += 1
    caros = sorted(fichas, key=lambda e: -coste[e.key][0])[:10]
    energia = api.EnergyModel.preset("apple", "ES")
    kwh = energia.kwh(total * 3600)
    return {
        "n": str(len(fichas)), "nc": str(len(por["classification"])),
        "nr": str(len(por["regression"])), "fc": str(familias["classification"]),
        "fr": str(familias["regression"]), "mb": miles(bytes_ / 1e6), "est": str(estimados),
        "cpu": coma(total), "cpuc": coma(cpu["classification"]), "cpur": coma(cpu["regression"]),
        "reloj": coma(total / TRABAJADORES / APROVECHAMIENTO), "trab": str(TRABAJADORES),
        "kwh": coma(kwh, 2), "co2": miles(energia.grams(kwh)),
        "cortes": str(sum(coste[e.key][1] for e in fichas)),
        "medidas": miles(sum(len(api.algorithms(e.task)) for e in fichas)),
        "muestras": miles(datos["tiempos"]["measurements"]),
        "conjuntos_t": str(datos["tiempos"]["datasets"]),
        "factor": coma(datos["tiempos"]["typical_factor"]),
        "tamanos": "\n".join(tabla(cab("Filas"), cuenta(lambda p: tramo(p[1].rows),
                                                        [x[2] for x in TRAMOS]))),
        "dominios": "\n".join(tabla(cab("Dominio"), cuenta(
            lambda p: DOMINIOS[p[0]], list(dict.fromkeys(DOMINIOS.values()))))),
        "origen": "\n".join(tabla(["Origen", "Conjuntos"], sorted(
            suites.items(), key=lambda t: -t[1]))),
        "rasgos": "\n".join(tabla(cab("Rasgo"), [
            (n, *(sum(bool(f(e)) for e in por[t]) for t in TITULO), sum(bool(f(e)) for e in fichas))
            for n, f in (("Con atributos categóricos", lambda e: e.categorical),
                         ("Con valores desconocidos, según la fuente",
                          lambda e: e.missing or (e.source == "uci" and e.missing is None)),
                         ("Más de 100 atributos", lambda e: e.columns > 100),
                         ("Más de 2 clases", lambda e: (e.classes or 0) > 2))])),
        "caros": "\n".join(tabla(["Conjunto", "Filas", "Atributos", "Horas de CPU"], [
            (e.name, miles(e.rows), miles(e.columns), coma(coste[e.key][0] / 3600, 2))
            for e in caros])),
        "marcadas": ", ".join("%s (%d)" % (f, n) for (t, f), n in sorted(
            repetidas.items(), key=lambda t: (-t[1], t[0])) if n > 1),
        "listas": "\n".join(listas)}


if __name__ == "__main__":
    main()
