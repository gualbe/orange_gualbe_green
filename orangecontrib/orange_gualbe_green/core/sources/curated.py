# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Los conjuntos de la base de fábrica: revisados uno a uno y con su licencia.

El listado sale de la propia base, así que verlo no necesita red. Las fichas conservan su
fuente de origen (OpenML, PMLB o UCI), que es quien los descarga.
"""
import os
from dataclasses import replace

from .base import Entry, Source

FACTORY_BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "factory", "knowledge.greenkb")


class Curated(Source):
    key = "curated"
    name = "Recommended"

    def __init__(self, sources, path=FACTORY_BASE):
        super().__init__(next(iter(sources.values())).root)
        self.sources, self.path = sources, path

    def entries(self, refresh=False, progress=None, should_stop=None):
        from ..knowledge import KnowledgeBase
        out = []
        with KnowledgeBase.open(self.path, read_only=True) as base:
            for d in base.datasets():
                info, meta = d["info"], base.features(d["id"]).values
                out.append(Entry(
                    info["source"], info["id"], d["name"], d["task"], d["original_rows"],
                    d["columns"], d["classes"] or None,
                    round(meta["discrete_share"] * d["columns"]), meta["missing_share"],
                    licence=info.get("licence", ""), page=info.get("page", ""),
                    family=d["family"], suites=("curated",)))
        return sorted(out, key=lambda e: e.name.lower())

    def _origin(self, entry, should_stop=None):
        source = self.sources[entry.source]
        if entry.source == "uci" and "targets" not in entry.extra:
            # la dirección y las columnas de UCI están en su ficha, no en la base
            found = source._entry(entry.id, should_stop=should_stop)
            entry = replace(found, name=entry.name, family=entry.family, task=entry.task)
        return source, entry

    def details(self, entry, should_stop=None):
        source, entry = self._origin(entry, should_stop)
        return source.details(entry, should_stop)

    def is_downloaded(self, entry):
        return self.sources[entry.source].is_downloaded(entry)

    def download(self, entry, *args, should_stop=None, **kwargs):
        if self.is_downloaded(entry):          # sin red si ya está
            return self.sources[entry.source].download(entry, *args, should_stop=should_stop,
                                                       **kwargs)
        source, entry = self._origin(entry, should_stop)
        return source.download(entry, *args, should_stop=should_stop, **kwargs)

    def load(self, entry, *args, should_stop=None, **kwargs):
        found = self.download(entry, *args, should_stop=should_stop, **kwargs)
        return self.sources[entry.source].load(found, *args, should_stop=should_stop, **kwargs)

    def forget(self, entry):
        self.sources[entry.source].forget(entry)
