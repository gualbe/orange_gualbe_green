# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lo común de los tests de los widgets: aplicación sin pantalla, esperas y salidas."""
import time

import _util  # noqa: F401  (aísla ajustes, idioma y almacén)

import socket

from AnyQt.QtCore import QEvent
from AnyQt.QtWidgets import QApplication

app = QApplication.instance() or QApplication([])


def prohibido(*_, **__):
    raise AssertionError("el test ha intentado usar la red")


socket.socket.connect = prohibido


def eventos(n=5):
    for _ in range(n):
        app.processEvents()


def espera(w, segundos=120):
    """Hasta que el widget no tenga tareas, ni siquiera las que lanza al acabar otra."""
    fin = time.monotonic() + segundos
    quieto = 0
    while time.monotonic() < fin and quieto < 5:
        eventos(1)
        quieto = 0 if w.task is not None else quieto + 1
        time.sleep(.005)
    return w.task is None


def abre(cls, ajustes=None, **entradas):
    """Widget nuevo y un diccionario con lo último que ha enviado por cada salida."""
    w = cls.__new__(cls, stored_settings=ajustes) if ajustes else cls.__new__(cls)
    salidas = {}
    w.__init__()
    for nombre, _ in vars(cls.Outputs).items():
        if nombre.startswith("_"):
            continue
        canal = getattr(w.Outputs, nombre)
        canal.send = lambda valor, *a, nombre=nombre, **k: salidas.__setitem__(nombre, valor)
    return w, salidas


def mensajes(w):
    return [str(m) for g in w.message_groups for m in g.active]


def cierra(*widgets):
    for w in widgets:
        w.onDeleteWidget()
        w.deleteLater()
    # fuera de un bucle de eventos, processEvents no atiende los borrados diferidos
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    eventos()
