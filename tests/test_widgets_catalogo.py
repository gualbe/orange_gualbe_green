# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Dataset Catalog y Knowledge Base: elegir, descargar, medir, parar y gestionar bases."""
from _util import carpeta, check, fin, tabla
from _qt import abre, cierra, espera, eventos, mensajes

import os
import shutil
import socket
import threading
import time

from orangecontrib.orange_gualbe_green import api
from orangecontrib.orange_gualbe_green.core.cancel import Cancelled
from orangecontrib.orange_gualbe_green.core.sources import SourceError, http
from orangecontrib.orange_gualbe_green.core.sources.base import Listing
from orangecontrib.orange_gualbe_green.widgets import owknowledgebase as kb
from orangecontrib.orange_gualbe_green.widgets._shared import store
from orangecontrib.orange_gualbe_green.widgets.owdatasetcatalog import OWDatasetCatalog



def sin_red(*_, **__):
    raise ConnectionRefusedError("sin red")


http._sleep = lambda s, stop: None

# - catálogo recomendado, sin red -
w, out = abre(OWDatasetCatalog)
espera(w)
check(len(w.entries) == 387 and len(w.table.rows_model.rows) == 387 and not mensajes(w),
      "los recomendados se ven sin red")
w.search_edit.setText("wine")
n = len(w.shown())
check(0 < n < 20 and all("wine" in e.name.lower() for e in w.shown()), "buscar: %d" % n)
w.search_edit.setText("")
w.task_combo.setCurrentIndex(w.task_combo.findData("regression"))
w.task_combo.activated.emit(w.task_combo.currentIndex())
w._filter_set("max_rows", 1000)
check(all(e.task == "regression" and e.rows <= 1000 for e in w.shown()), "filtrar")
dos = [e.key for e in w.shown()[:2]]
w.table.select_keys(dos)
eventos()
check(set(w.chosen) == set(dos) and len(out["chosen"]) == 2 and out.get("data") is None,
      "la selección sale aunque no esté descargada")
w._filter_set("task_filter", "classification")
check(set(w.chosen) == set(dos) and len(out["chosen"]) == 2, "lo elegido que se esconde sigue")
otro = w.shown()[0].key
w.table.select_keys([otro])
eventos()
check(set(w.chosen) == {*dos, otro} and len(out["chosen"]) == 3, "y se le suman otros")
w._choose_none()
check(out["chosen"] is None and not w.chosen, "no elegir ninguno")
w._filter_set("task_filter", "")
w._filter_set("max_rows", 0)

# las fuentes con red solo enseñan lo guardado
w.source_key = "openml"
w._source_changed()
espera(w)
check(not w.entries and not w.listed and "Get the list" in w.count_label.text()
      and not mensajes(w), "OpenML sin listado: lo pide el usuario")
abrir, socket.socket.connect = socket.socket.connect, sin_red
w.get_list()
espera(w)
socket.socket.connect = abrir
check(w.Error.failure.is_shown(), "sin conexión, un mensaje: %s" % mensajes(w))


# - un listado que llega por lotes y se corta -
class PorLotes(api.Tables):
    key, name, online, by_batches = "uci", "UCI", True, True
    faltan, sigue = 1, threading.Event()

    def cached_entries(self, should_stop=None):
        return None

    def is_downloaded(self, e):
        return False

    def entries(self, refresh=False, progress=None, should_stop=None, partial=None):
        pedido.append(refresh)
        todas = Listing(super().entries())
        partial(todas[:1], 3)
        while not self.sigue.wait(.01):
            if should_stop():
                raise Cancelled()
        out = Listing(todas[:3 - self.faltan])
        out.missing = self.faltan
        return out


pedido, fuente = [], PorLotes([tabla(50 + i, semilla=i) for i in range(3)])
w._online = {"uci": fuente}
w.source_key = "uci"
w._source_changed()
espera(w)
w.get_list()
check("Waiting for UCI" in w.count_label.text(), "dice que espera a la fuente")
fin_ = time.monotonic() + 10
while not w.entries and time.monotonic() < fin_:
    eventos(1)
