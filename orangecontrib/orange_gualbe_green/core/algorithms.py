# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Algoritmos que se miden y se recomiendan.

Cada uno es un Learner de Orange con unos parámetros fijos: el que sale del recomendador es
exactamente el que se midió. Si cambian sus parámetros sube su ``version``, y los resultados
de la versión anterior dejan de usarse.
"""
from dataclasses import dataclass, field
from importlib.util import find_spec
from typing import Callable, Optional

from ..i18n import LocalizedError, LocalizedMessage
from .dataset import CLASSIFICATION, REGRESSION, encoded_columns

FAMILIES = {
    "baseline": {"en": "Reference", "es": "Referencia"},
    "linear": {"en": "Linear", "es": "Lineal"},
    "bayes": {"en": "Bayesian", "es": "Bayesiano"},
    "neighbors": {"en": "Neighbours", "es": "Vecinos"},
    "tree": {"en": "Tree", "es": "Árbol"},
    "bagging": {"en": "Forest", "es": "Bosque"},
    "boosting": {"en": "Boosting", "es": "Boosting"},
    "svm": {"en": "Support vectors", "es": "Vectores soporte"},
    "neural": {"en": "Neural network", "es": "Red neuronal"},
}


@dataclass(frozen=True)
class Profile:
    """Lo que hace falta saber de un conjunto para aplicar los límites."""
    rows: int
    columns: int
    encoded: int
    classes: int = 0

    @classmethod
    def of(cls, table):
        v = table.domain.class_var
        return cls(len(table), len(table.domain.attributes), encoded_columns(table.domain),
                   len(v.values) if v is not None and v.is_discrete else 0)


@dataclass(frozen=True)
class Limits:
    """Por encima de esto no se intenta: el coste no es razonable o el método no llega."""
    rows: Optional[int] = None
    encoded: Optional[int] = 5000
    cells: Optional[int] = 100_000_000      # filas × columnas codificadas (0,8 GB)
    classes: Optional[int] = None

    def refusal(self, profile, uses_encoding=True):
        """Motivo por el que no se puede usar, o ``None``."""
        columns = profile.encoded if uses_encoding else profile.columns
        if self.rows is not None and profile.rows > self.rows:
            return LocalizedMessage("More than {} rows.", self.rows)
        if self.encoded is not None and columns > self.encoded:
            return LocalizedMessage("More than {} encoded columns.", self.encoded)
        if self.cells is not None and profile.rows * columns > self.cells:
            return LocalizedMessage("The data does not fit in memory once encoded.")
        if self.classes is not None and profile.classes > self.classes:
            return LocalizedMessage("More than {} classes.", self.classes)
        return None


@dataclass(frozen=True)
class Algorithm:
    key: str                     # estable: se guarda en las bases y en los modelos
    name: str
    task: str
    family: str
    build: Callable              # build(random_state, n_jobs) -> Learner
    version: int = 1
    requires: Optional[str] = None
    limits: Limits = field(default_factory=Limits)
    uses_encoding: bool = True   # las categóricas pasan a indicadores
    baseline: bool = False       # se mide como referencia, no se recomienda

    def learner(self, random_state=0, n_jobs=1):
        """Learner nuevo, con el nombre que se enseña."""
        if not self.available:
            raise LocalizedError("{} needs the package {}, which is not installed.",
                                 self.name, self.requires)
        out = self.build(random_state, n_jobs)
        out.name = self.name
        return out

    @property
    def available(self):
        return self.requires is None or find_spec(self.requires) is not None

    def refusal(self, profile):
        """Motivo por el que no se puede usar con un conjunto así, o ``None``."""
        if not self.available:
            return LocalizedMessage("The package {} is not installed.", self.requires)
        return self.limits.refusal(profile, self.uses_encoding)


def _orange(module, name):
    def make(*args, **kwargs):
        import importlib
        return getattr(importlib.import_module(module), name)(*args, **kwargs)
    return make


_c = lambda name: _orange("Orange.classification", name)
_r = lambda name: _orange("Orange.regression", name)


def _own(name):
    return _orange(__package__ + ".learners", name)


def _scaled():
    from .learners import scaled
    return scaled()


_SVM = Limits(rows=20_000, encoded=5000)
_KNN = Limits(rows=200_000, encoded=2000)
_BOOST = Limits(encoded=5000, classes=100)

_CLASSIFICATION = (
    Algorithm("majority", "Majority", CLASSIFICATION, "baseline",
              lambda s, j: _c("MajorityLearner")(), baseline=True,
              limits=Limits(None, None, None), uses_encoding=False),
    Algorithm("logistic", "Logistic Regression", CLASSIFICATION, "linear",
              lambda s, j: _c("LogisticRegressionLearner")(
                  max_iter=1000, tol=1e-3, random_state=s, preprocessors=_scaled())),
    Algorithm("lda", "Linear Discriminant Analysis", CLASSIFICATION, "linear",
              lambda s, j: _own("LDALearner")(preprocessors=_scaled()),
              limits=Limits(encoded=1500)),
    Algorithm("naive_bayes", "Naive Bayes", CLASSIFICATION, "bayes",
              lambda s, j: _c("NaiveBayesLearner")(), uses_encoding=False),
    Algorithm("knn", "kNN", CLASSIFICATION, "neighbors",
              lambda s, j: _c("KNNLearner")(n_neighbors=10, weights="distance",
                                            preprocessors=_scaled()), limits=_KNN),
    Algorithm("tree", "Tree", CLASSIFICATION, "tree",
              lambda s, j: _c("SklTreeLearner")(min_samples_leaf=3, random_state=s)),
    Algorithm("random_forest", "Random Forest", CLASSIFICATION, "bagging",
              lambda s, j: _c("RandomForestLearner")(n_estimators=200, n_jobs=j,
                                                     random_state=s)),
    Algorithm("extra_trees", "Extra Trees", CLASSIFICATION, "bagging",
              lambda s, j: _own("ExtraTreesLearner")(n_estimators=200, n_jobs=j,
                                                     random_state=s)),
    Algorithm("hist_gb", "Histogram Gradient Boosting", CLASSIFICATION, "boosting",
              lambda s, j: _own("HistGBClassificationLearner")(
                  learning_rate=.06, max_iter=200, l2_regularization=1.0,
                  early_stopping=False, random_state=s),
              limits=_BOOST, uses_encoding=False),
    Algorithm("xgboost", "XGBoost", CLASSIFICATION, "boosting",
              lambda s, j: _own("CompactXGBClassifier")(
                  n_estimators=200, learning_rate=.1, max_depth=6, subsample=.8,
                  colsample_bytree=.8, tree_method="hist", n_jobs=j, random_state=s),
              requires="xgboost", limits=_BOOST),
    Algorithm("catboost", "CatBoost", CLASSIFICATION, "boosting",
              lambda s, j: _own("CatBoostClassificationLearner")(
                  iterations=300, depth=6, thread_count=j, random_state=s),
              requires="catboost", limits=_BOOST, uses_encoding=False),
    Algorithm("svm_rbf", "SVM (RBF)", CLASSIFICATION, "svm",
              lambda s, j: _own("ScoredSVMLearner")(gamma="scale", cache_size=500,
                                                    preprocessors=_scaled()), limits=_SVM),
    Algorithm("mlp", "Neural Network", CLASSIFICATION, "neural",
              lambda s, j: _own("NNClassificationLearner")(
                  hidden_layer_sizes=(100,), max_iter=200, random_state=s,
                  preprocessors=_scaled())),
)

_REGRESSION = (
    Algorithm("mean", "Mean", REGRESSION, "baseline", lambda s, j: _r("MeanLearner")(),
              baseline=True, limits=Limits(None, None, None), uses_encoding=False),
    Algorithm("ridge", "Ridge Regression", REGRESSION, "linear",
              lambda s, j: _r("RidgeRegressionLearner")(alpha=1.0, preprocessors=_scaled())),
    Algorithm("elastic_net", "Elastic Net", REGRESSION, "linear",
              lambda s, j: _own("ScaledElasticNetCVLearner")(
                  l1_ratio=.5, cv=5, max_iter=2000, tol=1e-3, n_jobs=j,
                  preprocessors=_scaled())),
    Algorithm("knn", "kNN", REGRESSION, "neighbors",
              lambda s, j: _own("KNNRegressionLearner")(n_neighbors=10, weights="distance",
                                                        preprocessors=_scaled()), limits=_KNN),
    Algorithm("tree", "Tree", REGRESSION, "tree",
              lambda s, j: _r("SklTreeRegressionLearner")(min_samples_leaf=3, random_state=s)),
    Algorithm("random_forest", "Random Forest", REGRESSION, "bagging",
              lambda s, j: _r("RandomForestRegressionLearner")(
                  n_estimators=200, max_features=.4, n_jobs=j, random_state=s)),
    Algorithm("extra_trees", "Extra Trees", REGRESSION, "bagging",
              lambda s, j: _own("ExtraTreesRegressionLearner")(
                  n_estimators=200, max_features=.6, n_jobs=j, random_state=s)),
    Algorithm("hist_gb", "Histogram Gradient Boosting", REGRESSION, "boosting",
              lambda s, j: _own("HistGBRegressionLearner")(
                  learning_rate=.06, max_iter=200, l2_regularization=1.0,
                  early_stopping=False, random_state=s),
              limits=_BOOST, uses_encoding=False),
    Algorithm("xgboost", "XGBoost", REGRESSION, "boosting",
              lambda s, j: _r("XGBRegressor")(
                  n_estimators=200, learning_rate=.1, max_depth=6, subsample=.8,
                  colsample_bytree=.8, tree_method="hist", n_jobs=j, random_state=s),
              requires="xgboost", limits=_BOOST),
    Algorithm("catboost", "CatBoost", REGRESSION, "boosting",
              lambda s, j: _own("CatBoostRegressionLearner")(
                  iterations=300, depth=6, thread_count=j, random_state=s),
              requires="catboost", limits=_BOOST, uses_encoding=False),
    Algorithm("svr_rbf", "SVM (RBF)", REGRESSION, "svm",
              lambda s, j: _own("ScaledSVRLearner")(gamma="scale", cache_size=500,
                                                    preprocessors=_scaled()), limits=_SVM),
    Algorithm("mlp", "Neural Network", REGRESSION, "neural",
              lambda s, j: _own("ScaledNNRegressionLearner")(
                  hidden_layer_sizes=(100,), max_iter=200, random_state=s,
                  preprocessors=_scaled())),
)

_REGISTRY = {CLASSIFICATION: {a.key: a for a in _CLASSIFICATION},
             REGRESSION: {a.key: a for a in _REGRESSION}}


def algorithms(task, baselines=True):
    """Algoritmos de una tarea, en su orden fijo."""
    return [a for a in _REGISTRY[task].values() if baselines or not a.baseline]


def get(task, key):
    try:
        return _REGISTRY[task][key]
    except KeyError:
        raise LocalizedError("Unknown algorithm: {}.", key) from None
