# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Carpeta del add-on: bases de conocimiento y modelos de recomendación con versiones.

    <datos de Orange>/orange_gualbe_green/
        knowledge/<id>.greenkb            SQLite
        models/<id>/about.json            nombre, notas, versión activa
        models/<id>/v0001/model.json      parámetros, validación, procedencia
        models/<id>/v0001/arrays.npz      bosque y datos, sin pickle
        active.json                       modelo en uso

Una versión guardada no se modifica nunca: volver a una anterior es solo activarla. La
carpeta no depende de la versión de Orange, así que actualizarlo no pierde nada.
"""
import hashlib
import io
import json
import os
import re
import shutil
import tempfile
import unicodedata
import zipfile
from dataclasses import dataclass, field

import numpy as np

from ..i18n import LocalizedError
from .algorithms import algorithms
from .dataset import TASKS
from .knowledge import EXTENSION, KnowledgeBase, import_file, now
from .metafeatures import BY_KEY, SET_VERSION
from .recommender import METRICS, Forest, ModelError, TaskModel, TrainingData

MODEL_FORMAT = 1
MODEL_EXTENSION = ".greenmodel"
MAX_MODEL_MB = 512
FACTORY = "factory"
_FACTORY_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "factory")


class StoreError(LocalizedError):
    """Operación imposible en el almacén (el mensaje dice por qué)."""


def default_root():
    from Orange.misc import environ
    return os.path.join(environ.data_dir(versioned=False), "orange_gualbe_green")


def write_atomic(path, data):
    """Escribe y sincroniza en un temporal, y lo pone en su sitio de un golpe."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _write_json(path, value):
    write_atomic(path, json.dumps(value, ensure_ascii=False, indent=1).encode("utf-8"))


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _files(folder):
    return os.listdir(folder) if os.path.isdir(folder) else []


def slug(name):
    text = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60] or "item"


# -- un modelo completo ---------------------------------------------------------------

@dataclass
class Recommender:
    """Modelo de recomendación: una parte por tarea y de dónde ha salido."""
    tasks: dict                                   # tarea -> TaskModel
    validation: dict = field(default_factory=dict)     # tarea -> Validation.as_dict()
    sources: list = field(default_factory=list)   # bases usadas: nombre, conjuntos…
    notes: str = ""

    def to_bytes(self):
        """``(model.json, arrays.npz)``."""
        arrays, spec = {}, {"format": MODEL_FORMAT, "set_version": SET_VERSION, "tasks": {},
                            "validation": _finite(self.validation), "sources": self.sources,
                            "notes": self.notes}
        for task, m in self.tasks.items():
            d = m.data
            spec["tasks"][task] = {
                "params": m.params, "features": list(d.feature_keys),
                "algorithms": list(d.algorithms), "metrics": list(d.quality),
                "names": list(d.names), "families": list(d.families)}
            arrays.update({
                task + "/features": d.features, task + "/seconds": d.seconds,
                task + "/failed": d.failed,
                **{"%s/quality/%s" % (task, k): q for k, q in d.quality.items()},
                **{"%s/forest/%s" % (task, k): getattr(m.forest, k) for k in _FOREST}})
        buffer = io.BytesIO()
        np.savez_compressed(buffer, **arrays)
        data = buffer.getvalue()
        spec["arrays_sha256"] = hashlib.sha256(data).hexdigest()
        return json.dumps(spec, ensure_ascii=False).encode("utf-8"), data

    @classmethod
    def from_bytes(cls, text, data):
        """Reconstruye un modelo comprobándolo todo: puede venir de cualquiera."""
        try:
            return cls._parse(json.loads(text.decode("utf-8")), data)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, OSError,
                EOFError, RecursionError, OverflowError, zipfile.BadZipFile) as e:
            raise ModelError("The model file is damaged.") from e

    @classmethod
    def _parse(cls, spec, data):
        if spec["format"] > MODEL_FORMAT:
            raise ModelError("This model needs a newer version of the add-on.")
        if spec["set_version"] != SET_VERSION:
            raise ModelError("This model was trained with other meta-features: train it again.")
        if hashlib.sha256(data).hexdigest() != spec["arrays_sha256"]:
            raise ModelError("The model file is damaged.")
        _check_sizes(data)
        tasks = {}
        with np.load(io.BytesIO(data), allow_pickle=False) as arrays:
            for task, s in spec["tasks"].items():
                if task not in TASKS:
                    raise ValueError(task)
                tasks[task] = _task_model(task, s, arrays)
        if not tasks:
            raise ValueError("empty")
        reports = {t: _report(t, v) for t, v in spec.get("validation", {}).items() if t in tasks}
        return cls(tasks, {t: v for t, v in reports.items() if v}, _origins(spec.get("sources")),
                   str(spec.get("notes", "")))


