# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Conectores con un servidor simulado: este test no usa la red."""
from _util import carpeta, check, fin, lanza, tabla

import gzip
import hashlib
import json
import os
import socket
import threading
import time

import numpy as np
import requests

from orangecontrib.orange_gualbe_green.core import experiments as ex
from orangecontrib.orange_gualbe_green.core.cancel import Cancelled
from orangecontrib.orange_gualbe_green.core.sources import (PMLB, UCI, Filter, Folder, Http, OpenML,
                                                            ReadError, SourceError, Tables, http,
                                                            item, licence_status, search, uci)
from orangecontrib.orange_gualbe_green.core.sources.base import description
from orangecontrib.orange_gualbe_green.core.sources.readers import read_arff, read_delimited


def prohibido(*_, **__):
    raise AssertionError("el test ha intentado usar la red")


socket.socket.connect = prohibido
http._sleep = lambda s, stop: None


class Respuesta:
    def __init__(self, code=200, body=b"", headers=None):
        self.status_code, self.body = code, body
        self.headers = {"Content-Length": str(len(body)), **(headers or {})}

    def iter_content(self, n):
        for i in range(0, len(self.body), n):
            yield self.body[i:i + n]

    def close(self):
        pass

    __enter__ = lambda self: self
    __exit__ = lambda self, *a: None


class Sesion:
    def __init__(self, paginas):
        self.paginas, self.pedidas = paginas, []

    def request(self, method, url, **kw):
        assert kw["allow_redirects"] is False and kw["timeout"]
        self.pedidas.append(url)
        r = self.paginas.get(url, Respuesta(404))
        if isinstance(r, list):
            r = r.pop(0) if len(r) > 1 else r[0]
        if isinstance(r, Exception):
            raise r
        return r


js = lambda v: Respuesta(body=json.dumps(v).encode())
API = "https://www.openml.org/api/v1/json/"
ARFF = b"""% comentario
@RELATION prueba
@ATTRIBUTE id INTEGER
@ATTRIBUTE 'ancho total' NUMERIC
@ATTRIBUTE color {rojo, 'azul claro', verde}
@ATTRIBUTE fecha DATE "yyyy-MM-dd"
@ATTRIBUTE nota STRING
@ATTRIBUTE class {no,si}
@DATA
""" + b"".join(b"%d,%s,%s,2020-01-01,'texto %d, libre',%s\n" % (
    i, b"?" if i == 3 else b"%.1f" % (i / 2), b"'azul claro'" if i % 3 else b"rojo", i,
    b"si" if i % 2 else b"no") for i in range(60))


def calidad(**q):
    return [{"name": k, "value": str(v)} for k, v in q.items()]


paginas = {
    API + "study/99": js({"study": {"data": {"data_id": ["31"]}}}),
    API + "study/353": js({"study": {"data": {"data_id": ["44"]}}}),
    API + "study/271": js({"study": {"data": {"data_id": ["31", "9"]}}}),
    API + "study/269": js({"study": {"data": {"data_id": []}}}),
    API + "data/list/status/active/limit/10000": js({"data": {"dataset": [
        {"did": 31, "name": "credit-g", "version": 1, "format": "ARFF", "quality": calidad(
            NumberOfInstances=1000.0, NumberOfFeatures=21.0, NumberOfClasses=2.0,
            NumberOfMissingValues=0.0, NumberOfSymbolicFeatures=14.0, MinorityClassSize=300.0)},
        {"did": 44, "name": "casas", "version": 1, "format": "ARFF", "quality": calidad(
            NumberOfInstances=500.0, NumberOfFeatures=5.0, NumberOfClasses=0.0,
            NumberOfMissingValues=20.0, NumberOfSymbolicFeatures=0.0)},
        {"did": 45, "name": "credit-g_seed_1_nrows_2000", "version": 1, "format": "ARFF",
         "quality": calidad(NumberOfInstances=900.0, NumberOfFeatures=21.0, NumberOfClasses=2.0)},
        {"did": 46, "name": "sin calidad", "version": 1, "format": "ARFF"}]}}),
    API + "data/31": js({"data_set_description": {
        "id": "31", "licence": "Public", "file_id": "77", "default_target_attribute": "class",
        "row_id_attribute": "id", "url": "https://malo.example/x.arff", "format": "ARFF",
        "md5_checksum": hashlib.md5(ARFF).hexdigest(), "description": "d", "tag": ["a"]}}),
    "https://www.openml.org/data/v1/download/77": Respuesta(
        302, headers={"Location": "/s3/datasets/x.arff"}),
    "https://www.openml.org/s3/datasets/x.arff": Respuesta(body=ARFF)}