check(len(w.table.rows_model.rows) == 1 and w.task is not None
      and "1 of 3" in w.count_label.text(), "el primer lote se ve: %s" % w.count_label.text())
w.table.selectAll()
eventos()
check(len(out["chosen"]) == 1 and w.task is not None, "y se puede elegir sin parar la lectura")
w.stop_button.click()
eventos()
check(w.task is None and len(w.entries) == 1 and w.missing == 2
      and w.list_button.text() == "Get the rest", "al parar queda lo leído")
fuente.sigue.set()
w.get_list()
espera(w)
check(len(w.entries) == 2 and "stopped answering" in " ".join(mensajes(w))
      and "1 missing" in w.count_label.text() and not pedido[-1], "avisa de lo que falta")
fuente.faltan = 0
w.get_list()
espera(w)
check(len(w.entries) == 3 and not mensajes(w) and not pedido[-1]
      and w.list_button.text() == "Update the list", "y luego se completa")
w.get_list()
espera(w)
check(pedido[-1] and len(w.entries) == 3, "actualizar sí pregunta todo otra vez")
w._choose_none()
w.source_key = "openml"


# - una fuente que falla a medias -
class Falsa(api.Tables):
    """Como una fuente con red: hay que descargar, y un conjunto falla."""
    key, online = "openml", True

    def __init__(self, tablas):
        super().__init__(tablas)
        self.hechas = set()

    def cached_entries(self, should_stop=None):
        return self.entries()

    def is_downloaded(self, e):
        return e.key in self.hechas

    def download(self, e, max_mb=0, progress=None, should_stop=None):
        if e.name == "rota":
            raise SourceError("The connection was lost.")
        if progress:
            progress(1, 2)
        self.hechas.add(e.key)
        return e

    def load(self, e, *args, **kwargs):
        return super().load(self.download(e))


tablas = [tabla(80, semilla=1), tabla(90, "r", semilla=2), tabla(70, semilla=3)]
for t, nombre in zip(tablas, ("uno", "dos", "rota")):
    t.name = nombre
w._online = {"openml": Falsa(tablas)}
w._source_changed()
espera(w)
check([e.name for e in w.table.rows_model.rows] == ["uno", "dos", "rota"], "listado guardado")
w.table.selectAll()
eventos()
check(w.get_button.isEnabled() and out["data"] is None, "aún no hay nada que abrir")
w.download()
espera(w)
check(out["data"] is not None and out["data"].name == "uno" and len(out["data"]) == 80,
      "tras descargar sale la primera")
check("rota" in " ".join(mensajes(w)) and len(w.downloaded) == 2, "el fallo no para lo demás")
w.table.select_keys([w.entries[1].key])
eventos()
espera(w)
check(out["data"].name == "dos" and len(out["chosen"]) == 1, "elegir otra ya descargada la abre")
# la ficha: lo que cuenta la fuente, y qué se dice si no cuenta nada
for extra, esperado in (({}, None), ({"about": ""}, "The source gives no description."),
                        ({"about": "Datos <de> prueba"}, "Datos &lt;de&gt; prueba")):
    w._current().extra.clear()
    w._current().extra.update(extra)
    w._show_details()
    check((esperado or "") in w.details.text()
          and ("no description" in w.details.text()) == (extra == {"about": ""}),
          "descripción: %s" % (esperado or "nada, si aún no se ha pedido"))
ajustes = w.settingsHandler.pack_data(w)
seleccion = out["chosen"]
cierra(w)
w, out = abre(OWDatasetCatalog, {**ajustes, "source_key": "folder", "folder_path": carpeta()})
tablas[0].save(os.path.join(w.folder_path, "mia.tab"))
w._source_changed()
espera(w)
check([e.name for e in w.entries] == ["mia"], "una carpeta")
w.table.selectAll()
eventos()
espera(w)
check(out["data"] is not None and len(out["data"]) == 80, "se abre sola: no hay que descargar")
cierra(w)

