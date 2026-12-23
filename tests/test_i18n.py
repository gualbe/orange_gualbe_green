# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Todos los mensajes del motor están en inglés y en español."""
from _util import check, fin

import re

from _claves_i18n import claves
from orangecontrib.orange_gualbe_green import i18n
from orangecontrib.orange_gualbe_green.core.algorithms import algorithms

usadas = claves()
check(len(usadas) > 300, "%d textos" % len(usadas))
nombres = {a.name for t in ("classification", "regression") for a in algorithms(t)}
for k, f in {**usadas, **dict.fromkeys(nombres, "algorithms.py")}.items():
    es = i18n.ES.get(k)
    huecos = [len(re.findall("{}", x or "")) for x in (k, es)]
    if es is None or huecos[0] != huecos[1]:
        check(False, "%s: %r" % (f, k))
sobran = set(i18n.ES) - set(usadas) - nombres - {"Cancelled."}
check(not sobran, "sin traducciones de más %s" % sorted(sobran))
raras = [k for k, v in i18n.ES.items() if k.count("<b>") != v.count("<b>")
         or k.count("</b>") != v.count("</b>") or k.endswith(".") != v.endswith(".")
         or k.endswith("…") != v.endswith("…") or k.endswith(":") != v.endswith(":")]
check(not raras, "mismas marcas y puntuación %s" % raras)
i18n.set_language("es", persist=False)
check(str(i18n.LocalizedError("Unknown algorithm: {}.", "x")) == "Unknown algorithm: x."
      and i18n.LocalizedError("Unknown algorithm: {}.", "x").text() == "Algoritmo desconocido: x.",
      "el mismo error en los dos idiomas")
fin()
