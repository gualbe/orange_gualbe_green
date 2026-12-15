# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Soporte multi-idioma (inglés / español) del add-on, sin dependencias de Qt.

* ``tr(key)`` devuelve la traducción de una cadena escrita en inglés.
* El idioma activo se persiste en ``~/.config/orange_gualbe_green/settings.json``
  y lo comparten todos los widgets.
* ``LocalizedMessage`` / ``LocalizedError`` permiten que el núcleo produzca
  mensajes que los widgets muestran en el idioma activo.
"""
import json
import locale
import os

LANGUAGES = ("en", "es")
LANGUAGE_NAMES = {"en": "English", "es": "Español"}
_state = {"lang": None}


def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "orange_gualbe_green", "settings.json")


def _default_language():
    try:
        loc = locale.getlocale()[0] or os.environ.get("LANG", "")
    except Exception:  # pylint: disable=broad-except
        loc = os.environ.get("LANG", "")
    return "es" if str(loc).lower().startswith("es") else "en"


def get_language():
    if _state["lang"] is None:
        lang = None
        try:
            with open(config_path(), encoding="utf-8") as f:
                lang = json.load(f).get("language")
        except (OSError, ValueError):
            lang = None
        _state["lang"] = lang if lang in LANGUAGES else _default_language()
        write_help_pref(_state["lang"])
    return _state["lang"]


def help_pref_path():
    """Fichero JS, dentro de la ayuda generada, que fija el idioma que muestra
    la documentación abierta con F1 / "?" (el visor de Orange no conserva
    localStorage entre sesiones y no admite parametros en la URL)."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "_help", "html", "_static", "lang_pref.js")


def write_help_pref(lang):
    path = help_pref_path()
    try:
        if os.path.isdir(os.path.dirname(path)):
            with open(path, "w", encoding="utf-8") as f:
                f.write('window.ORANGE_GUALBE_GREEN_LANG = "%s";\n' % lang)
    except OSError:
        pass


def set_language(lang, persist=True):
    if lang not in LANGUAGES:
        raise ValueError(lang)
    _state["lang"] = lang
    write_help_pref(lang)
    if persist:
        try:
            os.makedirs(os.path.dirname(config_path()), exist_ok=True)
            with open(config_path(), "w", encoding="utf-8") as f:
                json.dump({"language": lang}, f)
        except OSError:
            pass


_missing = set()


def tr(key):
    """Traduce ``key`` (texto en inglés) al idioma activo."""
    if get_language() == "es":
        value = ES.get(key)
        if value is None:
            _missing.add(key)
            return key
        return value
    return key


def missing_keys():
    return sorted(_missing)


class LocalizedMessage:
    """Mensaje con clave en inglés y argumentos de formato."""

    def __init__(self, key, *fmt):
        self.key = key
        self.fmt = fmt

    def __str__(self):
        return self.key.format(*self.fmt)

    def text(self):
        return tr(self.key).format(*self.fmt)

    def __repr__(self):
        return "LocalizedMessage(%r, %r)" % (self.key, self.fmt)


class LocalizedError(Exception):
    def __init__(self, key, *fmt):
        super().__init__(key.format(*fmt) if fmt else key)
        self.message = LocalizedMessage(key, *fmt)

    def text(self):
        return self.message.text()


def msg_text(m):
    """Texto traducido de un LocalizedMessage, LocalizedError o str."""
    if isinstance(m, (LocalizedMessage, LocalizedError)):
        return m.text()
    return tr(str(m))


def localized(value):
    """Texto en el idioma activo de un valor que puede ser un ``dict``
    ``{"en": ..., "es": ...}`` (textos de los algoritmos, que pueden venir de
    paquetes de terceros) o una cadena en inglés (se traduce con ``tr``)."""
    if value is None:
        return ""
    if isinstance(value, dict):
        lang = get_language()
        return value.get(lang) or value.get("en") or next(iter(value.values()), "")
    return tr(str(value))


