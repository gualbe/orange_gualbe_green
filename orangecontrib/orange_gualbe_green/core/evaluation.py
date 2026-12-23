# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Evaluación verde: entrena de verdad, mide, y compara con lo previsto y con probarlo todo."""
import os
import shutil
import tempfile
import weakref
from dataclasses import dataclass, field
from typing import Optional

from .algorithms import Profile, algorithms, get
from .dataset import prepare
from .experiments import Config, Item, run
from .knowledge import EXTENSION, KnowledgeBase
from .recommender import METRICS


@dataclass
class Measure:
    """Un algoritmo en el conjunto. Los segundos son de toda la validación cruzada."""
    algorithm: str
    status: str = "predicted"          # predicted | ok | timeout | memory | error… | refused
    cause: str = ""
    message: object = ""
    quality: dict = field(default_factory=dict)
    fit_seconds: Optional[float] = None        # CPU de un entrenamiento con su predicción
    cpu_seconds: Optional[float] = None
    wall_seconds: Optional[float] = None
    memory_mb: float = 0.0
    predicted_seconds: Optional[float] = None  # CPU de toda la validación, según el modelo
    clean: bool = True

    @property
    def measured(self):
        return self.cpu_seconds is not None

    @property
    def seconds(self):
        """CPU medida o, si no se ha medido, prevista."""
        return self.cpu_seconds if self.measured else self.predicted_seconds

    def kwh(self, energy):
        if self.seconds is None:
            return None
        return energy.kwh(self.seconds, self.wall_seconds, self.memory_mb)


class Evaluation:
    """Resultado de medir unos algoritmos en una tabla.

    Lo medido queda en una base temporal con el mismo protocolo que las demás, así que se
    puede añadir a cualquiera (``add_to``). Desaparece con el objeto.
    """

    def __init__(self, task, name, config):
        self.task, self.name, self.config = task, name, config
        self.fits, self.rows, self.original_rows = 0, 0, 0
        self.measures = {}
        self._folder = tempfile.mkdtemp(prefix="orange-green-")
        self.close = weakref.finalize(self, shutil.rmtree, self._folder, True)
        self.path = os.path.join(self._folder, "evaluation" + EXTENSION)

    @property
    def metrics(self):
        return METRICS[self.task]

    def chosen(self):
        """Lo que se ha medido, también lo que falló."""
        return [m for m in self.measures.values() if m.status not in ("predicted", "refused")]

    def best(self, metric=None):
        """Lo medido con mejor calidad, o ``None``."""
        metric = metric or self.metrics[0]
        good = [m for m in self.chosen() if m.quality.get(metric) is not None]
        return max(good, key=lambda m: m.quality[metric]) if good else None

    def totals(self, energy):
        """``(kWh de lo medido, kWh de probarlos todos, algoritmos sin estimación)``."""
        spent = sum(m.kwh(energy) or 0 for m in self.chosen())
        possible = [m for m in self.measures.values() if m.status != "refused"]
        return spent, sum(m.kwh(energy) or 0 for m in possible), \
            sum(m.seconds is None for m in possible)

    def add_to(self, base):
        """Añade lo medido a otra base. Devuelve (conjuntos, medidas) nuevos."""
        with KnowledgeBase.open(self.path, read_only=True) as mine:
            return base.merge(mine)


def evaluate(table, keys, config=None, predicted=None, family="", on_event=None,
             should_stop=None):
    """Mide ``keys`` en ``table`` como se miden las bases y devuelve una ``Evaluation``.

    ``predicted``: ``{clave: segundos}`` de un entrenamiento con su predicción, para comparar
    y para estimar lo que costarían los que no se miden.
    """
    config = config or Config()
    ready = prepare(table, config.max_rows, config.folds, config.seed)
    out = Evaluation(ready.task, table.name, config)
    out.rows, out.original_rows = len(ready), ready.original_rows
    out.fits = config.fits(out.rows)
    profile = Profile.of(ready.table)
    for a in algorithms(ready.task, baselines=False):
        refusal = a.refusal(profile)
        m = out.measures[a.key] = Measure(a.key)
        if refusal is not None:
            m.status, m.message = "refused", refusal
        elif (predicted or {}).get(a.key) is not None:
            m.predicted_seconds = predicted[a.key] * out.fits
    keys = [k for k in keys if get(ready.task, k) and out.measures[k].status != "refused"]
    with KnowledgeBase.create(out.path, table.name) as base:
        run(base, [Item(table.name, lambda: table, family, {"source": "table"})], config,
            only=set(keys), on_event=on_event, should_stop=should_stop)
        times = {t["algorithm"]: t for t in base.timings()}
        for r in base.runs():
            m, t = out.measures[r["algorithm"]], times.get(r["algorithm"])
            m.status, m.cause, m.message = r["status"], r["cause"], r["message"]
            m.quality = r["quality"]
            if t is None or t["fit_cpu"] is None:
                continue
            m.fit_seconds = t["fit_cpu"] + t["predict_cpu"]
            m.cpu_seconds = m.fit_seconds * out.fits
            m.wall_seconds = (t["fit_wall"] + t["predict_wall"]) * out.fits
            m.memory_mb, m.clean = t["memory_mb"] or 0.0, bool(t["clean"])
    return out


__all__ = ["Evaluation", "Measure", "evaluate"]
