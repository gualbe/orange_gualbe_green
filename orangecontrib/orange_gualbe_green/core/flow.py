# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lo que viaja entre los widgets. Sin Qt: también sirve desde un script."""
from dataclasses import dataclass, field

import numpy as np

from .algorithms import Profile, algorithms, get
from .dataset import prepare
from .metafeatures import extract
from .recommender import ModelError, rank


@dataclass
class DatasetSelection:
    """Conjuntos elegidos en el catálogo. Se descargan cuando hacen falta."""
    source: object                 # Source
    entries: list

    def __len__(self):
        return len(self.entries)

    def items(self, **kwargs):
        """``Item`` para ``experiments.run``."""
        from .sources import item
        return [item(self.source, e, **kwargs) for e in self.entries]


@dataclass(frozen=True)
class KnowledgeRef:
    """Una base del almacén. Quien la usa la abre y la cierra."""
    key: str
    name: str


@dataclass
class ModelInUse:
    """Un modelo de recomendación con el nombre y la versión con que se guardó."""
    recommender: object            # Recommender
    model: str
    name: str
    version: int

    @property
    def label(self):
        return "%s · v%d" % (self.name, self.version)


@dataclass
class Advice:
    """Recomendación de un modelo para una tabla, que se puede volver a ordenar.

    ``speed``: velocidad del ordenador; los segundos de ``recommend`` son ya los suyos.
    """
    model: ModelInUse
    task: str
    data_name: str
    meta: object                   # MetaFeatures
    profile: Profile
    original_rows: int
    speed: float = 1.0
    refused: dict = field(default_factory=dict)      # clave -> motivo

    @classmethod
    def of(cls, table, model, speed=1.0):
        ready = prepare(table)
        if ready.task not in model.recommender.tasks:
            raise ModelError("The model has no recommendations for this task.")
        keys = model.recommender.tasks[ready.task].data.feature_keys
        profile = Profile.of(ready.table)
        meta = extract(ready.table, landmarks=any(k.startswith("mark_") for k in keys))
        refused = {a.key: a.refusal(profile) for a in algorithms(ready.task, baselines=False)}
        return cls(model, ready.task, table.name, meta, profile, ready.original_rows, speed,
                   {k: v for k, v in refused.items() if v is not None})

    @property
    def task_model(self):
        return self.model.recommender.tasks[self.task]

    @property
    def metrics(self):
        """Métricas con resultados en el modelo, la principal primero."""
        return tuple(self.task_model.data.quality)

    def recommend(self, metric=None, time_weight=0.0):
        out = self.task_model.recommend(self.meta, metric, time_weight, tuple(self.refused))
        for c in out.candidates:
            c.seconds /= self.speed
        return out

    def seconds(self):
        """CPU prevista de un entrenamiento con su predicción: ``{clave: segundos}``."""
        return {c.algorithm: c.seconds for c in self.recommend().candidates}

    def learner(self, key):
        return get(self.task, key).learner()


def position(task_model, meta):
    """Sitio de un conjunto entre los de la base: ``{clave: percentil de 0 a 1}``."""
    x = meta.vector(task_model.data.feature_keys)
    out = {}
    for j, key in enumerate(task_model.data.feature_keys):
        column = task_model.data.features[:, j]
        column = column[np.isfinite(column)]
        out[key] = float(((column < x[j]).sum() + .5 * (column == x[j]).sum()) / len(column)) \
            if len(column) and np.isfinite(x[j]) else float("nan")
    return out


def project(task_model, meta=None):
    """Mapa de la base en dos dimensiones y el sitio del conjunto nuevo.

    Componentes principales de las meta-características estandarizadas y recortadas.
    Devuelve ``(puntos, punto nuevo o None, parte de la varianza)``.
    """
    from .threads import one_thread
    z = np.clip(task_model.z, -4, 4)
    middle = z.mean(0)
    with one_thread():
        _, s, v = np.linalg.svd(z - middle, full_matrices=False)
    points = (z - middle) @ v[:2].T
    new = None
    if meta is not None:
        x = task_model.fill_missing(meta.vector(task_model.data.feature_keys))
        new = (np.clip((x - task_model.center) / task_model.spread, -4, 4) - middle) @ v[:2].T
        new = new[0]
    return points, new, float((s[:2] ** 2).sum() / max((s ** 2).sum(), 1e-12))


__all__ = ["Advice", "DatasetSelection", "KnowledgeRef", "ModelInUse", "position", "project",
           "rank"]
