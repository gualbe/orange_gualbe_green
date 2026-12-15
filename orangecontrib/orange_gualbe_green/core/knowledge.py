# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Bases de conocimiento: conjuntos, meta-características y resultados medidos.

Un fichero SQLite por base, que se puede abrir con cualquier visor. Guarda lo medido tal
cual (segundos de CPU, memoria, velocidad del ordenador); energía, CO₂ y pérdidas se
calculan al leer, porque dependen de ajustes que pueden cambiar.

Un archivo importado no se usa nunca directamente: se abre en solo lectura, se comprueba y
se copian sus filas, una a una y validadas, a una base nueva.
"""
import json
import math
import os
import platform
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone

import numpy as np

from ..i18n import LocalizedError
from .algorithms import algorithms
from .dataset import TASKS
from .metafeatures import SET_VERSION, MetaFeatures, feature_keys
from .metrics import LABELS
from .process import sysctl
from .recommender import METRICS, PRIMARY, TrainingData

SCHEMA_VERSION = 1
APPLICATION_ID = 0x47524E31           # «GRN1»
EXTENSION = ".greenkb"
MAX_IMPORT_MB = 2048
MAX_TEXT = 200_000                    # caracteres de un campo importado
STATUSES = ("ok", "timeout", "memory", "error", "crash", "refused")

_TABLES = {
    "meta": {"key": "TEXT PRIMARY KEY", "value": "TEXT NOT NULL"},
    "environments": {"id": "INTEGER PRIMARY KEY", "description": "TEXT NOT NULL UNIQUE"},
    "datasets": {
        "id": "INTEGER PRIMARY KEY", "fingerprint": "TEXT NOT NULL UNIQUE",
        "name": "TEXT NOT NULL", "family": "TEXT NOT NULL", "task": "TEXT NOT NULL",
        "rows": "INTEGER NOT NULL", "columns": "INTEGER NOT NULL",
        "encoded": "INTEGER NOT NULL", "classes": "INTEGER NOT NULL",
        "original_rows": "INTEGER NOT NULL", "set_version": "INTEGER NOT NULL",
        "features": "TEXT NOT NULL", "sketch": "TEXT NOT NULL", "info": "TEXT NOT NULL",
        "notes": "TEXT NOT NULL", "created": "TEXT NOT NULL"},
    "runs": {
        "id": "INTEGER PRIMARY KEY",
        "dataset": "INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE",
        "algorithm": "TEXT NOT NULL", "version": "INTEGER NOT NULL",
        "protocol": "TEXT NOT NULL", "status": "TEXT NOT NULL", "cause": "TEXT NOT NULL",
        "message": "TEXT NOT NULL", "quality": "TEXT NOT NULL",
        "fold_quality": "TEXT NOT NULL", "folds_done": "INTEGER NOT NULL",
        "fit_cpu": "REAL", "fit_wall": "REAL", "predict_cpu": "REAL", "predict_wall": "REAL",
        "memory_mb": "REAL", "speed": "REAL", "time_limit": "REAL", "memory_limit": "REAL",
        "environment": "INTEGER REFERENCES environments(id)", "created": "TEXT NOT NULL"},
}
_REALS = ("fit_cpu", "fit_wall", "predict_cpu", "predict_wall", "memory_mb", "speed",
          "time_limit", "memory_limit")


class KnowledgeError(LocalizedError):
    """La base no se puede abrir, leer o importar (el mensaje dice por qué)."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _dump(value):
    clean = lambda v: None if isinstance(v, float) and not math.isfinite(v) else v
    if isinstance(value, dict):
        value = {k: clean(v) for k, v in value.items()}
    return json.dumps(value, ensure_ascii=False, sort_keys=isinstance(value, dict))


def environment():
    """Ordenador y versiones con que se mide. Sin nombre de equipo ni de usuario."""
    import Orange
    import sklearn
    out = {"system": platform.system(), "machine": platform.machine(),
           "processor": _processor(), "cores": os.cpu_count(),
           "python": platform.python_version(), "orange": Orange.__version__,
           "scikit-learn": sklearn.__version__, "numpy": np.__version__}
    from importlib.metadata import PackageNotFoundError, version
    for name in ("xgboost", "catboost"):
        try:
            out[name] = version(name)
        except PackageNotFoundError:
            pass
    return out


