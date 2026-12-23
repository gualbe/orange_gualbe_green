# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lo que comparten los widgets: el almacén, sus avisos y los tipos de señal."""
from AnyQt.QtCore import QObject, Signal

from orangewidget.utils.signals import PartialSummary, summarize

from .. import api
from ..i18n import tr


class StoreBus(QObject):
    """Avisa a los widgets abiertos de que han cambiado los modelos o las bases."""
    models = Signal()
    knowledge = Signal()


bus = StoreBus()
_speed = {}


def store():
    return api.Store()


def speed():
    """Velocidad de este ordenador. Se mide una vez por sesión (unos 0,2 s): en un hilo."""
    if "value" not in _speed:
        _speed["value"] = api.measure_speed()
    return _speed["value"]


def active_model():
    """``ModelInUse`` del modelo activo del almacén."""
    s = store()
    ref = s.active()
    if ref is None:
        raise api.ModelError("There is no recommendation model.")
    return load_model(ref.model, ref.version)


def load_model(key, version=None):
    s = store()
    about = s.about(key)
    version = version or about["active"]
    return api.ModelInUse(s.load_model(key, version), key, model_name(about), version)


def model_name(about):
    return tr("Built-in model") if about.get("factory") else about["name"]


def base_name(key, summary):
    return tr("Built-in base") if key == "factory" else summary["name"]


@summarize.register(api.DatasetSelection)
def _(value):
    return PartialSummary(len(value), tr("Datasets: {}").format(len(value)))


@summarize.register(api.KnowledgeRef)
def _(value):
    return PartialSummary(value.name, value.name)


@summarize.register(api.ModelInUse)
def _(value):
    return PartialSummary(value.label, value.label)


@summarize.register(api.Advice)
def _(value):
    return PartialSummary(value.data_name or tr("Yes"), value.model.label)