raiz = carpeta()
sesion = Sesion(paginas)
o = OpenML(raiz, Http(os.path.join(raiz, "cache"), sesion))
e = o.entries()
check(len(e) == 4 and e[0].suites == ("cc18", "amlb-c") and e[0].columns == 20
      and e[0].categorical == 13 and e[0].task == "classification", "OpenML: fichas")
check(e[1].task == "regression" and abs(e[1].missing - 20 / 2500) < 1e-9 and e[3].task is None,
      "OpenML: tarea y ausentes")
n = len(sesion.pedidas)
o.entries()
check(len(sesion.pedidas) == n, "los metadatos salen de la caché")
check([x.id for x in o.search(Filter("credit", one_per_family=True))] == ["31"],
      "una por familia")
check([x.id for x in search(e, Filter(suite="cc18"))] == ["31"]
      and [x.id for x in search(e, Filter(task="regression", missing=True))] == ["44"]
      and not search(e, Filter(min_rows=2000)), "filtros")

pasos = []
t = o.load(e[0], progress=lambda a, b: pasos.append((a, b)))
check(len(t) == 60 and [a.name for a in t.domain.attributes] == ["ancho total", "color"]
      and t.domain.class_var.values == ("no", "si") and t.attributes["dropped_columns"] == 2,
      "ARFF: tipos, identificador fuera y textos libres fuera")
check(t.domain["color"].values == ("rojo", "azul claro") and np.isnan(t.X[3, 0])
      and t.X[4, 0] == 2, "ARFF: comillas, ausentes y categorías que aparecen")
check(pasos[-1] == (len(ARFF), len(ARFF)), "progreso")
check(not any("malo" in u for u in sesion.pedidas), "no visita la dirección que puso un usuario")
n = len(sesion.pedidas)
o.load(e[0])
check(len(sesion.pedidas) == n and o.is_downloaded(e[0]), "no descarga dos veces")
datos = os.path.join(raiz, "downloads", "openml", "31", "data")
with open(datos, "ab") as f:
    f.write(b"basura")
o.load(e[0])
check(len(sesion.pedidas) > n and os.path.getsize(datos) == len(ARFF), "una copia dañada se repite")
i = item(o, e[0])
check(i.info["licence"] == "" and i.family == "german-credit" and isinstance(i, ex.Item),
      "lista para medir")
o.forget(e[0])
check(not o.is_downloaded(e[0]), "olvidar")

check(o.details(e[0]).extra["about"] == "d", "OpenML: descripción")

# límites y fallos
url = "https://www.openml.org/s3/datasets/x.arff"


def descarga(respuesta, **kw):
    h = Http(carpeta(), Sesion({"https://openml.org/f": respuesta,
                                "https://openml.org/g": Respuesta(body=b"hola")}))
    destino = os.path.join(carpeta(), "d", "data")
    try:
        return h.download("https://openml.org/f", destino, **kw)
    finally:
        resto = os.listdir(os.path.dirname(destino)) if os.path.isdir(os.path.dirname(destino)) else []
        check(resto in ([], ["data"]), "   no queda nada a medias")


lanza(SourceError, lambda: descarga(Respuesta(body=b"x" * 3000000), max_mb=1), "archivo grande",
      "larger")
miente = Respuesta(body=b"x" * 3000000, headers={"Content-Length": "10"})
lanza(SourceError, lambda: descarga(miente, max_mb=1), "tamaño declarado falso", "larger")
lanza(SourceError, lambda: descarga(Respuesta(body=b"x"), md5="0" * 32), "huella", "checksum")
for destino in ("http://openml.org/g", "https://malo.example/", "https://openml.org:8443/g",
                "file:///etc/passwd", "https://openml.org@malo.example/", "https://127.0.0.1/"):
    lanza(SourceError, lambda: descarga(Respuesta(302, headers={"Location": destino})),
          "redirección a " + destino, "not allowed")