def _processor():
    return sysctl("machdep.cpu.brand_string") or platform.processor() or platform.machine()


class KnowledgeBase:
    """Una base abierta. Se puede usar desde varios hilos."""

    def __init__(self, path, connection):
        self.path = path
        self._db = connection
        self._lock = threading.RLock()

    # - abrir y cerrar -
    @classmethod
    def create(cls, path, name, description=""):
        if os.path.exists(path):
            raise KnowledgeError("The file {} already exists.", os.path.basename(path))
        db = _connect(path)
        with db:
            db.execute("PRAGMA application_id = %d" % APPLICATION_ID)
            db.execute("PRAGMA user_version = %d" % SCHEMA_VERSION)
            for table, columns in _TABLES.items():
                extra = ", UNIQUE(dataset, algorithm, version, protocol)" \
                    if table == "runs" else ""
                db.execute("CREATE TABLE %s (%s%s)" % (
                    table, ", ".join('"%s" %s' % c for c in columns.items()), extra))
            db.executemany("INSERT INTO meta VALUES (?, ?)",
                           [("name", name), ("description", description), ("created", now())])
        return cls(path, db)

    @classmethod
    def open(cls, path, read_only=False):
        """Abre una base propia. ``read_only``: la de fábrica, que está dentro del paquete."""
        if not os.path.isfile(path):
            raise KnowledgeError("The file {} does not exist.", os.path.basename(path))
        try:
            db = _connect(path, read_only)
            _check_schema(db)
        except sqlite3.DatabaseError as e:
            raise KnowledgeError("This file is not a knowledge base.") from e
        return cls(path, db)

    def close(self):
        with self._lock:
            self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    @contextmanager
    def _write(self):
        with self._lock, self._db:          # confirma, o deshace todo si hay un error
            yield self._db

    def _read(self, query, args=()):
        with self._lock:
            return self._db.execute(query, args).fetchall()

    # - ficha -
    def get(self, key, default=""):
        found = self._read("SELECT value FROM meta WHERE key = ?", (key,))
        return found[0][0] if found else default

    def set(self, key, value):
        with self._write() as db:
            db.execute("INSERT INTO meta VALUES (?, ?) ON CONFLICT(key) DO UPDATE "
                       "SET value = excluded.value", (key, str(value)))

    @property
    def name(self):
        return self.get("name")

    # - escribir -
    def environment_id(self):
        text = _dump(environment())
        with self._write() as db:
            db.execute("INSERT OR IGNORE INTO environments(description) VALUES (?)", (text,))
            return db.execute("SELECT id FROM environments WHERE description = ?",
                              (text,)).fetchone()[0]

    def add_dataset(self, name, family, task, fingerprint, sketch, meta, profile,
                    original_rows, notes=(), info=None):
        """Añade un conjunto, o devuelve el que ya hay con los mismos datos."""
        from .similarity import family_key
        row = (fingerprint, name, family or family_key(name), task, profile.rows,
               profile.columns, profile.encoded, profile.classes, original_rows,
               meta.set_version, _dump(meta.values), json.dumps(sketch), _dump(info or {}),
               json.dumps(list(notes)), now())
        with self._write() as db:
            old = db.execute("SELECT id, set_version FROM datasets WHERE fingerprint = ?",
                             (fingerprint,)).fetchone()
            if old is None:
                return db.execute(
                    "INSERT INTO datasets(fingerprint, name, family, task, rows, columns, "
                    "encoded, classes, original_rows, set_version, features, sketch, info, "
                    "notes, created) VALUES (%s)" % ",".join("?" * 15), row).lastrowid
            if old[1] < meta.set_version:
                db.execute("UPDATE datasets SET set_version = ?, features = ? WHERE id = ?",
                           (meta.set_version, _dump(meta.values), old[0]))
            return old[0]

    def add_run(self, dataset, algorithm, version, protocol, result, environment_id,
                time_limit, memory_limit):
        """Guarda una medida; si ya había una igual, la sustituye."""
        real = lambda k: (float(result[k]) if result.get(k) is not None
                          and math.isfinite(result[k]) else None)
        with self._write() as db:
            db.execute(
                "INSERT OR REPLACE INTO runs(dataset, algorithm, version, protocol, status, "
                "cause, message, quality, fold_quality, folds_done, fit_cpu, fit_wall, "
                "predict_cpu, predict_wall, memory_mb, speed, time_limit, memory_limit, "
                "environment, created) VALUES (%s)" % ",".join("?" * 20),
                (dataset, algorithm, version, protocol, result["status"],
                 result.get("cause", ""), result.get("message", ""),
                 _dump(result.get("quality", {})), json.dumps(result.get("fold_quality", {})),
                 int(result.get("folds_done", 0)), *(real(k) for k in _REALS[:6]),
                 time_limit, memory_limit, environment_id, now()))

    def run_status(self, dataset, algorithm, version, protocol):
        """``(estado, límite de tiempo, límite de memoria)`` de una medida, o ``None``."""
        found = self._read("SELECT status, time_limit, memory_limit FROM runs WHERE "
                           "dataset = ? AND algorithm = ? AND version = ? AND protocol = ?",
                           (dataset, algorithm, version, protocol))
        return found[0] if found else None

    def set_family(self, dataset, family):
        with self._write() as db:
            db.execute("UPDATE datasets SET family = ? WHERE id = ?", (family, dataset))

    def remove_datasets(self, ids):
        with self._write() as db:
            db.executemany("DELETE FROM datasets WHERE id = ?", [(int(i),) for i in ids])

    # - leer -
    def datasets(self, task=None):
        """Fichas de los conjuntos, sin sus resultados."""
        names = ("id", "fingerprint", "name", "family", "task", "rows", "columns", "encoded",
                 "classes", "original_rows", "set_version", "info", "notes", "created")
        rows = self._read('SELECT %s FROM datasets %s ORDER BY id' % (
            ", ".join('"%s"' % n for n in names), "WHERE task = ?" if task else ""),
            (task,) if task else ())
        out = [dict(zip(names, r)) for r in rows]
        for d in out:
            d["info"], d["notes"] = json.loads(d["info"]), json.loads(d["notes"])
        return out

    def features(self, dataset):
        task, version, text = self._read(
            "SELECT task, set_version, features FROM datasets WHERE id = ?", (dataset,))[0]
        values = {k: (float("nan") if v is None else v) for k, v in json.loads(text).items()}
        return MetaFeatures(task, values, version)

    def runs(self, dataset=None):
        names = [n for n in _TABLES["runs"] if n != "id"]
        rows = self._read("SELECT %s FROM runs %s ORDER BY id" % (
            ", ".join(names), "WHERE dataset = ?" if dataset is not None else ""),
            (dataset,) if dataset is not None else ())
        out = [dict(zip(names, r)) for r in rows]
        for r in out:
            r["quality"], r["fold_quality"] = json.loads(r["quality"]), \
                json.loads(r["fold_quality"])
        return out

    def summary(self):
        """Cobertura, diversidad y fallos, para enseñarlos."""
        out = {"name": self.name, "datasets": {}, "families": {}, "runs": {}, "failures": []}
        for task, n, f in self._read("SELECT task, COUNT(*), COUNT(DISTINCT family) "
                                     "FROM datasets GROUP BY task"):
            out["datasets"][task], out["families"][task] = n, f
        out["runs"] = dict(self._read("SELECT status, COUNT(*) FROM runs GROUP BY status"))
        out["failures"] = [
            {"algorithm": a, "status": s, "cause": c, "runs": n} for a, s, c, n in self._read(
                "SELECT algorithm, status, cause, COUNT(*) AS n FROM runs WHERE status != 'ok'"
                " GROUP BY algorithm, status, cause ORDER BY n DESC")]
        out["cpu_hours"] = (self._read(
            "SELECT SUM((fit_cpu + predict_cpu) * folds_done) FROM runs")[0][0] or 0) / 3600
        return out

    def near_duplicates(self, threshold=.8):
        """Parejas de conjuntos que parecen muestras de los mismos datos."""
        from .similarity import likeness
        rows = [(i, n, f, t, json.loads(s)) for i, n, f, t, s in self._read(
            "SELECT id, name, family, task, sketch FROM datasets")]
        groups = {}
        for r in rows:
            groups.setdefault((r[3], r[4].get("columns")), []).append(r)
        out = []
        for same in groups.values():
            for i, a in enumerate(same):
                for b in same[i + 1:]:
                    value = likeness(a[4], b[4])
                    if value >= threshold:
                        out.append((a[0], b[0], value, a[2] == b[2]))
        return sorted(out, key=lambda r: -r[2])

    # - copiar -
    def merge(self, other):
        """Añade lo que otra base tiene y esta no. Devuelve (conjuntos, medidas) nuevos."""
        before = self._counts()
        _copy(other._db, self, lock=other._lock)
        after = self._counts()
        return after[0] - before[0], after[1] - before[1]

    def _counts(self):
        return tuple(self._read("SELECT COUNT(*) FROM " + t)[0][0]
                     for t in ("datasets", "runs"))

    def export(self, path):
        """Copia completa y compacta en otro fichero."""
        tmp = path + ".tmp"
        if os.path.exists(tmp):
            os.remove(tmp)
        out = sqlite3.connect(tmp)
        try:
            with self._lock:
                self._db.backup(out)
            out.execute("VACUUM")
        finally:
            out.close()
        os.replace(tmp, path)


