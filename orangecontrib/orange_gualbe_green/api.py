# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""API pública del motor (sin Qt).

    from Orange.data import Table
    from orangecontrib.orange_gualbe_green import api

    store = api.Store()
    key, base = store.create_knowledge("Mi base")
    api.run(base, [api.Item("iris", lambda: Table("iris"))])     # mide, reanudable
    ref = store.save_model(api.train([base]), name="Mi modelo")  # con validación
    advice = api.recommend(Table("heart_disease"), store.load_model(ref.model))
    advice.candidates[0], advice.portfolio, advice.unusual
"""
from .core.algorithms import Algorithm, Profile, algorithms, get as get_algorithm  # noqa: F401
from .core.cancel import Cancelled  # noqa: F401
from .core.dataset import (CLASSIFICATION, REGRESSION, DatasetError, prepare,  # noqa: F401
                           task_of)
from .core.energy import CARBON, POWER, EnergyModel  # noqa: F401
from .core.evaluation import Evaluation, Measure, evaluate  # noqa: F401
from .core.experiments import Config, Event, Item, default_workers, run  # noqa: F401
from .core.flow import (Advice, DatasetSelection, KnowledgeRef, ModelInUse,  # noqa: F401
                        position, project)
from .core.knowledge import KnowledgeBase, KnowledgeError, training_data  # noqa: F401
from .core.metafeatures import FEATURES, MetaFeatures, extract, feature_keys  # noqa: F401
from .core.recommender import (METRICS, Candidate, ModelError, Recommendation,  # noqa: F401
                               TaskModel, rank)
from .core.similarity import (family_key, fingerprint, group_families, likeness,  # noqa: F401
                              sketch)
from .core.sources import (Curated, Filter, Folder, SourceError, Tables, item,  # noqa: F401
                           licence_status, online_sources, search)
from .core.speed import measure as measure_speed  # noqa: F401
from .core.store import ModelRef, Recommender, Store, StoreError, train  # noqa: F401
from .core.validation import Validation, fit, validate  # noqa: F401


def recommend(table, recommender, metric=None, time_weight=0.0, speed=1.0):
    """Recomendación para una tabla con un ``Recommender``.

    ``speed``: velocidad del ordenador (``measure_speed()``); con 1, los segundos son los del
    ordenador de referencia. Los algoritmos que no admiten estos datos no aparecen.
    """
    return Advice.of(table, ModelInUse(recommender, "", "", 0), speed).recommend(
        metric, time_weight)
