# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
# Configuración de Sphinx para la ayuda nativa de los widgets (F1 / "?").
# Se genera dentro del paquete:
#   python -m sphinx -b html doc orangecontrib/orange_gualbe_green/_help/html
# Ayuda bilingüe en una sola compilación: contenedores .. container:: lang-en /
# lang-es y _static/lang.js (botones, ?lang= y preferencia de los widgets).
project = "orange_gualbe_green"
author = "Gualberto Asencio Cortés"
copyright = "2026, Gualberto Asencio Cortés. GPL-3.0-or-later"
extensions = []
exclude_patterns = ["_build", "build"]
html_theme = "alabaster"
language = "en"
html_static_path = ["_static"]
html_css_files = ["lang.css"]
html_js_files = ["lang_pref.js", "lang.js"]
html_theme_options = {"nosidebar": True, "page_width": "1100px"}
