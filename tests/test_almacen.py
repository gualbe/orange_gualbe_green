# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Bases y modelos: guardar, versionar, unir e importar sin fiarse del archivo."""
from _util import carpeta, check, fin, lanza
from _datos import llenar

import io
import json
import os
import shutil
import sqlite3
import zipfile

import numpy as np

from orangecontrib.orange_gualbe_green.core import store as st
from orangecontrib.orange_gualbe_green.core.knowledge import (KnowledgeBase, KnowledgeError,
                                                              training_data)
from orangecontrib.orange_gualbe_green.core.recommender import ModelError

raiz = carpeta()
s = st.Store(raiz)

# - bases -
k, b = s.create_knowledge("Mi base ñ", "Prueba")
check(k == "mi-base-n" and b.name == "Mi base ñ", "crear")
llenar(b)
r = b.summary()
check(r["datasets"] == {"classification": 60} and r["families"] == {"classification": 30}
      and r["failures"][0]["algorithm"] == "catboost", "resumen con los fallos y su causa")
k2, b2 = s.create_knowledge("Mi base ñ")
check(k2 == "mi-base-n-2", "dos bases con el mismo nombre no se pisan")
llenar(b2, 10)
llenar(b2, 5, semilla=3)
check(b.merge(b2) == (5, 25) and b.merge(b2) == (0, 0), "unir solo añade lo nuevo")
env = b.environment_id()
t = lambda cpu, limpio, carga: b.add_timing(1, "tree", 1, "p", {
    "status": "ok", "fit_cpu": cpu, "predict_cpu": 0, "clean": limpio, "load": carga}, env, 600, 1)
v = lambda: b.timing(1, "tree", 1, "p")
n = [t(5, False, 4), t(9, False, 8)]
check(n == [1, 2] and v()["fit_cpu"] == 5, "un tiempo más contaminado no sustituye al que había")
t(3, True, .1)
t(9, False, 6)
check(v()["fit_cpu"] == 3 and v()["clean"] == 1 and v()["attempts"] == 4, "y uno limpio se queda")
copia = os.path.join(raiz, "copia.greenkb")
b.export(copia)
k3, b3 = s.import_knowledge(copia, "Importada")
check(b3._counts() == b._counts() and b3.name == "Importada", "exportar e importar")
check(b3.features(1).values == b.features(1).values, "las meta-características llegan iguales")
check([x[0] for x in s.knowledge_bases()] == ["factory", "importada", "mi-base-n", "mi-base-n-2"],
      "lista, con la de fábrica primero")
b3.close()
s.delete_knowledge(k3)


def alterada(cambio):
    ruta = os.path.join(raiz, "mala.greenkb")
    shutil.copy(copia, ruta)
    db = sqlite3.connect(ruta)
    db.executescript(cambio)
    db.commit()
    db.close()
    return ruta


antes = set(os.listdir(s.knowledge_dir))
for nombre, sql in {
        "un disparador": "CREATE TRIGGER t AFTER INSERT ON runs BEGIN DELETE FROM meta; END",
        "una vista": "CREATE VIEW v AS SELECT * FROM runs",
        "una tabla ajena": "CREATE TABLE extra(a)",
        "una columna de más": "ALTER TABLE runs ADD COLUMN x TEXT",
        "otra aplicación": "PRAGMA application_id = 7",
        "una versión futura": "PRAGMA user_version = 99",
        "un texto por número": "UPDATE datasets SET rows = 'muchas' WHERE id = 1",
        "una calidad imposible": "UPDATE runs SET quality = '{\"mcc\": 7}' WHERE id = 1",
        "una métrica desconocida": "UPDATE runs SET quality = '{\"zzz\": 0}' WHERE id = 1",
        "JSON roto": "UPDATE datasets SET features = '{' WHERE id = 1",
        "un estado inventado": "UPDATE runs SET status = 'bien' WHERE id = 1",
        "tiempo negativo": "UPDATE timings SET fit_cpu = -1 WHERE id = 1",
        "un tiempo ni limpio ni dudoso": "UPDATE timings SET clean = 7 WHERE id = 1",
        "un tiempo de otro conjunto": "PRAGMA foreign_keys = OFF; UPDATE timings SET dataset = 99999 WHERE id = 1",
        "huella falsa": "UPDATE datasets SET fingerprint = '../../x' WHERE id = 1",
        "un nombre enorme": "UPDATE datasets SET name = hex(zeroblob(5000)) WHERE id = 1"}.items():
    lanza(KnowledgeError, lambda: s.import_knowledge(alterada(sql)), "rechaza " + nombre)
with open(os.path.join(raiz, "falsa.greenkb"), "wb") as f:
    f.write(b"hola" * 500)
lanza(KnowledgeError, lambda: s.import_knowledge(os.path.join(raiz, "falsa.greenkb")),
      "rechaza lo que no es SQLite")
datos = bytearray(open(copia, "rb").read())
datos[8192:40960] = b"\xff" * (40960 - 8192)
with open(os.path.join(raiz, "rota.greenkb"), "wb") as f:
    f.write(datos)
lanza(KnowledgeError, lambda: s.import_knowledge(os.path.join(raiz, "rota.greenkb")),
      "rechaza una base dañada")
check(set(os.listdir(s.knowledge_dir)) == antes, "una importación fallida no deja nada")

# - modelos -
modelo = st.train([b], validate_with=5, n_trees=40)
check(set(modelo.tasks) == {"classification"} and modelo.validation["classification"]["families"] > 5,
      "entrenar con validación")
