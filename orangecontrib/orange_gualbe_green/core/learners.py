# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Learner de Orange que faltan o que, tal cual, fallan con datos corrientes.

* XGBoost rechaza las clases no consecutivas (basta con que una falte en el
  entrenamiento): aquí se recodifican.
* SVR, la red neuronal y Elastic Net dependen de la escala del objetivo: con valores de
  millones no aprenden nada. Aquí el objetivo se estandariza y la predicción se devuelve en
  sus unidades.
* SVM estima probabilidades con cinco ajustes más. Aquí da una puntuación sacada de su
  función de decisión: ordena igual y cuesta cinco veces menos.
* CatBoost en Orange pasa toda la tabla a texto en cuanto hay una categórica: mucha memoria,
  y un error con datos dispersos. Aquí solo se convierten las categóricas, y a enteros.
* HistGradientBoosting, Extra Trees y LDA no están en Orange.

Son clases de módulo para que los modelos se puedan guardar con Save Model.
"""
import numpy as np
from Orange.base import Learner, Model
from Orange.classification import NNClassificationLearner, SVMLearner, XGBClassifier
from Orange.classification.base_classification import (LearnerClassification,
                                                       SklLearnerClassification,
                                                       SklModelClassification)
from Orange.preprocess import Continuize, RemoveNaNColumns, SklImpute
from Orange.preprocess.preprocess import AdaptiveNormalize
from Orange.regression import (ElasticNetCVLearner, KNNRegressionLearner, NNRegressionLearner,
                               SVRLearner)
from Orange.regression.base_regression import (LearnerRegression, SklLearnerRegression,
                                               SklModelRegression)
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import (ExtraTreesClassifier, ExtraTreesRegressor,
                              HistGradientBoostingClassifier, HistGradientBoostingRegressor)

try:
    from Orange.preprocess.preprocess import HasClass
except ImportError:                                           # versiones antiguas de Orange
    from Orange.data.filter import HasClass

MAX_CATEGORIES = 254        # límite de HistGradientBoosting


def scaled():
    """Preprocesado de los métodos que miden distancias o usan gradientes."""
    return [HasClass(), Continuize(), RemoveNaNColumns(), SklImpute(),
            AdaptiveNormalize(normalize_datetime=True)]


# -- clasificación --------------------------------------------------------------------

class CompactClassModel(SklModelClassification):
    """Devuelve las clases originales de un modelo entrenado con 0..k-1."""

    def __init__(self, skl_model, classes):
        super().__init__(skl_model)
        self.classes = classes

    def predict(self, X):
        probs = np.asarray(self.skl_model.predict_proba(X))
        return self.classes[probs.argmax(1)], probs


class CompactXGBClassifier(XGBClassifier):
    """XGBoost que admite que falten clases en los datos de entrenamiento."""

    def fit(self, X, Y, W=None):
        classes, codes = np.unique(Y.reshape(-1), return_inverse=True)
        if len(classes) < 2:
            raise ValueError("XGBoost needs at least two classes.")
        model = super().fit(X, codes.reshape(-1).astype(float), W)
        return CompactClassModel(model.skl_model, classes)


class ScoredSVMModel(SklModelClassification):
    """SVM cuyas «probabilidades» son una transformación de la función de decisión."""

    def predict(self, X):
        margin = np.asarray(self.skl_model.decision_function(X))
        if margin.ndim == 1:
            p = 1 / (1 + np.exp(-np.clip(2 * margin, -50, 50)))
            probs = np.stack([1 - p, p], 1)
        else:
            e = np.exp(margin - margin.max(1, keepdims=True))
            probs = e / e.sum(1, keepdims=True)
        return self.skl_model.predict(X), probs


class ScoredSVMLearner(SVMLearner):
    """SVM con núcleo RBF y puntuaciones por clase sin ajustes adicionales."""
    __returns__ = ScoredSVMModel


class ExtraTreesLearner(SklLearnerClassification):
    __wraps__ = ExtraTreesClassifier
    supports_weights = True

    def __init__(self, n_estimators=100, criterion="gini", max_depth=None,
                 min_samples_split=2, min_samples_leaf=1, max_features="sqrt",
                 bootstrap=False, n_jobs=1, random_state=None, class_weight=None,
                 preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        self.params = vars()


class LDALearner(SklLearnerClassification):
    __wraps__ = LinearDiscriminantAnalysis

    def __init__(self, solver="svd", shrinkage=None, tol=1e-4, preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        self.params = vars()


# -- HistGradientBoosting -------------------------------------------------------------

def _dense(x):
    return np.array(x.toarray() if hasattr(x, "toarray") else x, dtype=float)


def _recode(x, maps):
    for j, known in maps.items():
        column = x[:, j]
        at = np.clip(np.searchsorted(known[0], column), 0, len(known[0]) - 1)
        hit = known[0][at] == column
        x[:, j] = np.where(hit, known[1][at], np.where(np.isnan(column), np.nan,
                                                       MAX_CATEGORIES))
    return x


class _HistGBLearner(Learner):
    """Las categóricas entran como tales, sin indicadores; los desconocidos, tal cual."""
    __wraps__ = None
    supports_weights = True
    preprocessors = default_preprocessors = [HasClass(), RemoveNaNColumns()]

    def __init__(self, learning_rate=.1, max_iter=100, max_leaf_nodes=31, min_samples_leaf=20,
                 l2_regularization=0.0, early_stopping="auto", random_state=None,
                 preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        self.learning_rate = learning_rate
        self.max_iter = max_iter
        self.max_leaf_nodes = max_leaf_nodes
        self.min_samples_leaf = min_samples_leaf
        self.l2_regularization = l2_regularization
        self.early_stopping = early_stopping
        self.random_state = random_state

    def fit_storage(self, data):
        x = _dense(data.X)
        domain = data.domain
        maps, categorical = {}, np.zeros(x.shape[1], dtype=bool)
        for j, a in enumerate(domain.attributes):
            if not a.is_discrete:
                continue
            categorical[j] = True
            if len(a.values) > MAX_CATEGORIES:
                # las más frecuentes con su código; el resto, juntas
                codes, counts = np.unique(x[~np.isnan(x[:, j]), j], return_counts=True)
                top = np.argsort(-counts, kind="stable")[:MAX_CATEGORIES]
                kept = np.sort(codes[top])
                maps[j] = (kept, np.arange(len(kept), dtype=float))
        x = _recode(x, maps)
        est = self.__wraps__(
            learning_rate=self.learning_rate, max_iter=self.max_iter,
            max_leaf_nodes=self.max_leaf_nodes, min_samples_leaf=self.min_samples_leaf,
            l2_regularization=self.l2_regularization, early_stopping=self.early_stopping,
            random_state=self.random_state,
            categorical_features=categorical if categorical.any() else None)
        weights = data.W.reshape(-1) if data.has_weights() else None
        est.fit(x, np.asarray(data.Y, dtype=float).reshape(-1), sample_weight=weights)
        return HistGBModel(domain, est, maps)


class HistGBModel(Model):
    def __init__(self, domain, estimator, maps):
        super().__init__(domain)
        self.skl_model = estimator
        self.maps = maps

    def predict(self, X):
        x = _recode(_dense(X), self.maps)
        if hasattr(self.skl_model, "predict_proba"):
            probs = self.skl_model.predict_proba(x)
            return self.skl_model.classes_[probs.argmax(1)], probs
        return self.skl_model.predict(x)


class HistGBClassificationLearner(_HistGBLearner, LearnerClassification):
    __wraps__ = HistGradientBoostingClassifier


class HistGBRegressionLearner(_HistGBLearner, LearnerRegression):
    __wraps__ = HistGradientBoostingRegressor


# -- CatBoost -------------------------------------------------------------------------

class _CatBoostLearner(Learner):
    """CatBoost con las categóricas como enteros y lo numérico sin tocar."""
    estimator = None
    supports_weights = True
    preprocessors = default_preprocessors = [HasClass(), RemoveNaNColumns()]

    def __init__(self, iterations=300, depth=6, learning_rate=None, l2_leaf_reg=None,
                 thread_count=1, random_state=None, preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        self.iterations = iterations
        self.depth = depth
        self.learning_rate = learning_rate
        self.l2_leaf_reg = l2_leaf_reg
        self.thread_count = thread_count
        self.random_state = random_state

    def fit_storage(self, data):
        import catboost
        discrete = [j for j, a in enumerate(data.domain.attributes) if a.is_discrete]
        est = getattr(catboost, self.estimator)(
            iterations=self.iterations, depth=self.depth, learning_rate=self.learning_rate,
            l2_leaf_reg=self.l2_leaf_reg, thread_count=self.thread_count,
            random_seed=self.random_state, verbose=False, allow_writing_files=False)
        weights = data.W.reshape(-1) if data.has_weights() else None
        est.fit(_cat_frame(data.X, discrete), np.asarray(data.Y, dtype=float).reshape(-1),
                cat_features=discrete or None, sample_weight=weights)
        return CatBoostModel(data.domain, est, discrete)


def _cat_frame(x, discrete):
    if not discrete:
        return x if hasattr(x, "tocsr") else np.asarray(x, dtype=np.float32)
    import pandas as pd
    x = _dense(x)
    columns = {}
    for j in range(x.shape[1]):
        if j in discrete:
            columns[j] = np.where(np.isnan(x[:, j]), -1, x[:, j]).astype(np.int32)
        else:
            columns[j] = x[:, j].astype(np.float32)
    return pd.DataFrame(columns, copy=False)


class CatBoostModel(Model):
    def __init__(self, domain, estimator, discrete):
        super().__init__(domain)
        self.cat_model = estimator
        self.discrete = discrete

    def predict(self, X):
        frame = _cat_frame(X, self.discrete)
        if hasattr(self.cat_model, "predict_proba"):
            probs = self.cat_model.predict_proba(frame)
            return np.asarray(self.cat_model.classes_, dtype=float)[probs.argmax(1)], probs
        return np.asarray(self.cat_model.predict(frame)).reshape(-1)


class CatBoostClassificationLearner(_CatBoostLearner, LearnerClassification):
    estimator = "CatBoostClassifier"


class CatBoostRegressionLearner(_CatBoostLearner, LearnerRegression):
    estimator = "CatBoostRegressor"


# -- regresión ------------------------------------------------------------------------

class ScaledTargetModel(SklModelRegression):
    def __init__(self, skl_model, mean, scale):
        super().__init__(skl_model)
        self.mean, self.scale = mean, scale

    @property
    def coefficients(self):
        return np.asarray(self.skl_model.coef_) * self.scale

    @property
    def intercept(self):
        return self.skl_model.intercept_ * self.scale + self.mean

    def predict(self, X):
        return np.asarray(self.skl_model.predict(X)).reshape(-1) * self.scale + self.mean


class _ScaledTarget:
    """Estandariza el objetivo antes de ajustar."""

    def fit(self, X, Y, W=None):
        y = np.asarray(Y, dtype=float).reshape(-1)
        top = np.abs(y).max() or 1.0              # evita desbordar con valores enormes
        mean, scale = (y / top).mean() * top, (y / top).std() * top
        if not scale > 1e-12 * top:
            scale = 1.0
        model = super().fit(X, (y - mean) / scale, W)
        return ScaledTargetModel(model.skl_model, mean, scale)


class ScaledSVRLearner(_ScaledTarget, SVRLearner):
    """SVR que no depende de las unidades del objetivo."""


class ScaledNNRegressionLearner(_ScaledTarget, NNRegressionLearner):
    """Red neuronal de regresión que no depende de las unidades del objetivo."""


class ScaledElasticNetCVLearner(_ScaledTarget, ElasticNetCVLearner):
    """Elastic Net, con su penalización elegida sola, que no depende de las unidades."""


class ExtraTreesRegressionLearner(SklLearnerRegression):
    __wraps__ = ExtraTreesRegressor
    supports_weights = True

    def __init__(self, n_estimators=100, criterion="squared_error", max_depth=None,
                 min_samples_split=2, min_samples_leaf=1, max_features=1.0, bootstrap=False,
                 n_jobs=1, random_state=None, preprocessors=None):
        super().__init__(preprocessors=preprocessors)
        self.params = vars()


__all__ = ["CompactXGBClassifier", "ScoredSVMLearner", "ExtraTreesLearner", "LDALearner",
           "CatBoostClassificationLearner",
           "CatBoostRegressionLearner", "HistGBClassificationLearner", "HistGBRegressionLearner",
           "ScaledSVRLearner", "ScaledNNRegressionLearner", "ScaledElasticNetCVLearner",
           "ExtraTreesRegressionLearner", "KNNRegressionLearner", "NNClassificationLearner",
           "scaled"]
