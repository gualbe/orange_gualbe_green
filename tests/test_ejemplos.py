# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.

"""Los workflows de Help → Example Workflows, abiertos con los widgets de verdad.

La parte común vale para cualquier add-on del grupo; ``comprueba_contenido`` contrasta lo que
dicen las notas de estos ejemplos con lo que hacen, y pulsa los botones que mandan pulsar.
"""
import os
import re
import socket
import sys
from xml.etree import ElementTree

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
if not os.path.isdir(ASSETS):
    print("SALTADO: necesita assets/, que está en el repositorio y no en el sdist")
    sys.exit(0)
sys.path.insert(0, ASSETS)

import ejemplos_lienzo as lienzo  # noqa: E402  (antes que nada de Orange)
from generar_ejemplos import ALMACEN, EJEMPLOS  # noqa: E402

from orangecanvas.preview.scanner import preview_parse, scheme_svg_thumbnail  # noqa: E402
from orangecanvas.registry import set_global_registry  # noqa: E402
from orangecontrib.orange_gualbe_green import api, i18n  # noqa: E402
from orangecontrib.orange_gualbe_green.core import experiments  # noqa: E402

MAXIMO = 15         # segundos para abrir cada uno, con margen para un ordenador ocupado
fallos = 0


def check(bien, texto):
    global fallos
    print("  ✔" if bien else "  FAIL", texto, flush=True)
    fallos += not bien


def nodo(esquema, titulo):
    (n,) = [n for n in esquema.nodes if n.title == titulo]
    return esquema.widget_for_node(n)


def senal(esquema, de, a):
    """Lo que lleva el enlace entre dos nodos."""
    (e,) = [e for e in esquema.links if (e.source_node.title, e.sink_node.title) == (de, a)]
    (valor,) = esquema.signal_manager.link_contents(e).values()
    return valor


# Abrir un ejemplo no puede usar la red ni entrenar nada: todo pasa por aquí
intentos, entrena = [], experiments.spawn


def _prohibido(que):
    def anota(*_, **__):
        intentos.append(que)
        raise OSError(que)
    return anota


socket.socket.connect = _prohibido("red")
experiments.spawn = _prohibido("entrenar")
i18n.set_language("es", persist=False)

# ------------------------------------------------------- común a los add-ons
set_global_registry(lienzo.REGISTRO)
ficheros = sorted(f for f in os.listdir(lienzo.CARPETA) if f.endswith(".ows"))
check(len(ficheros) >= 3, f"hay al menos tres ejemplos ({len(ficheros)})")
check(ficheros == sorted(e["fichero"] for e in EJEMPLOS), "son los del generador")
usados, titulos, abiertos = set(), set(), {}
for ejemplo in EJEMPLOS:
    print(ejemplo["fichero"])
    ruta = os.path.join(lienzo.CARPETA, ejemplo["fichero"])
    arbol = ElementTree.parse(ruta)
    titulo, descripcion, _ = preview_parse(ruta)
    check(titulo == ejemplo["titulo"] and descripcion == ejemplo["descripcion"],
          "título y descripción")
    titulos.add(titulo)
    check(len(arbol.findall(".//annotations/text")) == len(ejemplo["notas"]) > 0, "notas")
    miniatura = scheme_svg_thumbnail(ruta)
    check(miniatura.count("<path") > len(ejemplo["nodos"]), "Orange le genera la miniatura")
    personales = lienzo.rutas_personales(ruta)
    check(not personales, f"sin rutas personales {personales or ''}")

    esquema, errores, segundos = lienzo.abre(ruta)
    check(not errores, f"se carga entero {errores or ''}")
    check((len(esquema.nodes), len(esquema.links))
          == (len(ejemplo["nodos"]), len(ejemplo["enlaces"])), "están los nodos y los enlaces")
    check(all(e.enabled for e in esquema.links), "enlaces activos")
    problemas = lienzo.revisa(esquema, ejemplo.get("avisos", ()), ejemplo.get("vacios", ()))
    check(not problemas, f"salidas con datos y sin errores {problemas or ''}")
    faltan = {n.title: lienzo.ajustes_que_faltan(esquema).get(n.title)
              for n in esquema.nodes if lienzo.es_propio(n)}
    check(not any(faltan.values()), f"fija todos los ajustes del add-on {faltan if any(faltan.values()) else ''}")
    enviados = [id(v) for e in esquema.links
                for v in esquema.signal_manager.link_contents(e).values()]
    lienzo.espera(esquema, calma=1)
    check(enviados == [id(v) for e in esquema.links
                       for v in esquema.signal_manager.link_contents(e).values()],
          "al dar por abierto el flujo ya había acabado todo el cálculo")
    check(segundos < MAXIMO, f"se abre en {segundos:.1f} s")
    usados |= {n.description.qualified_name for n in esquema.nodes if lienzo.es_propio(n)}
    abiertos[ejemplo["fichero"]] = esquema
