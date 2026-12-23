# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Fuentes de conjuntos de datos: OpenML, PMLB, UCI, una carpeta o tablas de Orange."""
import os

from .base import (Entry, Filter, Source, item, licence_status, provenance,  # noqa: F401
                   search)
from .curated import Curated  # noqa: F401
from .http import Http, SourceError  # noqa: F401
from .local import Folder, Tables, read_file  # noqa: F401
from .openml import SUITES, OpenML  # noqa: F401
from .pmlb import PMLB  # noqa: F401
from .readers import ReadError  # noqa: F401
from .uci import UCI  # noqa: F401


def online_sources(root):
    """Las fuentes con red, con su caché dentro de la carpeta del add-on."""
    http = Http(os.path.join(root, "cache"))
    return {s.key: s(root, http) for s in (OpenML, PMLB, UCI)}
