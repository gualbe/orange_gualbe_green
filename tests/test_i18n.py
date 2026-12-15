# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Todos los mensajes del motor están en inglés y en español."""
from _util import check, fin

import ast
import os
import re

from orangecontrib.orange_gualbe_green import i18n

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "orangecontrib",
                    "orange_gualbe_green")
NOMBRES = {"tr", "LocalizedMessage", "LocalizedError", "DatasetError", "ModelError", "StoreError",
           "KnowledgeError", "SourceError", "ReadError"}


def claves():
    for base, _, files in os.walk(RAIZ):
        for f in files:
            if f.endswith(".py") and f != "i18n.py":
                with open(os.path.join(base, f), encoding="utf-8") as fh:
                    arbol = ast.parse(fh.read())
                for n in ast.walk(arbol):
                    if isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant):
                        nombre = getattr(n.func, "id", getattr(n.func, "attr", ""))
                        if nombre in NOMBRES and isinstance(n.args[0].value, str):
                            yield n.args[0].value, len(n.args) - 1, f


usadas = list(claves())
check(len(usadas) > 40, "%d mensajes" % len(usadas))
for k, n, f in usadas:
    es = i18n.ES.get(k)
    if es is None or len(re.findall("{}", k)) != n or len(re.findall("{}", es)) != n:
        check(False, "%s: %r" % (f, k))
sobran = set(i18n.ES) - {k for k, _, _ in usadas} - {"Cancelled."}
check(not sobran, "sin traducciones de más %s" % sorted(sobran))
i18n.set_language("es", persist=False)
check(str(i18n.LocalizedError("Unknown algorithm: {}.", "x")) == "Unknown algorithm: x."
      and i18n.LocalizedError("Unknown algorithm: {}.", "x").text() == "Algoritmo desconocido: x.",
      "el mismo error en los dos idiomas")
fin()