def _connect(path, read_only=False):
    if read_only:
        from pathlib import Path
        db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro&immutable=1", uri=True,
                             check_same_thread=False)
    else:
        db = sqlite3.connect(path, timeout=30, check_same_thread=False)
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA trusted_schema = OFF")
    return db


def _check_schema(db):
    """Solo las tablas y columnas esperadas, sin disparadores, vistas ni índices ajenos."""
    if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        raise KnowledgeError("This file is not a knowledge base.")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > SCHEMA_VERSION:
        raise KnowledgeError("This knowledge base needs a newer version of the add-on.")
    if version < 1:
        raise KnowledgeError("This file is not a knowledge base.")
    found = set()
    for kind, name, sql in db.execute("SELECT type, name, sql FROM sqlite_master"):
        if kind == "index" and sql is None:          # los que crea SQLite para UNIQUE
            continue
        if kind != "table" or name not in _TABLES:
            raise KnowledgeError("The knowledge base has unexpected contents: {}.",
                                 str(name)[:60])
        found.add(name)
    if found != set(_TABLES):
        raise KnowledgeError("The knowledge base is incomplete.")
    for table, columns in _TABLES.items():
        info = db.execute("PRAGMA table_xinfo(%s)" % table).fetchall()
        # la última columna de table_xinfo delata las columnas calculadas
        if [r[1] for r in info] != list(columns) or any(r[6] for r in info):
            raise KnowledgeError("The knowledge base has unexpected contents: {}.", table)


