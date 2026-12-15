# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""De una tabla de Orange a los datos que se miden, siempre igual.

El mismo camino sirve para crear la base de conocimiento y para recomendar: si no, las
meta-características de un mismo conjunto saldrían distintas en cada sitio.
"""
from dataclasses import dataclass, field

import numpy as np
from Orange.data import Domain, Table

from ..i18n import LocalizedError

CLASSIFICATION = "classification"
REGRESSION = "regression"
TASKS = (CLASSIFICATION, REGRESSION)


class DatasetError(LocalizedError):
    """El conjunto no sirve para medir ni para recomendar (el mensaje dice por qué)."""


def task_of(table):
    """Tarea de la tabla según su variable objetivo."""
    if table is None or len(table.domain.class_vars) != 1:
        raise DatasetError("The data needs exactly one target variable.")
    return CLASSIFICATION if table.domain.class_var.is_discrete else REGRESSION


def target(table):
    """Objetivo como vector denso de float64 (NaN = desconocido)."""
    y = table.Y
    if hasattr(y, "toarray"):
        y = y.toarray()
    y = np.asarray(y, dtype=float).reshape(-1)
    if not np.isfinite(y).all():
        y = np.where(np.isfinite(y), y, np.nan)
    return y


def sample_rows(n, size, seed=0):
    """``size`` filas de ``n``, ordenadas, sin repetir y siempre las mismas.

    ``RandomState`` y no ``Generator``: numpy garantiza que su secuencia no cambia entre
    versiones, y de eso depende que dos ordenadores den las mismas meta-características.
    """
    if n <= size:
        return None
    rs = np.random.RandomState(seed)
    if n <= 4_000_000:
        return np.sort(rs.permutation(n)[:size])
    found = np.unique(rs.randint(0, n, size=int(size * 1.1) + 16, dtype=np.int64))
    if len(found) > size:
        found = np.sort(found[rs.permutation(len(found))[:size]])
    return found


def stratified_sample(y, size, seed=0):
    """Muestra de filas que respeta las proporciones de clase y deja al menos 5 por clase."""
    n = len(y)
    if n <= size:
        return None
    rs = np.random.RandomState(seed)
    order = rs.permutation(n)
    codes, counts = np.unique(y, return_counts=True)
    quota = np.minimum(counts, np.maximum(np.round(counts * size / n).astype(int), 5))
    labels = np.searchsorted(codes, y[order])
    by_class = np.argsort(labels, kind="stable")
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    position = np.arange(n) - np.repeat(starts, counts)
    keep = position < np.repeat(quota, counts)
    return np.sort(order[by_class[keep]])


@dataclass
class Prepared:
    """Conjunto listo para medir, con lo que se ha cambiado para llegar a él."""
    table: Table
    task: str
    original_rows: int
    notes: list = field(default_factory=list)   # pares (clave, número)

    def __len__(self):
        return len(self.table)


def prepare(table, max_rows=None, min_class_rows=1, seed=0):
    """Quita lo que no se puede medir y limita las filas. No imputa ni recodifica nada.

    * filas sin objetivo;
    * clases con menos de ``min_class_rows`` filas (no caben en la validación cruzada);
    * metas y pesos, que ningún algoritmo usa;
    * filas por encima de ``max_rows`` (estratificado en clasificación).
    """
    task = task_of(table)
    if not table.domain.attributes:
        raise DatasetError("The data has no features.")
    n = len(table)
    y = target(table)
    notes = []
    keep = ~np.isnan(y)
    if not keep.all():
        notes.append(("missing_target", int((~keep).sum())))
    if task == CLASSIFICATION and min_class_rows > 1 and keep.any():
        codes, counts = np.unique(y[keep], return_counts=True)
        rare = codes[counts < min_class_rows]
        if len(rare):
            mask = np.isin(y, rare)
            notes.append(("rare_classes", int(len(rare))))
            notes.append(("rare_class_rows", int(mask.sum())))
            keep &= ~mask
    rows = None if keep.all() else np.flatnonzero(keep)
    kept = y if rows is None else y[rows]
    if len(kept) < 10:
        raise DatasetError("The data needs at least 10 rows with a known target.")
    if kept.min() == kept.max():
        raise DatasetError("The target has a single value: there is nothing to learn.")
    if max_rows and len(kept) > max_rows:
        sel = (stratified_sample(kept, max_rows, seed) if task == CLASSIFICATION
               else sample_rows(len(kept), max_rows, seed))
        notes.append(("sampled_from", int(len(kept))))
        rows = sel if rows is None else rows[sel]
    domain = table.domain
    plain = Domain(domain.attributes, domain.class_var)
    x = table.X if rows is None else table.X[rows]
    out = Table.from_numpy(plain, x, (y if rows is None else y[rows]).reshape(-1, 1))
    out.name = table.name
    return Prepared(out, task, n, notes)


def encoded_columns(domain):
    """Columnas tras codificar las categóricas como indicadores (lo que ven los modelos)."""
    total = 0
    for a in domain.attributes:
        total += max(len(a.values) - 1, 1) if a.is_discrete else 1
    return total
