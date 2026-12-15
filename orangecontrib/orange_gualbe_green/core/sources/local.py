# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Fuentes sin red: una carpeta del ordenador y las tablas de un flujo de Orange."""
import hashlib
import os
from dataclasses import replace

from ..dataset import CLASSIFICATION, REGRESSION
from ..similarity import fingerprint
from .base import Entry, Source, SourceError

EXTENSIONS = (".csv", ".tsv", ".tab", ".arff", ".xlsx")      # nunca .pkl: ejecuta código


class Folder(Source):
    """Los archivos de datos de una carpeta, sin entrar en las subcarpetas."""
    key = "folder"
    name = "Folder"
    online = False

    def __init__(self, path, targets=None):
        super().__init__(path)
        self.path = path
        self.targets = dict(targets or {})       # archivo -> columna objetivo

    def entries(self, refresh=False, progress=None, should_stop=None):
        try:
            names = sorted(os.listdir(self.path))
        except OSError as e:
            raise SourceError("The folder {} cannot be read.", self.path) from e
        out = []
        for n in names:
            full = os.path.join(self.path, n)
            if n.lower().endswith(EXTENSIONS) and not n.startswith(".") and os.path.isfile(full):
                out.append(Entry("folder", n, os.path.splitext(n)[0], size=os.path.getsize(full),
                                 page=full))
        return out

    def is_downloaded(self, entry):
        return True

    def download(self, entry, *_, **__):
        return entry

    def load(self, entry, *_, **__):
        if os.path.basename(entry.id) != entry.id:
            raise SourceError("Invalid name: {}.", entry.id[:80])
        return read_file(os.path.join(self.path, entry.id), self.targets.get(entry.id))


def read_file(path, target=None):
    """Tabla de un archivo. Sin objetivo indicado ni declarado, se usa la última columna."""
    name = os.path.splitext(os.path.basename(path))[0]
    if path.lower().endswith(".arff"):
        from .readers import parse_header, read_arff, read_bytes
        data = read_bytes(path)
        attributes, _ = parse_header(data.decode("utf-8", "replace"))
        goal = target or attributes[-1][0]
        kind = dict((a[0], a[1]) for a in attributes).get(goal)
        return read_arff(data, goal, REGRESSION if kind == "numeric" else CLASSIFICATION, (),
                         name)
    from Orange.data import Domain, Table
    table = Table.from_file(path)
    table.name = name
    domain = table.domain
    if target is None and len(domain.class_vars) == 1:
        return table
    if target is None:
        if not domain.attributes:
            raise SourceError("The file has no features that can be used.")
        goal = domain.class_vars[0] if domain.class_vars else domain.attributes[-1]
    else:
        if target not in domain:
            raise SourceError("The target column {} is not in the file.", target)
        goal = domain[target]
    if not (goal.is_discrete or goal.is_continuous):
        raise SourceError("The target column {} is text.", goal.name)
    others = [a for a in (*domain.attributes, *domain.class_vars) if a is not goal]
    out = table.transform(Domain(others, goal))
    out.name = name
    return out


class Tables(Source):
    """Tablas que ya están en Orange."""
    key = "table"
    name = "Orange"
    online = False

    def __init__(self, tables=()):
        super().__init__("")
        self._tables = {}
        for t in tables:
            self.add(t)

    def add(self, table):
        key = hashlib.sha256((fingerprint(table) + table.name).encode()).hexdigest()[:16] \
            if table.domain.class_vars else "%x" % id(table)
        self._tables[key] = table
        return key

    def entries(self, refresh=False, progress=None, should_stop=None):
        out = []
        for key, t in self._tables.items():
            v = t.domain.class_var
            out.append(Entry(
                "table", key, t.name or "data",
                None if v is None else CLASSIFICATION if v.is_discrete else REGRESSION,
                len(t), len(t.domain.attributes),
                len(v.values) if v is not None and v.is_discrete else None,
                sum(a.is_discrete for a in t.domain.attributes)))
        return out

    def is_downloaded(self, entry):
        return True

    def download(self, entry, *_, **__):
        return replace(entry)

    def load(self, entry, *_, **__):
        return self._tables[entry.id]