lanza(SourceError, lambda: descarga(Respuesta(302, headers={"Location": "https://openml.org/f"})),
      "redirección sin fin", "redirects")
lanza(SourceError, lambda: descarga(Respuesta(404)), "404", "404")
check(descarga([Respuesta(503), Respuesta(429), Respuesta(302, headers={"Location": "/g"})])
      == hashlib.sha256(b"hola").hexdigest(), "reintenta si el servidor está ocupado")
lanza(SourceError, lambda: descarga(requests.ConnectionError("x")), "sin conexión", "openml.org")
vueltas = iter([False, False, True, True, True])
lanza(Cancelled, lambda: descarga(Respuesta(body=b"x" * 500000), should_stop=lambda: next(vueltas)),
      "cancelar una descarga")
malo = e[0].__class__("openml", "../../x", "x")
lanza(SourceError, lambda: o.load(malo), "identificador que sale de la carpeta")
lanza(SourceError, lambda: OpenML(raiz, Http(carpeta(), Sesion({
    k: js({"raro": 1}) for k in paginas}))).entries(), "respuesta que no se entiende")

# PMLB
tsv = gzip.compress(("edad\tgrupo\ttarget\n" + "".join(
    "%d\t%d\t%d\n" % (20 + i, i % 3, i % 2) for i in range(80))).encode())
p = "https://raw.githubusercontent.com/EpistasisLab/pmlb/master/"
f = "https://media.githubusercontent.com/media/EpistasisLab/pmlb/master/datasets/uno/uno.tsv.gz"
resumen = ("dataset\tn_instances\tn_features\tn_binary_features\tn_categorical_features\t"
           "n_continuous_features\tendpoint_type\tn_classes\timbalance\ttask\n"
           "uno\t80\t2\t0\t1\t1\tbinary\t2.0\t0.0\tclassification\n"
           "dos\t90\t3\t0\t0\t3\tcontinuous\t85.0\t0.0\tregression\n").encode()
ficha = b"dataset: uno\ndescription: prueba\nfeatures:\n - name: edad\n   type: continuous\n" \
        b" - name: grupo\n   type: categorical\n"
paginas = {p + "pmlb/all_summary_stats.tsv": Respuesta(body=resumen),
           p + "datasets/uno/metadata.yaml": Respuesta(body=ficha),
           f: Respuesta(body=tsv, headers={"ETag": '"%s"' % hashlib.sha256(tsv).hexdigest()})}
s = PMLB(carpeta(), Http(carpeta(), Sesion(paginas)))
e = s.entries()
check([x.task for x in e] == ["classification", "regression"] and e[1].classes is None, "PMLB: fichas")
t = s.load(e[0])
check(len(t) == 80 and t.domain["grupo"].is_discrete and t.domain["edad"].is_continuous
      and s.details(e[0]).size == len(tsv), "PMLB: tipos de la ficha, gzip y huella")
check(s.details(e[0]).extra["about"] == "prueba", "PMLB: descripción")
RELLENO = "None yet. See our contributing guide to help us add one."
con = lambda texto: PMLB(carpeta(), Http(carpeta(), Sesion(
    {**paginas, p + "datasets/uno/metadata.yaml": Respuesta(body=texto)})))
check(con(ficha.replace(b"prueba", RELLENO.encode())).details(e[0]).extra["about"] == "",
      "PMLB: el texto de relleno no es una descripción")
check("about" not in con(b"a: [").details(e[0]).extra, "PMLB: una ficha rota no se enseña")
antigua = os.path.join(s.root, "downloads", "pmlb", "uno", "entry.json")
with open(antigua, encoding="utf-8") as g:
    guardada = json.load(g)
guardada["extra"]["about"] = RELLENO
with open(antigua, "w", encoding="utf-8") as g:
    json.dump(guardada, g)
n = len(s.http.session.pedidas)
check(s.download(e[0]).extra["about"] == "" and len(s.http.session.pedidas) == n,
      "PMLB: tampoco en lo que ya estaba descargado")
PLANTILLA = "**Author**:   \n**Source**: Unknown - Date unknown  \n**Please cite**:   \n\n"
check([description(x) for x in (RELLENO, " none yet ", PLANTILLA, "\n\n", None, "%%%%")] == [""] * 6,
      "rellenos de las tres fuentes")