def import_file(source, path, name=None):
    """Crea en ``path`` una base con el contenido, ya comprobado, de un archivo ajeno."""
    if os.path.getsize(source) > MAX_IMPORT_MB * 2 ** 20:
        raise KnowledgeError("The file is larger than {} MB.", MAX_IMPORT_MB)
    from pathlib import Path
    uri = Path(source).resolve().as_uri() + "?mode=ro&immutable=1"
    db = None
    try:
        db = sqlite3.connect(uri, uri=True)
        db.execute("PRAGMA trusted_schema = OFF")
        db.execute("PRAGMA cell_size_check = ON")
        _check_schema(db)
        if db.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
            raise KnowledgeError("The knowledge base is damaged.")
        title = db.execute("SELECT value FROM meta WHERE key = 'name'").fetchone()
        about = db.execute("SELECT value FROM meta WHERE key = 'description'").fetchone()
        out = KnowledgeBase.create(path, name or _text(title[0] if title else "?", 200),
                                   _text(about[0] if about else "", MAX_TEXT))
        try:
            _copy(db, out)
        except BaseException:
            out.close()
            os.remove(path)
            raise
        return out
    except sqlite3.DatabaseError as e:
        raise KnowledgeError("This file is not a knowledge base.") from e
    finally:
        if db is not None:
            db.close()