# - bases -
original = api.run
api.run = lambda base, items, config, **k: original(
    base, items, api.Config(idle_wait=1, folds=3, repeats=1, attempts=1, max_rows=config.max_rows),
    only={"tree", "naive_bayes", "ridge"}, **k)
w, out = abre(kb.OWKnowledgeBase)
eventos()
w.read()
check(w.factory and len(w.table.rows_model.rows) == 387 and len(out["datasets"]) == 387
      and len(out["results"]) == 4906, "la base de fábrica")
check(out["base"].key == "factory" and not w.run_button.isEnabled()
      and not w.remove_button.isEnabled(), "que no se toca")
filas = {(r["task"], r["algorithm"]): r for r in w.algorithms.rows_model.rows}
check(filas["classification", "catboost"]["failed"] and len(filas) == 23, "fallos con su causa")
w.create_base("Mía")
check(w.base_key == "mia" and out["base"].name == "Mía" and out["datasets"] is None, "crear")
w.set_chosen(api.DatasetSelection(seleccion.source, seleccion.source.entries()))
w.insert_data(0, tabla(60, semilla=9))
w.handleNewSignals()
check(w.connected() == 4 and w.run_button.isEnabled(), "conjuntos conectados")
w.measure_all()
check(not w.run_button.isEnabled() and w.stop_button.isEnabled(), "midiendo")
espera(w)
check(len(out["datasets"]) == 3 and len(out["results"]) >= 6, "medidos los que se pueden: %s" %
      w.progress_note.text())
check("rota" in " ".join(mensajes(w)), "y se dice cuál no: %s" % mensajes(w))
w.set_chosen(None)
w.handleNewSignals()
w.measure_all()
espera(w)
check("Nothing to measure" in w.progress_note.text(), "lo medido no se repite")
w.insert_data(1, tabla(3000, semilla=11))
w.handleNewSignals()
w.measure_all()
w.stop()
check(w.task is None and "Stopped" in w.progress_note.text(), "parar")
w.table.select_keys([w.table.rows_model.rows[0]["id"]])
w.set_family("la mía")
check("la mía" in [d["family"] for d in w.content["datasets"]], "cambiar de familia")
antes = len(w.content["datasets"])
w.copy("Copia")
w.remove_chosen() if w.table.selected() else None
w.table.select_keys([w.table.rows_model.rows[0]["id"]])
w.remove_chosen()
check(len(w.content["datasets"]) < antes and w.base_key == "copia", "copiar y quitar")
w.merge("mia")
check(len(w.content["datasets"]) == antes, "unir")
w.rename("Otra")
check(w.base_combo.currentText() == "Otra", "renombrar")
ruta = os.path.join(carpeta(), "e.greenkb")
w.export(ruta)
w.import_file(ruta)
check(w.base_key not in ("copia", "mia") and len(w.content["datasets"]) == antes,
      "exportar e importar")
with open(ruta, "wb") as f:
    f.write(b"nada")
w.import_file(ruta)
check(w.Error.failure.is_shown() and len(store().knowledge_bases()) == 4, "archivo ajeno que no vale")
w.delete()
check(w.factory and len(store().knowledge_bases()) == 3, "borrar vuelve a la de fábrica")
w.choose("mia")
shutil.copy(ruta, store()._knowledge_path("mia"))
w.read()
check(w.Error.failure.is_shown() and out["base"] is None, "una base dañada: %s" % mensajes(w))
for i in range(4):
    w.tabs.setCurrentIndex(i)
    eventos()
w.choose("factory")
w.tabs.setCurrentIndex(3)
check(not w.Error.active, "y se puede volver a otra")
cierra(w)
fin()
