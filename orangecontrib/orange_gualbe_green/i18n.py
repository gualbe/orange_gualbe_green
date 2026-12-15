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
}