check(all(description(x) == x.strip() for x in (
    PLANTILLA + "Pizza cutter", "Source: UCI", "None yet known cases of a rare disease " * 4,
    "Unknown fruits", "Author: Ana")), "una descripción de verdad se respeta, aunque sea corta")
paginas[f] = Respuesta(body=tsv, headers={"ETag": '"%s"' % ("0" * 64)})
lanza(SourceError, lambda: PMLB(carpeta(), Http(carpeta(), Sesion(paginas))).load(e[0]),
      "PMLB: huella distinta", "checksum")

# UCI
u = "https://archive.ics.uci.edu/api/"
csv = "ID,peso ,tipo,y,z\n" + "".join("%d,%d,%s,%d,0\n" % (i, i % 7, "ab"[i % 2], i % 3)
                                     for i in range(50))
v = lambda n, r, t: {"name": n, "role": r, "type": t}
paginas = {
    u + "datasets/list?filter=python": js({"data": [{"id": 5, "name": "cinco"}, {"id": 6, "name": "x"}]}),
    u + "dataset?id=5": js({"data": {
        "name": "cinco", "num_instances": 50, "num_features": 2, "tasks": ["Classification"],
        "has_missing_values": "no", "data_url": "https://archive.ics.uci.edu/static/5.csv",
        "variables": [v("ID", "ID", "Integer"), v("peso ", "Feature", "Integer"),
                      v("tipo", "Feature", "Categorical"), v("y", "Target", "Integer"),
                      v("z", "Target", "Integer")]}}),
    u + "dataset?id=6": js({"data": None}),
    "https://archive.ics.uci.edu/static/5.csv": Respuesta(body=csv.encode())}
s = UCI(carpeta(), Http(carpeta(), Sesion(paginas)))
e = s.entries()
check(e[0].extra["about"] == "", "UCI: sin resumen")
check(len(e) == 1 and e[0].licence == "CC BY 4.0", "UCI: una ficha rota no impide ver las demás")
t = s.load(e[0])
check([a.name for a in t.domain.attributes] == ["peso", "tipo"]
      and t.domain.class_var.name == "y" and len(t.domain.class_var.values) == 3,
      "UCI: papeles de las columnas")

# UCI por lotes, y un servidor que deja de contestar
def servidor(n, callados=()):
    ficha = lambda i: js({"data": {"name": "c%d" % i, "num_instances": 50, "num_features": 1,
                                   "tasks": ["Classification"], "variables": [
                                       v("a", "Feature", "Integer"), v("y", "Target", "Binary")]}})
    p = {u + "datasets/list?filter=python": js({"data": [{"id": i} for i in range(1, n + 1)]})}
    p.update((u + "dataset?id=%d" % i, requests.ConnectTimeout() if i in callados else ficha(i))
             for i in range(1, n + 1))
    return p


uci.BATCH_SECONDS, lotes, sitio = 0, [], carpeta()
s = UCI(sitio, Http(sitio, Sesion(servidor(12))))
e = s.entries(partial=lambda f, total: lotes.append((len(f), total)))
check(lotes == [(i, 12) for i in range(1, 13)] and len(e) == 12 and e.missing == 0,
      "UCI: las fichas llegan por lotes")

sitio = carpeta()
sesion = Sesion(servidor(60, range(11, 61)))
s = UCI(sitio, Http(sitio, sesion))
e = s.entries(should_stop=lambda: False)
check([x.id for x in e] == [str(i) for i in range(1, 11)] and e.missing == 50
      and len(sesion.pedidas) < 40, "UCI: si calla, no insiste con todas (%d peticiones)"
      % len(sesion.pedidas))
g = s.cached_entries()
check(len(g) == 10 and g.missing == 50, "UCI: lo recibido queda guardado y se sabe cuántas faltan")
sesion.paginas, sesion.pedidas = servidor(60), []
e = s.entries()
check(len(e) == 60 and e.missing == 0 and len(sesion.pedidas) == 50, "UCI: después pide solo el resto")
sesion.paginas = {u + "datasets/list?filter=python": requests.ReadTimeout()}
sesion.pedidas = []
lanza(SourceError, lambda: s.entries(refresh=True), "UCI: no contesta", "No connection")
check(len(sesion.pedidas) == http.UNANSWERED, "y no se insiste durante minutos")
sitio = carpeta()
check(UCI(sitio, Http(sitio)).cached_entries() is None, "UCI: sin nada guardado")