# -- copia validada -------------------------------------------------------------------

def _copy(db, out, lock=None):
    """Copia fila a fila de una conexión a una base, comprobando cada valor."""
    from contextlib import nullcontext
    with lock or nullcontext():
        environments = {i: _text(d, MAX_TEXT) for i, d in db.execute(
            "SELECT id, description FROM environments")}
        data_columns = [c for c in _TABLES["datasets"] if c != "id"]
        run_columns = [c for c in _TABLES["runs"] if c != "id"]
        with out._write() as target:
            env_ids = {}
            for i, text in environments.items():
                _json(text, dict)
                target.execute("INSERT OR IGNORE INTO environments(description) VALUES (?)",
                               (text,))
                env_ids[i] = target.execute(
                    "SELECT id FROM environments WHERE description = ?", (text,)).fetchone()[0]
            ids = {}
            for row in db.execute('SELECT id, %s FROM datasets' % ", ".join(
                    '"%s"' % c for c in data_columns)):
                values = _dataset_row(dict(zip(data_columns, row[1:])))
                target.execute('INSERT OR IGNORE INTO datasets(%s) VALUES (%s)' % (
                    ", ".join('"%s"' % c for c in data_columns),
                    ",".join("?" * len(data_columns))), [values[c] for c in data_columns])
                ids[row[0]] = target.execute("SELECT id FROM datasets WHERE fingerprint = ?",
                                             (values["fingerprint"],)).fetchone()[0]
            for row in db.execute("SELECT %s FROM runs" % ", ".join(run_columns)):
                values = _run_row(dict(zip(run_columns, row)), ids, env_ids)
                # una medida correcta sustituye a un fallo; si no, manda la que ya había
                target.execute(
                    "DELETE FROM runs WHERE dataset = ? AND algorithm = ? AND version = ? AND "
                    "protocol = ? AND status != 'ok' AND ? = 'ok'",
                    (values["dataset"], values["algorithm"], values["version"],
                     values["protocol"], values["status"]))
                target.execute("INSERT OR IGNORE INTO runs(%s) VALUES (%s)" % (
                    ", ".join(run_columns), ",".join("?" * len(run_columns))),
                    [values[c] for c in run_columns])


def _bad():
    return KnowledgeError("The knowledge base has values that are not valid.")


def _text(v, limit):
    if not isinstance(v, str) or len(v) > limit:
        raise _bad()
    return v


def _whole(v, low=0, high=10 ** 12):
    if not isinstance(v, int) or isinstance(v, bool) or not low <= v <= high:
        raise _bad()
    return v


def _json(text, kind):
    try:
        value = json.loads(_text(text, MAX_TEXT))
    except (ValueError, RecursionError) as e:
        raise _bad() from e
    if not isinstance(value, kind):
        raise _bad()
    return value


def _number(v):
    return v is None or (isinstance(v, (int, float)) and not isinstance(v, bool)
                         and math.isfinite(v))


def _dataset_row(d):
    for k, limit in (("fingerprint", 64), ("name", 500), ("family", 500), ("created", 40)):
        _text(d[k], limit)
    if d["task"] not in TASKS or len(d["fingerprint"]) != 64 \
            or not set(d["fingerprint"]) <= set("0123456789abcdef"):
        raise _bad()
    for k in ("rows", "columns", "encoded", "classes", "original_rows", "set_version"):
        _whole(d[k])
    values = _json(d["features"], dict)
    known = set(feature_keys(d["task"]))
    if d["set_version"] == SET_VERSION and not set(values) <= known \
            or not all(_number(v) for v in values.values()):
        raise _bad()
    shape = _json(d["sketch"], dict)
    if not isinstance(shape.get("columns"), int) or not isinstance(shape.get("shapes"), list) \
            or not all(isinstance(s, list) and s and all(_number(v) and v is not None
                                                         for v in s)
                       for s in [shape.get("target"), *shape["shapes"]]):
        raise _bad()
    _json(d["info"], dict)
    _json(d["notes"], list)
    return d