ref = s.save_model(modelo, "Mi modelo")
ref2 = s.save_model(st.train([b, b2], validate_with=0, n_trees=40), model=ref.model, notes="otra")
check((ref.version, ref2.version) == (1, 2) and s.about(ref.model)["active"] == 2, "versiones")
x = modelo.tasks["classification"].data.features[:7]
uno, dos = modelo.tasks["classification"].estimate(x), \
    s.load_model(ref.model, 1).tasks["classification"].estimate(x)
check(all(np.allclose(uno[c], dos[c], equal_nan=True) for c in uno),
      "un modelo guardado predice lo mismo")
s.activate(ref.model, 1)
check(s.active() == st.ModelRef(ref.model, 1) and s.load_model(ref.model).validation != {},
      "volver a una versión anterior")
s.rename(ref.model, "Otro nombre")
s.annotate(ref.model, "nota", 2)
ficha = s.about(ref.model)
check(ficha["name"] == "Otro nombre" and ficha["versions"][1]["notes"] == "nota", "renombrar y anotar")
lanza(st.StoreError, lambda: s.delete(ref.model, 1), "no borra la versión activa")
s.delete(ref.model, 2)
check([v["version"] for v in s.about(ref.model)["versions"]] == [1], "borrar una versión")
ref3 = s.save_model(modelo, model=ref.model)
check(ref3.version == 2, "la siguiente versión")
lanza(st.StoreError, lambda: s.load_model(ref.model, 9), "versión que no existe")
for malo in ("../fuera", "a/b", ""):
    lanza(st.StoreError, lambda: s.about(malo), "nombre no válido %r" % malo)
lanza(st.StoreError, lambda: s.delete("factory"), "el modelo de fábrica no se borra")

salida = os.path.join(raiz, "m.greenmodel")
s.export_model(ref.model, salida)
nuevo = s.import_model(salida)
check(nuevo.model != ref.model and s.about(nuevo.model)["name"] == "Otro nombre",
      "exportar e importar un modelo")

texto, vectores = modelo.to_bytes()


def manipulado(cambiar_json=None, cambiar=None, pickle=False):
    spec = json.loads(texto)
    v = dict(np.load(io.BytesIO(vectores)))
    if cambiar_json:
        cambiar_json(spec)
    if cambiar:
        cambiar(v)
    f = io.BytesIO()
    np.savez_compressed(f, **v)
    import hashlib
    spec["arrays_sha256"] = hashlib.sha256(f.getvalue()).hexdigest()
    return lambda: st.Recommender.from_bytes(json.dumps(spec).encode(), f.getvalue())


c = "classification/"


def poner(nombre, valor, indice=None):
    def hacer(v):
        if indice is None:
            v[c + nombre] = valor(v[c + nombre])
        else:
            v[c + nombre][indice] = valor
    return hacer


check(manipulado()().tasks, "sin manipular se abre")
raices = json.loads(texto)["tasks"]["classification"]["params"]["n_trees"]
for nombre, f in {
        "un árbol con un ciclo": manipulado(cambiar=poner("forest/left", 0, 0)),
        "un hijo fuera del vector": manipulado(cambiar=poner("forest/right", 10 ** 8, 0)),
        "un atributo que no existe": manipulado(cambiar=poner("forest/feature", 900, 0)),
        "raíces fuera": manipulado(cambiar=poner("forest/roots", -5, 0)),
        "objetos de Python": manipulado(cambiar=poner(
            "features", lambda a: np.array([[print] * a.shape[1]] * len(a), dtype=object))),
        "otra forma": manipulado(cambiar=poner("seconds", lambda a: a[:3])),
        "infinitos": manipulado(cambiar=poner("quality/mcc", np.inf, (0, 0))),
        "un vector que falta": manipulado(cambiar=lambda v: v.pop(c + "failed")),
        "tarea desconocida": manipulado(lambda j: j["tasks"].update(otra={})),
        "atributos inventados": manipulado(
            lambda j: j["tasks"]["classification"]["features"].__setitem__(0, "zzz")),
        "formato futuro": manipulado(lambda j: j.update(format=99)),
        "otro juego de meta-características": manipulado(lambda j: j.update(set_version=99)),
        "lista por objeto": lambda: st.Recommender.from_bytes(b"[]", vectores),
        "huella distinta": lambda: st.Recommender.from_bytes(texto, vectores + b"x")}.items():
    lanza(ModelError, f, "rechaza " + nombre)


def zip_con(nombres):
    ruta = os.path.join(raiz, "z.greenmodel")
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in nombres.items():
            z.writestr(n, d)
    return lambda: s.import_model(ruta)


n_modelos = len(s.models())
lanza(ModelError, zip_con({"about.json": "{}", "model.json": "{}", "../x": ""}), "rutas raras")
bueno = {"about.json": '{"name": "x"}', "model.json": texto, "arrays.npz": vectores}
viejo, st.MAX_MODEL_MB = st.MAX_MODEL_MB, 1
lanza(ModelError, zip_con({**bueno, "model.json": b" " * (3 << 20)}), "una bomba de descompresión")
st.MAX_MODEL_MB = viejo
with open(salida, "wb") as f:
    f.write(b"no soy un zip")
lanza(ModelError, lambda: s.import_model(salida), "no es un zip")
check(len(s.models()) == n_modelos and not [f for f in os.listdir(s.models_dir) if "tmp" in f],
      "una importación fallida no deja nada")
check(s.default_root if hasattr(s, "default_root") else "orange_gualbe_green" in st.default_root()
      and "3." not in os.path.basename(os.path.dirname(st.default_root())),
      "la carpeta no depende de la versión de Orange: %s" % st.default_root())
b.close()
b2.close()
fin()