def _report(task, value):
    """La validación de un archivo, o ``None`` si no es una de verdad: se enseña al usuario."""
    from .validation import Validation
    names = {a.key for a in algorithms(task)}
    try:
        v = Validation(**value)
    except TypeError:
        return None
    numbers = {k: x for k, x in v.as_dict().items() if k not in ("metric", "fixed_name")}
    if v.metric not in METRICS[task] or v.fixed_name not in names or not all(
            x is None or isinstance(x, (int, float)) and not isinstance(x, bool)
            for x in numbers.values()):
        return None
    return v.as_dict()


def _origins(sources):
    """Las bases con que se entrenó: nombre, conjuntos y familias."""
    return [{"name": str(s["name"])[:200],
             **{k: {t: int(n) for t, n in s[k].items() if t in TASKS}
                for k in ("datasets", "families")}} for s in sources or []]


_FOREST = ("roots", "feature", "threshold", "left", "right")


def _finite(value):
    if isinstance(value, dict):
        return {k: _finite(v) for k, v in value.items()}
    return None if isinstance(value, float) and not np.isfinite(value) else value


def _check_sizes(data):
    """El tamaño descomprimido se mira antes de descomprimir."""
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(z.infolist()) > 100 or sum(i.file_size for i in z.infolist()) \
                > MAX_MODEL_MB * 2 ** 20:
            raise ModelError("The model file is too large.")


def _strings(values):
    values = list(values)
    if not all(isinstance(v, str) for v in values):
        raise ValueError("text expected")
    return values


def _task_model(task, s, arrays):
    features, names = tuple(_strings(s["features"])), _strings(s["names"])
    keys, families = tuple(_strings(s["algorithms"])), _strings(s["families"])
    metrics = _strings(s["metrics"])
    n, a = len(names), len(keys)
    if len(families) != n or not metrics or metrics[0] != METRICS[task][0] \
            or not set(metrics) <= set(METRICS[task]) \
            or not all(k in BY_KEY and task in BY_KEY[k].tasks for k in features):
        raise ValueError("contents")

    def read(name, shape, kind):
        v = arrays[task + "/" + name]
        if v.dtype.kind not in kind or (shape is not None and v.shape != shape):
            raise ValueError(name)
        if v.dtype.kind == "f" and np.isinf(v).any():
            raise ValueError(name)
        return v

    data = TrainingData(
        task, features, read("features", (n, len(features)), "f").astype(float), keys,
        {m: read("quality/" + m, (n, a), "f").astype(float) for m in metrics},
        read("seconds", (n, a), "f").astype(float), read("failed", (n, a), "b"), names,
        families)
    kinds = {"threshold": "f"}
    parts = {k: read("forest/" + k, None, kinds.get(k, "i")) for k in _FOREST}
    if any(v.ndim != 1 for v in parts.values()):
        raise ValueError("forest")
    forest = Forest(**parts)
    forest.check(len(features))
    params = {k: float(s["params"][k]) for k in ("max_features", "prior")}
    params.update({k: int(s["params"][k]) for k in ("n_trees", "min_leaf", "seed")})
    if not 0 <= params["prior"] <= 1e6:
        raise ValueError("prior")
    return TaskModel.restore(data, forest, params)