# --------------------------------------------------------------------------
# Diccionario inglés -> español. Las claves son exactamente las cadenas usadas
# en el código (widgets y núcleo).
# --------------------------------------------------------------------------
ES = {
    "Cancelled.": "Cancelado.",
    # --- datos ------------------------------------------------------------------
    "The data needs exactly one target variable.":
        "Los datos necesitan una variable objetivo, y solo una.",
    "The data has no features.": "Los datos no tienen atributos.",
    "The data needs at least 10 rows with a known target.":
        "Los datos necesitan al menos 10 filas con el objetivo conocido.",
    "The target has a single value: there is nothing to learn.":
        "El objetivo tiene un solo valor: no hay nada que aprender.",
    # --- algoritmos -------------------------------------------------------------
    "Unknown algorithm: {}.": "Algoritmo desconocido: {}.",
    "The package {} is not installed.": "El paquete {} no está instalado.",
    "{} needs the package {}, which is not installed.":
        "{} necesita el paquete {}, que no está instalado.",
    "More than {} rows.": "Más de {} filas.",
    "More than {} encoded columns.": "Más de {} columnas codificadas.",
    "More than {} classes.": "Más de {} clases.",
    "The data does not fit in memory once encoded.":
        "Los datos, una vez codificados, no caben en la memoria.",
    # --- bases de conocimiento --------------------------------------------------
    "The file {} already exists.": "El archivo {} ya existe.",
    "The file {} does not exist.": "El archivo {} no existe.",
    "The file is larger than {} MB.": "El archivo ocupa más de {} MB.",
    "This file is not a knowledge base.": "Este archivo no es una base de conocimiento.",
    "This knowledge base needs a newer version of the add-on.":
        "Esta base de conocimiento necesita una versión más nueva del add-on.",
    "The knowledge base is incomplete.": "La base de conocimiento está incompleta.",
    "The knowledge base is damaged.": "La base de conocimiento está dañada.",
    "The knowledge base has unexpected contents: {}.":
        "La base de conocimiento tiene un contenido inesperado: {}.",
    "The knowledge base has values that are not valid.":
        "La base de conocimiento tiene valores no válidos.",
    "The knowledge bases have no results for this task.":
        "Las bases de conocimiento no tienen resultados para esta tarea.",
    # --- modelos ----------------------------------------------------------------
    "At least {} datasets with results are needed; there are {}.":
        "Hacen falta al menos {} conjuntos con resultados; hay {}.",
    "At least {} different families are needed; there are {}.":
        "Hacen falta al menos {} familias distintas; hay {}.",
    "At least two algorithms are needed.": "Hacen falta al menos dos algoritmos.",
    "The model has no results for the metric {}.":
        "El modelo no tiene resultados para la métrica {}.",
    "The model has no recommendations for this task.":
        "El modelo no tiene recomendaciones para esta tarea.",
    "This file is not a recommendation model.": "Este archivo no es un modelo de recomendación.",
    "The model file is damaged.": "El archivo del modelo está dañado.",
    "The model file is too large.": "El archivo del modelo es demasiado grande.",
    "This model needs a newer version of the add-on.":
        "Este modelo necesita una versión más nueva del add-on.",
    "This model was trained with other meta-features: train it again.":
        "Este modelo se entrenó con otras meta-características: vuelva a entrenarlo.",
    "Invalid name: {}.": "Nombre no válido: {}.",
    "The built-in knowledge base cannot be changed.":
        "La base de conocimiento de fábrica no se puede modificar.",
    "The built-in model cannot be changed.": "El modelo de fábrica no se puede modificar.",
    "The active version cannot be deleted: activate another one first.":
        "La versión activa no se puede borrar: active antes otra.",
    "The model {} cannot be read.": "El modelo {} no se puede leer.",
    "Version {} of the model {} does not exist.": "La versión {} del modelo {} no existe.",
    # --- fuentes ----------------------------------------------------------------
    "The address {} is not allowed.": "La dirección {} no está permitida.",
    "Too many redirects.": "Demasiadas redirecciones.",
    "The server answered with error {}.": "El servidor ha respondido con el error {}.",
    "No connection with {}.": "No hay conexión con {}.",
    "The connection was lost.": "Se ha perdido la conexión.",
    "The server sent an answer that cannot be read.":
        "El servidor ha enviado una respuesta que no se puede leer.",
    "The downloaded file does not match its checksum.":
        "El archivo descargado no coincide con su huella.",
    "The source gives no address for this dataset.":
        "La fuente no da ninguna dirección para este conjunto.",
    "The dataset does not say which column is the target.":
        "El conjunto no dice qué columna es el objetivo.",
    "The folder {} cannot be read.": "La carpeta {} no se puede leer.",
    # --- lectura ----------------------------------------------------------------
    "The file is damaged.": "El archivo está dañado.",
    "The file takes more than {} MB once decompressed.":
        "El archivo ocupa más de {} MB una vez descomprimido.",
    "This is not an ARFF file.": "Este archivo no es ARFF.",
    "The ARFF header cannot be read: {}.": "La cabecera ARFF no se puede leer: {}.",
    "The file cannot be read: {}.": "El archivo no se puede leer: {}.",
    "The data is too large: more than {} cells.":
        "Los datos son demasiado grandes: más de {} celdas.",
    "The target column {} is not in the file.": "La columna objetivo {} no está en el archivo.",
    "The target column {} is text.": "La columna objetivo {} es texto.",
    "The target has too many different values to be a class.":
        "El objetivo tiene demasiados valores distintos para ser una clase.",
    "The file has no features that can be used.":
        "El archivo no tiene atributos que se puedan usar.",
    "The task of the dataset is unknown.": "No se sabe cuál es la tarea del conjunto.",
}
