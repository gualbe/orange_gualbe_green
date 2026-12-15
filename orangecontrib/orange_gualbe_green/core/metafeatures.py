# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Meta-características: la descripción numérica de un conjunto de datos.

Reglas que cumplen todas:

* No cambian si una columna, o el objetivo de regresión, se multiplica o se desplaza.
* Coste acotado: como mucho ``MAX_ROWS`` × ``MAX_COLUMNS`` celdas, elegidas siempre igual.
* Un valor que no se puede calcular es NaN, nunca 0.
* El mismo código las calcula al crear la base y al recomendar.

``SET_VERSION`` cambia si cambia el significado de alguna: las bases guardan con qué
versión se calcularon y no se mezclan.
"""
import time
import warnings
from dataclasses import dataclass, field

import numpy as np

from .dataset import (CLASSIFICATION, REGRESSION, encoded_columns, sample_rows,
                      stratified_sample, target, task_of)
from .threads import one_thread

SET_VERSION = 1
MAX_ROWS = 5000        # filas para las estadísticas de columnas
MAX_COLUMNS = 256      # columnas que se miran
MAX_MARK_ROWS = 1200   # filas de las referencias baratas (landmarkers)
MAX_MARK_COLUMNS = 300  # columnas codificadas de las referencias
BINS = 8
MAX_LEVELS = 30        # categorías que se distinguen al medir la relación con el objetivo
MAX_CLASSES = 60       # ídem para las clases

BOTH = (CLASSIFICATION, REGRESSION)
_C = (CLASSIFICATION,)
_R = (REGRESSION,)


@dataclass(frozen=True)
class Feature:
    key: str
    group: str       # size | columns | structure | target | relation | landmark
    tasks: tuple
    label: dict


def _f(key, group, tasks, en, es):
    return Feature(key, group, tasks, {"en": en, "es": es})


FEATURES = (
    _f("log_rows", "size", BOTH, "Rows (log10)", "Filas (log10)"),
    _f("log_columns", "size", BOTH, "Features (log10)", "Atributos (log10)"),
    _f("log_encoded", "size", BOTH, "Encoded columns (log10)", "Columnas codificadas (log10)"),
    _f("log_rows_per_column", "size", BOTH, "Rows per encoded column (log10)",
       "Filas por columna codificada (log10)"),
    _f("discrete_share", "columns", BOTH, "Categorical features (share)",
       "Atributos categóricos (proporción)"),
    _f("log_levels_max", "columns", BOTH, "Largest number of categories (log10)",
       "Mayor número de categorías (log10)"),
    _f("missing_share", "columns", BOTH, "Missing cells (share)",
       "Celdas desconocidas (proporción)"),
    _f("missing_columns", "columns", BOTH, "Features with missing values (share)",
       "Atributos con desconocidos (proporción)"),
    _f("constant_columns", "columns", BOTH, "Constant features (share)",
       "Atributos constantes (proporción)"),
    _f("distinct_mean", "columns", BOTH, "Distinct values per row (mean)",
       "Valores distintos por fila (media)"),
    _f("mode_share_mean", "columns", BOTH, "Share of the most frequent value (mean)",
       "Peso del valor más frecuente (media)"),
    _f("skew_median", "columns", BOTH, "Skewness (median, log)", "Asimetría (mediana, log)"),
    _f("skew_high", "columns", BOTH, "Skewness (90th percentile, log)",
       "Asimetría (percentil 90, log)"),
    _f("tails_median", "columns", BOTH, "Kurtosis (median, log)", "Curtosis (mediana, log)"),
    _f("outlier_share", "columns", BOTH, "Outlying values (mean share)",
       "Valores atípicos (proporción media)"),
    _f("corr_mean", "structure", BOTH, "Correlation between features (mean)",
       "Correlación entre atributos (media)"),
    _f("corr_high", "structure", BOTH, "Correlation between features (90th percentile)",
       "Correlación entre atributos (percentil 90)"),
    _f("effective_dim", "structure", BOTH, "Effective dimension (share of features)",
       "Dimensión efectiva (proporción de atributos)"),
    _f("first_component", "structure", BOTH, "Variance of the first component",
       "Varianza de la primera componente"),
    # objetivo
    _f("log_classes", "target", _C, "Classes (log10)", "Clases (log10)"),
    _f("class_entropy", "target", _C, "Class balance (normalized entropy)",
       "Equilibrio de clases (entropía normalizada)"),
    _f("majority_share", "target", _C, "Majority class (share)", "Clase mayoritaria (proporción)"),
    _f("log_minority_rows", "target", _C, "Rows of the smallest class (log10)",
       "Filas de la clase menor (log10)"),
    _f("target_skew", "target", _R, "Target skewness (log)", "Asimetría del objetivo (log)"),
    _f("target_tails", "target", _R, "Target kurtosis (log)", "Curtosis del objetivo (log)"),
    _f("target_distinct", "target", _R, "Distinct target values per row",
       "Valores distintos del objetivo por fila"),
    _f("target_mode_share", "target", _R, "Most frequent target value (share)",
       "Valor más frecuente del objetivo (proporción)"),
    _f("target_outliers", "target", _R, "Outlying target values (share)",
       "Valores atípicos del objetivo (proporción)"),
    # relación con el objetivo
    _f("info_max", "relation", BOTH, "Information of the best feature",
       "Información del mejor atributo"),
    _f("info_mean", "relation", BOTH, "Information per feature (mean)",
       "Información por atributo (media)"),
    _f("info_concentration", "relation", BOTH, "Information in the best tenth of features",
       "Información en la mejor décima parte de atributos"),
    _f("informative_share", "relation", BOTH, "Informative features (share)",
       "Atributos informativos (proporción)"),
    _f("linear_max", "relation", BOTH, "Linear relation of the best feature",
       "Relación lineal del mejor atributo"),
    _f("linear_mean", "relation", BOTH, "Linear relation per feature (mean)",
       "Relación lineal por atributo (media)"),
    _f("nonlinear_gap", "relation", BOTH, "Non-linear part of the relation",
       "Parte no lineal de la relación"),
    # referencias baratas
    _f("mark_linear", "landmark", BOTH, "Quick linear model", "Modelo lineal rápido"),
    _f("mark_neighbors", "landmark", BOTH, "Quick nearest neighbours", "Vecinos rápidos"),
    _f("mark_stump", "landmark", BOTH, "Quick shallow tree", "Árbol corto rápido"),
    _f("mark_tree", "landmark", BOTH, "Quick tree", "Árbol rápido"),
    _f("mark_best", "landmark", BOTH, "Best quick model", "Mejor modelo rápido"),
    _f("mark_linear_tree", "landmark", BOTH, "Quick linear minus quick tree",
       "Lineal rápido menos árbol rápido"),
    _f("mark_neighbors_tree", "landmark", BOTH, "Quick neighbours minus quick tree",
       "Vecinos rápidos menos árbol rápido"),
    _f("mark_depth_gain", "landmark", BOTH, "Quick tree minus quick shallow tree",
       "Árbol rápido menos árbol corto"),
)
BY_KEY = {f.key: f for f in FEATURES}


def feature_keys(task, landmarks=True):
    """Claves de las meta-características de una tarea, en su orden fijo."""
    return tuple(f.key for f in FEATURES
                 if task in f.tasks and (landmarks or f.group != "landmark"))


@dataclass
class MetaFeatures:
    task: str
    values: dict
    set_version: int = SET_VERSION
    seconds: float = 0.0
    rows_used: int = 0
    columns_used: int = 0
    notes: list = field(default_factory=list)

    def vector(self, keys):
        return np.array([self.values.get(k, np.nan) for k in keys], dtype=float)


def extract(table, landmarks=True, seed=0):
    """Meta-características de una tabla de Orange con un solo objetivo."""
    start = time.perf_counter()
    task = task_of(table)
    domain = table.domain
    y = target(table)
    known = ~np.isnan(y)
    rows = None if known.all() else np.flatnonzero(known)
    y_known = y if rows is None else y[rows]
    n, p = len(y_known), len(domain.attributes)
    out = dict.fromkeys(feature_keys(task, landmarks), np.nan)

    columns = np.arange(p)
    if p > MAX_COLUMNS:
        columns = sample_rows(p, MAX_COLUMNS, seed)
    sel = sample_rows(n, MAX_ROWS, seed)
    ys = y_known if sel is None else y_known[sel]
    picked = sel if rows is None else (rows if sel is None else rows[sel])
    block = _block(table.X, picked, columns if p > MAX_COLUMNS else None)
    discrete = np.array([domain.attributes[j].is_discrete for j in columns], dtype=bool)

    with one_thread(), warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        _size(out, domain, n, p)
        if n and p:
            stats = _columns(out, block, discrete)
            _structure(out, stats)
            if task == CLASSIFICATION:
                codes, counts = np.unique(y_known, return_counts=True)
                _class_target(out, counts, n)
                labels = np.searchsorted(codes, ys)
                _class_relation(out, block, discrete, stats, labels, len(codes))
            else:
                _numeric_target(out, ys, n)
                _regression_relation(out, block, discrete, stats, ys)
            if landmarks:
                _landmarks(out, block, discrete, ys, task, seed)
    values = {k: (float(v) if np.isfinite(v) else float("nan")) for k, v in out.items()}
    return MetaFeatures(task, values, SET_VERSION, time.perf_counter() - start,
                        len(ys), len(columns))


# -- bloques --------------------------------------------------------------------------

def _block(x, rows, columns):
    """Copia densa y pequeña de las celdas elegidas (nunca de la tabla entera)."""
    if hasattr(x, "tocsr"):
        x = x.tocsr()
        if rows is not None:
            x = x[rows]
        if columns is not None:
            x = x[:, columns]
        block = np.asarray(x.toarray(), dtype=float)
    else:
        if rows is not None and columns is not None:
            block = np.asarray(x[rows[:, None], columns], dtype=float)
        elif rows is not None:
            block = np.asarray(x[rows], dtype=float)
        elif columns is not None:
            block = np.asarray(x[:, columns], dtype=float)
        else:
            block = np.array(x, dtype=float)
    block[~np.isfinite(block)] = np.nan
    return block


def _size(out, domain, n, p):
    encoded = encoded_columns(domain)
    out["log_rows"] = np.log10(max(n, 1))
    out["log_columns"] = np.log10(max(p, 1))
    out["log_encoded"] = np.log10(max(encoded, 1))
    out["log_rows_per_column"] = out["log_rows"] - out["log_encoded"]
    levels = [len(a.values) for a in domain.attributes if a.is_discrete]
    out["discrete_share"] = len(levels) / p if p else np.nan
    out["log_levels_max"] = np.log10(max(levels)) if levels and max(levels) else 0.0


def _columns(out, block, discrete):
    """Estadísticas por columna. Devuelve lo que reutilizan los pasos siguientes."""
    s, p = block.shape
    ordered = np.sort(block, axis=0)            # los NaN quedan al final
    valid = s - np.isnan(ordered).sum(0)
    out["missing_share"] = 1 - valid.sum() / (s * p)
    out["missing_columns"] = np.mean(valid < s)

    distinct, mode = np.ones(p), np.ones(p)
    for j in range(p):
        col = ordered[:valid[j], j]
        if len(col):
            cuts = np.flatnonzero(col[1:] != col[:-1]) + 1
            runs = np.diff(np.concatenate([[0], cuts, [len(col)]]))
            distinct[j], mode[j] = len(runs), runs.max() / len(col)
    constant = (distinct <= 1) | (valid == 0)
    out["constant_columns"] = constant.mean()
    live = ~constant
    if live.any():
        out["distinct_mean"] = np.mean(distinct[live] / valid[live])
        out["mode_share_mean"] = mode[live].mean()

    numeric = np.flatnonzero(live & ~discrete)
    z = np.zeros((s, 0))
    if len(numeric):
        z, usable = _standardize(block[:, numeric])
        numeric, z = numeric[usable], z[:, usable]
    if len(numeric):
        count = valid[numeric]
        skew = np.abs((z ** 3).sum(0) / count)
        tails = (z ** 4).sum(0) / count
        out["skew_median"] = np.log1p(np.median(skew))
        out["skew_high"] = np.log1p(np.quantile(skew, .9))
        out["tails_median"] = np.log1p(np.median(tails))
        out["outlier_share"] = np.mean([_outliers(ordered[:valid[j], j]) for j in numeric])
    return {"ordered": ordered, "valid": valid, "live": live, "numeric": numeric, "z": z}


def _standardize(x):
    """Columnas con media 0 y desviación 1; los desconocidos quedan en 0 (la media).

    Se divide antes por el máximo: con valores de 1e200 los cuadrados desbordarían.
    """
    known = ~np.isnan(x)
    count = np.maximum(known.sum(0), 1)
    filled = np.where(known, x, 0.0)
    top = np.abs(filled).max(0)
    filled = filled / np.where(top > 0, top, 1)
    mean = filled.sum(0) / count
    z = np.where(known, filled - mean, 0.0)
    sd = np.sqrt((z ** 2).sum(0) / count)
    usable = sd > 1e-12
    return z / np.where(usable, sd, 1), usable


def _outliers(ordered):
    q1, q3 = np.quantile(ordered, [.25, .75])
    width = 1.5 * (q3 - q1)
    if width <= 0:
        return np.mean(ordered != q1)
    return np.mean((ordered < q1 - width) | (ordered > q3 + width))


def _structure(out, stats):
    z = stats["z"]
    k = z.shape[1]
    if k < 2:
        out["corr_mean"] = out["corr_high"] = 0.0 if k else np.nan
        out["effective_dim"] = out["first_component"] = 1.0 if k else np.nan
        return
    corr = np.clip(z.T @ z / len(z), -1, 1)
    off = np.abs(corr[np.triu_indices(k, 1)])
    out["corr_mean"] = off.mean()
    out["corr_high"] = np.quantile(off, .9)
    values = np.clip(np.linalg.eigvalsh(corr), 0, None)
    total = values.sum()
    if total > 0:
        out["effective_dim"] = total ** 2 / (values ** 2).sum() / k
        out["first_component"] = values[-1] / total


# -- objetivo -------------------------------------------------------------------------

def _class_target(out, counts, n):
    share = counts / n
    out["log_classes"] = np.log10(len(counts))
    if len(counts) > 1:
        out["class_entropy"] = -(share * np.log(share)).sum() / np.log(len(counts))
    out["majority_share"] = share.max()
    out["log_minority_rows"] = np.log10(counts.min())


def _numeric_target(out, y, n):
    ordered = np.sort(y)
    z, usable = _standardize(y[:, None])
    if usable[0]:
        out["target_skew"] = np.log1p(abs(np.mean(z ** 3)))
        out["target_tails"] = np.log1p(np.mean(z ** 4))
    cuts = np.flatnonzero(ordered[1:] != ordered[:-1]) + 1
    runs = np.diff(np.concatenate([[0], cuts, [len(ordered)]]))
    out["target_distinct"] = len(runs) / len(ordered)
    out["target_mode_share"] = runs.max() / len(ordered)
    out["target_outliers"] = _outliers(ordered)


# -- relación con el objetivo ---------------------------------------------------------

def _bins(column, ordered, valid, is_discrete):
    """Códigos 0..b-1 de una columna: categorías o intervalos con igual número de filas.
    Los desconocidos forman su propio grupo."""
    missing = np.isnan(column)
    if is_discrete:
        codes, inverse, counts = np.unique(column[~missing], return_inverse=True,
                                           return_counts=True)
        if len(codes) > MAX_LEVELS:
            order = np.argsort(-counts, kind="stable")
            rank = np.empty(len(codes), dtype=int)
            rank[order] = np.arange(len(codes))
            inverse = np.minimum(rank[inverse], MAX_LEVELS - 1)
        b = min(len(codes), MAX_LEVELS)
    else:
        known = ordered[:valid]
        edges = np.unique(known[(np.arange(1, BINS) * valid) // BINS])
        edges = edges[edges > known[0]]
        inverse = np.searchsorted(edges, column[~missing], side="right")
        b = len(edges) + 1
    out = np.full(len(column), b, dtype=np.intp)
    out[~missing] = inverse
    return out, b + int(missing.any())


def _summary(out, info, linear, curved, informative):
    """Resumen común de la relación de cada atributo con el objetivo."""
    if len(info):
        ordered = np.sort(info)[::-1]
        out["info_max"], out["info_mean"] = ordered[0], ordered.mean()
        top = max(1, int(np.ceil(len(info) / 10)))
        out["info_concentration"] = ordered[:top].sum() / ordered.sum() if ordered.sum() > 0 \
            else np.nan
        out["informative_share"] = np.mean(informative)
    if len(linear):
        out["linear_max"], out["linear_mean"] = np.max(linear), np.mean(linear)
        out["nonlinear_gap"] = np.mean(np.maximum(curved - linear, 0))


def _class_relation(out, block, discrete, stats, labels, n_classes):
    s = len(labels)
    if n_classes > MAX_CLASSES:
        order = np.argsort(-np.bincount(labels, minlength=n_classes), kind="stable")
        rank = np.empty(n_classes, dtype=int)
        rank[order] = np.arange(n_classes)
        labels = np.minimum(rank[labels], MAX_CLASSES - 1)
        n_classes = MAX_CLASSES
    prior = np.bincount(labels, minlength=n_classes)
    present = prior > 0
    share = prior[present] / s
    entropy = -(share * np.log(share)).sum()
    k = int(present.sum())
    if k < 2:
        return
    info, informative = [], []
    for j in np.flatnonzero(stats["live"]):
        codes, b = _bins(block[:, j], stats["ordered"][:, j], stats["valid"][j], discrete[j])
        table = np.bincount(codes * n_classes + labels,
                            minlength=b * n_classes).reshape(b, n_classes)
        rows = table.sum(1)
        table, rows = table[rows > 0], rows[rows > 0]
        joint = table / s
        ratio = joint / (rows[:, None] / s * (prior / s))
        mutual = np.where(joint > 0, joint * np.log(np.where(joint > 0, ratio, 1)), 0).sum()
        df = (len(rows) - 1) * (k - 1)
        info.append(max(mutual - df / (2 * s), 0) / entropy)   # corrección de Miller-Madow
        informative.append(2 * s * mutual > df + 3 * np.sqrt(2 * df))
    # relación lineal: parte de la varianza de cada atributo que explican las clases, y
    # cuánto más explican del cuadrado de la desviación (dispersión distinta por clase)
    z = stats["z"]
    linear = _between(z, labels, n_classes)
    curved = np.maximum(linear, _between(_standardize(z ** 2)[0], labels, n_classes))
    _summary(out, np.array(info), linear, curved, informative)


def _between(z, groups, n_groups):
    """η² corregido de cada columna estandarizada respecto a unos grupos."""
    s = len(z)
    counts = np.bincount(groups, minlength=n_groups)
    used = counts > 0
    onehot = np.zeros((n_groups, s))
    onehot[groups, np.arange(s)] = 1
    means = (onehot @ z)[used] / counts[used][:, None]
    raw = (counts[used][:, None] * means ** 2).sum(0) / s
    k = int(used.sum())
    return np.clip(1 - (1 - raw) * (s - 1) / max(s - k, 1), 0, 1)


def _regression_relation(out, block, discrete, stats, y):
    s = len(y)
    z_y, usable = _standardize(y[:, None])
    if not usable[0]:
        return
    z_y = z_y[:, 0]
    # rangos: un objetivo con colas largas no debe esconder la relación
    order = np.argsort(y, kind="stable")
    rank = np.empty(s)
    rank[order] = np.arange(s)
    _, inverse = np.unique(y, return_inverse=True)
    sums, counts = np.bincount(inverse, rank), np.bincount(inverse)
    z_rank = _standardize((sums / counts)[inverse][:, None])[0][:, 0]

    info, informative, curved = [], [], {}
    for j in np.flatnonzero(stats["live"]):
        codes, b = _bins(block[:, j], stats["ordered"][:, j], stats["valid"][j], discrete[j])
        count = np.bincount(codes, minlength=b)
        used = count > 0
        k = int(used.sum())
        mean = np.bincount(codes, z_rank, minlength=b)[used] / count[used]
        raw = (count[used] * mean ** 2).sum() / s
        info.append(np.clip(1 - (1 - raw) * (s - 1) / max(s - k, 1), 0, 1))
        df = max(k - 1, 1)
        informative.append(raw * s > df + 3 * np.sqrt(2 * df))
        mean = np.bincount(codes, z_y, minlength=b)[used] / count[used]
        curved[j] = 1 - (1 - (count[used] * mean ** 2).sum() / s) * (s - 1) / max(s - k, 1)
    r2 = (stats["z"].T @ z_y / s) ** 2
    linear = np.clip(1 - (1 - r2) * (s - 1) / max(s - 2, 1), 0, 1)
    _summary(out, np.array(info), linear,
             np.array([curved[j] for j in stats["numeric"]]), informative)


# -- referencias baratas --------------------------------------------------------------

def _encode(block, discrete, limit):
    """Matriz para las referencias: numéricas estandarizadas (media en los desconocidos) e
    indicadores de las categorías más frecuentes."""
    z, usable = _standardize(block[:, ~discrete])
    parts = [z[:, usable]]
    width = parts[0].shape[1]
    for j in np.flatnonzero(discrete):
        if width >= limit:
            break
        col = block[:, j]
        codes, counts = np.unique(col[~np.isnan(col)], return_counts=True)
        if len(codes) < 2:
            continue
        top = codes[np.argsort(-counts, kind="stable")][:MAX_LEVELS]
        top = top[:1] if len(codes) == 2 else top
        parts.append((col[:, None] == top).astype(float))
        width += len(top)
    return np.hstack(parts)[:, :limit]


def _landmarks(out, block, discrete, y, task, seed):
    """Tres pliegues de cuatro modelos muy rápidos sobre pocas filas.

    Clasificación: MCC. Regresión: R² recortado a [-1, 1].
    """
    from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

    classes = task == CLASSIFICATION
    sel = (stratified_sample(y, MAX_MARK_ROWS, seed) if classes
           else sample_rows(len(y), MAX_MARK_ROWS, seed))
    if sel is not None:
        block, y = block[sel], y[sel]
    x = _encode(block, discrete, MAX_MARK_COLUMNS)
    s = len(y)
    if s < 12 or not x.shape[1]:
        return
    if classes:
        _, y = np.unique(y, return_inverse=True)
        goal = np.eye(y.max() + 1)[y]
        order = np.lexsort((np.random.RandomState(seed).permutation(s), y))
        make = DecisionTreeClassifier
    else:
        y = _standardize(y[:, None])[0][:, 0]
        goal = y[:, None]
        order = np.random.RandomState(seed).permutation(s)
        make = DecisionTreeRegressor
    # los árboles desempatan por diferencias de redondeo, que cambian con las unidades
    x, y = np.round(x, 5), y if classes else np.round(y, 8)
    fold = np.empty(s, dtype=int)
    fold[order] = np.arange(s) % 3
    # un solo orden de columnas por árbol bastaría: con pocas filas no compensa
    width = min(1.0, 60 / x.shape[1])
    guess = {k: np.zeros(s) for k in ("linear", "neighbors", "stump", "tree")}
    for f in range(3):
        a, b = fold != f, fold == f
        if classes and len(np.unique(y[a])) < 2:
            return
        guess["linear"][b] = _decide(_ridge(x[a], goal[a], x[b]), classes)
        guess["neighbors"][b] = _decide(_neighbors(x[a], goal[a], x[b]), classes)
        for name, depth in (("stump", 2), ("tree", None)):
            tree = make(max_depth=depth, min_samples_leaf=3, random_state=seed,
                        max_features=width if width < 1 else None)
            guess[name][b] = tree.fit(x[a], y[a]).predict(x[b])
    score = {k: (_mcc(y, v) if classes else _r2(y, v)) for k, v in guess.items()}
    for k, v in score.items():
        out["mark_" + k] = v
    out["mark_best"] = max(score.values())
    out["mark_linear_tree"] = score["linear"] - score["tree"]
    out["mark_neighbors_tree"] = score["neighbors"] - score["tree"]
    out["mark_depth_gain"] = score["tree"] - score["stump"]


def _decide(scores, classes):
    return scores.argmax(1) if classes else scores[:, 0]


def _ridge(x, goal, new):
    """Regresión de cresta en forma cerrada, por el lado más corto de la matriz."""
    mean, base = x.mean(0), goal.mean(0)
    xc, gc = x - mean, goal - base
    n, p = x.shape
    strength = 1e-2 * n + 1
    if p <= n:
        w = np.linalg.solve(xc.T @ xc + strength * np.eye(p), xc.T @ gc)
    else:
        w = xc.T @ np.linalg.solve(xc @ xc.T + strength * np.eye(n), gc)
    return (new - mean) @ w + base


def _neighbors(x, goal, new, k=5):
    distance = (new ** 2).sum(1)[:, None] + (x ** 2).sum(1) - 2 * new @ x.T
    k = min(k, len(x))
    near = np.argpartition(distance, k - 1, axis=1)[:, :k]
    return goal[near].mean(1)


def _mcc(y, guess):
    guess = guess.astype(int)
    k = int(max(y.max(), guess.max())) + 1
    c = np.bincount(y.astype(int) * k + guess, minlength=k * k).reshape(k, k).astype(float)
    t, p, s = c.sum(1), c.sum(0), c.sum()
    bottom = np.sqrt((s ** 2 - (p ** 2).sum()) * (s ** 2 - (t ** 2).sum()))
    return (np.trace(c) * s - t @ p) / bottom if bottom > 0 else 0.0


def _r2(y, guess):
    total = ((y - y.mean()) ** 2).sum()
    return float(np.clip(1 - ((y - guess) ** 2).sum() / total, -1, 1)) if total > 0 else 0.0