# -- almacén --------------------------------------------------------------------------

@dataclass(frozen=True)
class ModelRef:
    model: str
    version: int


class Store:
    def __init__(self, root=None):
        self.root = root or default_root()
        self.knowledge_dir = os.path.join(self.root, "knowledge")
        self.models_dir = os.path.join(self.root, "models")

    def _ready(self):
        """Las carpetas se crean al guardar algo, no al mirar."""
        for d in (self.knowledge_dir, self.models_dir):
            os.makedirs(d, exist_ok=True)

    # - bases -
    def knowledge_bases(self):
        """``[(id, resumen)]``, la de fábrica primero; una ilegible lleva su error en ``error``."""
        out = []
        factory = [FACTORY] if os.path.exists(self._knowledge_path(FACTORY)) else []
        for key in factory + sorted(f[:-len(EXTENSION)] for f in _files(self.knowledge_dir)
                                    if f.endswith(EXTENSION) and not f.startswith(".")):
            try:
                with self.open_knowledge(key) as base:
                    out.append((key, {**base.summary(), "factory": key == FACTORY}))
            except LocalizedError as e:
                out.append((key, {"name": key, "error": e.message}))
        return out

    def _knowledge_path(self, key):
        if key == FACTORY:
            return os.path.join(_FACTORY_DIR, "knowledge" + EXTENSION)
        if slug(key) != key:
            raise StoreError("Invalid name: {}.", key)
        return os.path.join(self.knowledge_dir, key + EXTENSION)

    def _free_key(self, name, taken):
        base = key = slug(name)
        i = 2
        while taken(key):
            key, i = "%s-%d" % (base[:55], i), i + 1
        return key

    def _knowledge_taken(self, key):
        return key == FACTORY or os.path.exists(self._knowledge_path(key))

    def create_knowledge(self, name, description=""):
        self._ready()
        key = self._free_key(name, self._knowledge_taken)
        return key, KnowledgeBase.create(self._knowledge_path(key), name, description)

    def open_knowledge(self, key):
        """Abre una base. La de fábrica, en solo lectura: para ampliarla se copia antes."""
        return KnowledgeBase.open(self._knowledge_path(key), read_only=key == FACTORY)

    def copy_knowledge(self, key, name):
        """Copia editable de una base, también de la de fábrica."""
        self._ready()
        new = self._free_key(name, self._knowledge_taken)
        path = self._knowledge_path(new)
        with self.open_knowledge(key) as base:
            base.export(path)
        out = KnowledgeBase.open(path)
        out.set("name", name)
        return new, out

    def import_knowledge(self, source, name=None):
        self._ready()
        key = self._free_key(name or os.path.splitext(os.path.basename(source))[0],
                             self._knowledge_taken)
        return key, import_file(source, self._knowledge_path(key), name)

    def delete_knowledge(self, key):
        if key == FACTORY:
            raise StoreError("The built-in knowledge base cannot be changed.")
        os.remove(self._knowledge_path(key))

    # - modelos -
    def _model_dir(self, key):
        if key == FACTORY:
            return os.path.join(_FACTORY_DIR, "model")
        if slug(key) != key:
            raise StoreError("Invalid name: {}.", key)
        return os.path.join(self.models_dir, key)

    @staticmethod
    def _version_dir(folder, version):
        return os.path.join(folder, "v%04d" % int(version))

    def models(self):
        """Fichas de los modelos, el de fábrica primero; una ilegible lleva ``error``."""
        keys = [FACTORY] if os.path.isdir(self._model_dir(FACTORY)) else []
        keys += sorted(k for k in _files(self.models_dir) if slug(k) == k
                       and os.path.isfile(os.path.join(self.models_dir, k, "about.json")))
        out = []
        for key in keys:
            try:
                out.append(self.about(key))
            except StoreError as e:
                out.append({"id": key, "name": key, "factory": key == FACTORY, "versions": [],
                            "error": e.message})
        return out

    def about(self, key):
        folder = self._model_dir(key)
        try:
            about = _read_json(os.path.join(folder, "about.json"))
            versions = sorted(int(v["version"]) for v in about["versions"])
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise StoreError("The model {} cannot be read.", key) from e
        there = [v for v in versions if os.path.isdir(self._version_dir(folder, v))]
        about["versions"] = [v for v in about["versions"] if v["version"] in there]
        about.update(id=key, factory=key == FACTORY)
        return about

    def save_model(self, recommender, name=None, model=None, notes=""):
        """Guarda una versión nueva de ``model``, o la primera de un modelo nuevo."""
        self._not_factory(model)
        self._ready()
        if model is None:
            model = self._free_key(name, lambda k: k == FACTORY
                                   or os.path.exists(self._model_dir(k)))
            folder = self._model_dir(model)
            os.makedirs(folder)
            about = {"name": name, "notes": "", "created": now(), "active": None,
                     "versions": []}
        else:
            folder, about = self._model_dir(model), self.about(model)
        text, data = recommender.to_bytes()
        version = max([v["version"] for v in about["versions"]] + [0]) + 1
        while True:
            # se escribe aparte y se renombra: una versión a medias no llega a existir
            tmp = tempfile.mkdtemp(dir=folder, prefix=".tmp-")
            write_atomic(os.path.join(tmp, "arrays.npz"), data)
            write_atomic(os.path.join(tmp, "model.json"), text)
            try:
                os.rename(tmp, self._version_dir(folder, version))
                break
            except OSError:
                shutil.rmtree(tmp, ignore_errors=True)
                if not os.path.exists(self._version_dir(folder, version)):
                    raise
                version += 1             # otra sesión de Orange se ha adelantado
        about["versions"].append({
            "version": version, "created": now(), "notes": notes,
            "datasets": {t: len(m.data) for t, m in recommender.tasks.items()},
            "validation": _finite(recommender.validation), "sources": recommender.sources})
        about["active"] = version
        self._save_about(model, about)
        return ModelRef(model, version)

    def _save_about(self, key, about):
        kept = {k: v for k, v in about.items() if k not in ("id", "factory")}
        _write_json(os.path.join(self._model_dir(key), "about.json"), kept)

    @staticmethod
    def _not_factory(key):
        if key == FACTORY:
            raise StoreError("The built-in model cannot be changed.")

    def load_model(self, key, version=None):
        about = self.about(key)
        version = version or about["active"]
        folder = self._version_dir(self._model_dir(key), version)
        try:
            with open(os.path.join(folder, "model.json"), "rb") as f:
                text = f.read()
            with open(os.path.join(folder, "arrays.npz"), "rb") as f:
                data = f.read()
        except OSError as e:
            raise StoreError("Version {} of the model {} does not exist.", version,
                             about["name"]) from e
        return Recommender.from_bytes(text, data)

    def activate(self, key, version=None):
        """Pone en uso un modelo y, si se indica, una de sus versiones."""
        about = self.about(key)
        if version is not None and version != about["active"]:
            self._not_factory(key)
            if version not in [v["version"] for v in about["versions"]]:
                raise StoreError("Version {} of the model {} does not exist.", version,
                                 about["name"])
            about["active"] = version
            self._save_about(key, about)
        self._ready()
        _write_json(os.path.join(self.root, "active.json"), {"model": key})

    def active(self):
        """``ModelRef`` del modelo en uso: el elegido, el de fábrica o ``None``."""
        try:
            key = _read_json(os.path.join(self.root, "active.json"))["model"]
            return ModelRef(key, self.about(key)["active"])
        except (OSError, ValueError, KeyError, TypeError, LocalizedError):
            pass
        if os.path.isdir(self._model_dir(FACTORY)):
            return ModelRef(FACTORY, self.about(FACTORY)["active"])
        return None

    def rename(self, key, name):
        self._not_factory(key)
        about = self.about(key)
        about["name"] = str(name)
        self._save_about(key, about)

    def annotate(self, key, notes, version=None):
        self._not_factory(key)
        about = self.about(key)
        if version is None:
            about["notes"] = str(notes)
        for v in about["versions"]:
            if v["version"] == version:
                v["notes"] = str(notes)
        self._save_about(key, about)

    def delete(self, key, version=None):
        """Borra una versión (no la activa, si hay otras) o el modelo entero."""
        self._not_factory(key)
        folder, about = self._model_dir(key), self.about(key)
        if version is None or [v["version"] for v in about["versions"]] == [version]:
            shutil.rmtree(folder)
            return
        if version == about["active"]:
            raise StoreError("The active version cannot be deleted: activate another one first.")
        shutil.rmtree(self._version_dir(folder, version))
        about["versions"] = [v for v in about["versions"] if v["version"] != version]
        self._save_about(key, about)

    def export_model(self, key, path, version=None):
        about = self.about(key)
        version = version or about["active"]
        folder = self._version_dir(self._model_dir(key), version)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("about.json", json.dumps(
                {"name": about["name"], "version": version}, ensure_ascii=False))
            for f in ("model.json", "arrays.npz"):
                z.write(os.path.join(folder, f), f)
        write_atomic(os.path.abspath(path), buffer.getvalue())

    def import_model(self, path, name=None):
        """Importa como modelo nuevo. Se comprueba entero antes de guardar nada."""
        limit = MAX_MODEL_MB * 2 ** 20
        if os.path.getsize(path) > limit:
            raise ModelError("The model file is too large.")
        try:
            with zipfile.ZipFile(path) as z:
                infos = {i.filename: i for i in z.infolist()}
                if set(infos) != {"about.json", "model.json", "arrays.npz"} \
                        or sum(i.file_size for i in infos.values()) > limit:
                    raise ModelError("This file is not a recommendation model.")
                parts = {}
                for f, info in infos.items():
                    with z.open(info) as stream:       # el tamaño declarado puede mentir
                        parts[f] = stream.read(info.file_size + 1)
                    if len(parts[f]) > info.file_size:
                        raise ModelError("The model file is damaged.")
            title = json.loads(parts["about.json"].decode("utf-8"))["name"]
        except (zipfile.BadZipFile, ValueError, KeyError, TypeError, NotImplementedError,
                RuntimeError, EOFError) as e:
            raise ModelError("This file is not a recommendation model.") from e
        recommender = Recommender.from_bytes(parts["model.json"], parts["arrays.npz"])
        return self.save_model(recommender, name=name or str(title)[:200])


def train(bases, tasks=None, landmarks=None, validate_with=10, seed=0, progress=None,
          should_stop=None, repeats=1, **params):
    """Entrena y valida un ``Recommender`` con las tareas que las bases permitan.

    ``validate_with`` son los pliegues de la validación (0: sin validar) y ``repeats``, las
    veces que se repite con otra partición.
    """
    from .cancel import check
    from .knowledge import training_data
    from .validation import fit, validate
    bases = list(bases)
    out, reports, last = {}, {}, None
    wanted = list(tasks or TASKS)
    for i, task in enumerate(wanted):
        check(should_stop)
        try:
            data = training_data(bases, task, landmarks)
            step = (lambda v, i=i: progress((i + .9 * v) / len(wanted))) if progress else None
            model = fit(data, seed=seed, **params)
            if validate_with:
                reports[task] = validate(data, folds=validate_with, seed=seed, progress=step,
                                         should_stop=should_stop, repeats=repeats,
                                         **params)[0].as_dict()
            out[task] = model
        except ModelError as e:
            last = e
    if not out:
        raise last
    sources = [{"name": b.name, **{k: b.summary()[k] for k in ("datasets", "families")}}
               for b in bases]
    return Recommender(out, reports, sources)