def _run_row(r, ids, env_ids):
    if r["dataset"] not in ids or r["status"] not in STATUSES:
        raise _bad()
    r["dataset"] = ids[r["dataset"]]
    r["environment"] = env_ids.get(r["environment"])
    for k, limit in (("algorithm", 100), ("protocol", 100), ("cause", 200), ("created", 40),
                     ("message", 5000)):
        _text(r[k], limit)
    _whole(r["version"], 1, 10 ** 6)
    _whole(r["folds_done"])
    for k in _REALS:
        if not _number(r[k]) or (r[k] is not None and r[k] < 0):
            raise _bad()
    quality = _json(r["quality"], dict)
    if not set(quality) <= set(LABELS) or not all(
            _number(v) and (v is None or -1.000001 <= v <= 1.000001)
            for v in quality.values()):
        raise _bad()
    folds = _json(r["fold_quality"], dict)
    if not set(folds) <= set(LABELS) or not all(isinstance(v, list) for v in folds.values()):
        raise _bad()
    return r


# -- datos de entrenamiento -----------------------------------------------------------

def training_data(bases, task, landmarks=None):
    """Junta una o varias bases en los datos con que se entrena un modelo.

    Un conjunto repetido entra una vez. Si se midió con dos protocolos, se usa el que tenga
    más resultados: las medidas de protocolos distintos no se comparan entre sí. Solo
    cuentan las versiones actuales de los algoritmos y de las meta-características.
    """
    from .recommender import DEFAULT_LANDMARKS, ModelError
    if landmarks is None:
        landmarks = DEFAULT_LANDMARKS[task]
    keys = feature_keys(task, landmarks)
    known = {a.key: a for a in algorithms(task, baselines=False)}
    names = tuple(known)
    metrics = METRICS[task]
    found = {}
    for base in bases:
        runs = {}
        for r in base.runs():
            if r["algorithm"] in known and r["version"] == known[r["algorithm"]].version:
                runs.setdefault(r["dataset"], {}).setdefault(r["protocol"], []).append(r)
        for d in base.datasets(task):
            if d["set_version"] != SET_VERSION or d["id"] not in runs:
                continue
            best = max(runs[d["id"]].values(),
                       key=lambda group: sum(r["status"] == "ok" for r in group))
            good = sum(r["status"] == "ok" for r in best)
            if good >= 2 and good > found.get(d["fingerprint"], (0,))[0]:
                found[d["fingerprint"]] = (good, d, base.features(d["id"]), best)
    if not found:
        raise ModelError("The knowledge bases have no results for this task.")
    n, a = len(found), len(names)
    quality = {m: np.full((n, a), np.nan) for m in metrics}
    seconds, failed = np.full((n, a), np.nan), np.zeros((n, a), dtype=bool)
    features = np.empty((n, len(keys)))
    labels, families = [], []
    for i, (_, d, meta, runs) in enumerate(found.values()):
        features[i] = meta.vector(keys)
        labels.append(d["name"])
        families.append(d["family"])
        for r in runs:
            j = names.index(r["algorithm"])
            # rechazado por los límites no es un fallo: no se llegó a intentar
            failed[i, j] = r["status"] not in ("ok", "refused")
            if r["fit_cpu"] is not None and r["predict_cpu"] is not None:
                seconds[i, j] = max((r["fit_cpu"] + r["predict_cpu"]) * (r["speed"] or 1), 1e-5)
            if r["status"] == "ok":
                for m in metrics:
                    v = r["quality"].get(m)
                    quality[m][i, j] = np.nan if v is None else v
    keep = ~np.isnan(quality[PRIMARY[task]]).all(0) | failed.any(0)
    return TrainingData(task, keys, features, tuple(np.array(names)[keep]),
                        {m: q[:, keep] for m, q in quality.items()}, seconds[:, keep],
                        failed[:, keep], labels, families)