# parar mientras el servidor no contesta
class Lenta(Sesion):
    def request(self, *a, **k):
        suelta.wait(20)
        return super().request(*a, **k)


suelta, t0 = threading.Event(), time.monotonic()
lanza(Cancelled, lambda: Http(carpeta(), Lenta({})).text(u + "x", should_stop=lambda: True),
      "parar no espera al servidor")
sigue = iter([False, False, True])
lanza(Cancelled, lambda: Http(carpeta(), Lenta({})).text(
    u + "x", should_stop=lambda: next(sigue, True)), "tampoco con la petición ya hecha")
check(time.monotonic() - t0 < 3, "y es inmediato")
suelta.set()

# lectores
disperso = b"@relation r\n@attribute a numeric\n@attribute b {x,y}\n@attribute c numeric\n" \
           b"@attribute k {0,1}\n@data\n" + b"{0 5, 3 1}\n{1 y, 2 ?}\n{}\n" * 8
t = read_arff(disperso, "k", "classification")
check(t.X[0].tolist() == [5, 0, 0] and t.X[1, 1] == 1 and np.isnan(t.X[1, 2])
      and t.Y[:3].tolist() == [1, 0, 0], "ARFF disperso")
lanza(ReadError, lambda: read_arff(b"hola", "x", "regression"), "no es ARFF")
lanza(ReadError, lambda: read_arff(disperso, "zzz", "regression"), "objetivo que no está")
t = read_delimited(b"a,b,y\n" + b"".join(b"%d,%s,%d.0\n" % (i, b"NA" if i % 5 else b"", i % 2)
                                         for i in range(40)), "y", "classification")
check(t.domain.class_var.values == ("0", "1"), "clases numéricas sin decimales")
t = read_arff(("@relation r\n@attribute url {%s}\n@attribute a numeric\n@attribute y {0,1}\n@data\n"
               % ",".join("u%d" % i for i in range(300)) + "".join(
                   "u%d,%d,%d\n" % (i, i, i % 2) for i in range(300))).encode(), "y", "classification")
check([a.name for a in t.domain.attributes] == ["a"], "una categórica con un valor por fila se quita")
raros = "@relation r\n@attribute a numeric\n@attribute b numeric\n@data\n" + "1,tres\n2,3\n" * 9
t = read_arff(raros.encode("latin-1"), "b", "regression")
check(np.isnan(t.Y[0]) and t.Y[1] == 3, "un texto en una columna numérica es un desconocido")

# locales
d = carpeta()
with open(os.path.join(d, "uno.arff"), "wb") as fh:
    fh.write(ARFF)
with open(os.path.join(d, "dos.csv"), "w") as fh:
    fh.write("a,b,y\n" + "".join("%d.5,%d.25,%d\n" % (i, i * 2, i % 2) for i in range(30)))
for n in ("malo.pkl", ".oculto.csv", "nota.txt"):
    open(os.path.join(d, n), "w").close()
s = Folder(d, {"dos.csv": "a"})
e = s.entries()
check([x.id for x in e] == ["dos.csv", "uno.arff"], "carpeta: ni pickle, ni ocultos, ni otros")
check(s.load(e[0]).domain.class_var.name == "a" and s.load(e[1]).domain.class_var.name == "class"
      and Folder(d).load(e[0]).domain.class_var.name == "y", "carpeta: objetivo elegido o último")
lanza(SourceError, lambda: s.load(e[0].__class__("folder", "../x.csv", "x")), "carpeta: no se sale")
t = tabla(50, "c")
s = Tables([t])
check(s.load(s.entries()[0]) is t and s.entries()[0].task == "classification", "tablas de Orange")

for texto, estado in {"Public": "open", "CC BY 4.0": "open", "CC0: Public Domain": "open",
                      "CC BY-NC 4.0": "restricted", "CC BY-NC-SA 4.0": "restricted",
                      "CC BY-ND 4.0": "restricted", "Kaggle": "unknown", "": "unknown",
                      "Open Database License (ODbL)": "open", "GPL-2": "open"}.items():
    check(licence_status(texto) == estado, "licencia %r: %s" % (texto, estado))
fin()