propios = {w.qualified_name for w in lienzo.REGISTRO.widgets()
           if w.qualified_name.startswith(f"orangecontrib.{lienzo.PAQUETE}.")}
check(usados == propios, f"entre todos usan todos los widgets {propios - usados or ''}")
check(len(titulos) == len(EJEMPLOS), "títulos distintos")


# ---------------------------------------------------------- lo de este add-on
class Fuente(api.Tables):
    """PMLB sin red: un listado que hay que pedir, con un conjunto."""
    key, name, online = "pmlb", "PMLB", True

    def cached_entries(self, should_stop=None):
        return None


def comprueba_notas():
    print("Lo que hace falta para abrirlos")
    check(not intentos, f"abrirlos no usa la red ni entrena {intentos or ''}")
    check(not os.path.exists(ALMACEN), "ni escribe nada en las bases ni en los modelos")
    for ejemplo in EJEMPLOS:
        for *_, texto in ejemplo["notas"]:
            en, es = texto.split("\n\n")
            botones = re.findall("“(.+?)”", en)
            check([i18n.ES.get(b) for b in botones] == re.findall("«(.+?)»", es),
                  f"{ejemplo['fichero'][0]}: en los dos idiomas, con los botones que hay {botones or ''}")


def comprueba_contenido():
    print("Lo que dicen las notas")
    recomienda, describe, mide, propio = (abiertos[e["fichero"]] for e in EJEMPLOS)

    ar = nodo(recomienda, "Algorithm Recommender")
    trio, ranking = ar.outcome.portfolio, [c.algorithm for c in ar.outcome.candidates]
    check(len(trio) == 3 and set(trio) != set(ranking[:3]),
          f"1: los tres no son los primeros del ranking {trio} {ranking[:3]}")
    conocidos = {d["name"] for d in api.Store().open_knowledge("factory").datasets()}
    check(not any("zoo" in n.lower() for n in conocidos), "1: el modelo no conocía estos datos")
    texto = {t: _expectativas(t) for t in ("classification", "regression")}
    check(texto["classification"] == (True, True, False) and texto["regression"][0] is False
          and texto["regression"][1] is False,
          "1: en clasificación, clara la mejora de los tres y probable la del primero; en "
          "regresión, nada demostrado")

    corazon, genes = (nodo(describe, f"Meta-Features ({n})").outcome for n in ("heart", "genes"))
    raro = [o["novelty"][0][0] for o in (corazon, genes)]
    valor = {r["key"]: r for r in genes["rows"]}
    check("heart_disease_cleveland" in conocidos and raro[0] < .01,
          "2: los datos del corazón los conoce el modelo")
    check(raro[1] > .7 and valor["log_rows_per_column"]["place"] < .1
          and valor["missing_columns"]["value"] > .8,
          "2: los genes son raros, con pocas filas por columna y casi todas con huecos")
    simbolos = [getattr(x, "opts", {}).get("symbol") for x in
                nodo(describe, "Meta-Features (genes)").map.getPlotItem().items]
    check(simbolos.count("star") == 1, "2: la estrella del mapa es el conjunto")
    juntos = senal(describe, "Concatenate", "Both together")
    check(len(juntos) == 2 and {str(d["dataset"]) for d in juntos}
          == {"heart_disease", "brown-selected"}, "2: una fila por conjunto")

    comprueba_medir(mide)
    comprueba_modelo(propio)


def _expectativas(tarea):
    """Si es clara la mejora de los tres, probable la del primero y clara la del primero."""
    from orangecontrib.orange_gualbe_green.core.validation import Validation
    s = api.Store()
    v = Validation(**s.load_model("factory", s.about("factory")["active"]).validation[tarea])
    return v.gain3_low > 0, v.gain1_low > 0, v.first_is_clear


def _corto(funcion):
    """La misma medición con menos pliegues y sin esperar a que el ordenador se calme."""
    def hace(a, b, config, *resto, **opciones):
        return funcion(a, b, api.Config(folds=3, repeats=1, idle_wait=1, attempts=1,
                                        time_limit=config.time_limit, max_rows=config.max_rows),
                       *resto, **opciones)
    return hace


def comprueba_medir(esquema):
    ge, ar = nodo(esquema, "Green Evaluation"), nodo(esquema, "Algorithm Recommender")
    filas = ge.table.rows_model.rows
    check(ge.evaluation is None and all(r["m"].status in ("predicted", "refused") for r in filas),
          "3: al abrirlo, todo son previsiones")
    trio = set(ar.outcome.portfolio)
    ge.run_button.click()
    lienzo.espera(esquema, 300)
    e = ge.evaluation
    check(e is not None and {m.algorithm for m in e.measures.values() if m.measured} == trio,
          "3: «Medir» entrena los tres recomendados")
    filas = {r["m"].algorithm: r for r in ge.table.rows_model.rows}
    check(all(filas[k]["quality"] is not None and filas[k]["kwh"] > 0 and filas[k]["grams"] > 0
              for k in trio), "3: con su acierto, su energía y su CO₂")
    muestra, resto = (set(senal(esquema, "Set 30% apart", a).ids) for a in (
        "Green Evaluation", "Predictions"))
    check(not muestra & resto and all(
        set(senal(esquema, "Set 30% apart", a).ids) == muestra
        for a in ("Algorithm Recommender", "Train the best")),
        "3: las filas apartadas no intervienen en la elección")
    calibrado, notas = nodo(esquema, "Train the best"), nodo(esquema, "Predictions")
    check(calibrado.model is not None and type(calibrado.learner) is type(calibrado.base_learner),
          "3: el mejor se entrena, sin calibrar")
    check(notas.score_table.model.rowCount() == 1 and set(notas.data.ids) == resto,
          "3: y Predictions lo puntúa con las filas apartadas")
    check(not lienzo.revisa(esquema, ["Otros programas"]), "3: sin errores ni enlaces vacíos")


def comprueba_modelo(esquema):
    catalogo, base, modelos, ar = (nodo(esquema, t) for t in (
        "Dataset Catalog", "Knowledge Base", "Recommendation Models", "Algorithm Recommender"))
    medidos = {(d["info"]["source"], d["info"]["id"]) for d in base.content["datasets"]}
    check(len(medidos) > 300 and {(e.source, e.id) for e in catalogo.entries} == medidos,
          "4: la lista del catálogo ya está en la base de fábrica")
    check(not base.run_button.isEnabled() and base.copy_button.isEnabled(),
          "4: la base de fábrica no se puede cambiar")
    fabrica = modelos.rows[0]["validation"]
    base._ask_name = lambda *_: "Mi base"
    base.copy_button.click()
    lienzo.espera(esquema)
    antes = len(base.content["datasets"])
    base.run_button.click()
    lienzo.espera(esquema, 300)
    (nuevo,) = [d for d in base.content["datasets"] if d["name"] == "zoo"]
    check(len(base.content["datasets"]) == antes + 1 and nuevo["tried"] == nuevo["total"],
          f"4: «Medir» prueba todos los algoritmos ({nuevo['tried']})")
    modelos.name_edit.setText("Mi modelo")
    modelos.train_button.click()
    lienzo.espera(esquema, 300)
    check(ar.outcome is not None and ar.advice.model.name == "Mi modelo"
          and senal(esquema, "Recommendation Models", "Algorithm Recommender").name == "Mi modelo",
          "4: «Entrenar» crea el modelo y Algorithm Recommender lo usa")
    (mio,) = [r["validation"] for r in modelos.rows if r["name"] == "Mi modelo"]
    cambio = max(abs(mio[t]["top3"] - fabrica[t]["top3"]) for t in fabrica)
    check(mio["classification"]["datasets"] == fabrica["classification"]["datasets"] + 1
          and cambio < .003, f"4: un conjunto apenas cambia el modelo ({cambio:.4f})")

    check(not intentos, "4: hasta aquí, sin red")
    otros = Fuente([senal(esquema, "Other data", "Algorithm Recommender")])
    catalogo._online = {"pmlb": otros}
    combo = catalogo.source_combo
    check({"openml", "pmlb", "uci"} <= {combo.itemData(i) for i in range(combo.count())},
          "4: están las tres fuentes")
    combo.setCurrentIndex(combo.findData("pmlb"))
    combo.activated.emit(combo.currentIndex())
    lienzo.espera(esquema)
    check(not catalogo.entries and catalogo.list_button.text() == "Pedir la lista",
          "4: una fuente con red espera a «Pedir la lista»")
    catalogo.list_button.click()
    lienzo.espera(esquema)
    catalogo.table.selectAll()
    lienzo.espera(esquema)
    check(len(senal(esquema, "Dataset Catalog", "Knowledge Base")) == 1 and base.connected() == 2,
          "4: lo elegido llega a Knowledge Base")
    check(not lienzo.revisa(esquema), "4: sin errores ni enlaces vacíos")


comprueba_notas()
experiments.spawn = entrena
api.evaluate, api.run = _corto(api.evaluate), _corto(api.run)
comprueba_contenido()
print("OK" if not fallos else f"FAIL: {fallos}", flush=True)
lienzo.termina(1 if fallos else 0)
