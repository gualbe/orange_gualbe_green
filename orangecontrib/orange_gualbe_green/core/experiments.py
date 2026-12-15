# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Experimentos: mide los algoritmos en los conjuntos y lo guarda en una base.

Cada pareja conjunto × algoritmo se mide en su propio proceso, con un solo hilo y límites de
tiempo y de memoria: un fallo no afecta a los demás y su causa queda guardada. Cada resultado
se escribe en cuanto termina, así que parar y seguir otro día no pierde nada.
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import Callable, Optional

import numpy as np

from . import _worker
from .algorithms import Profile, algorithms, get
from .cancel import Cancelled
from .dataset import CLASSIFICATION, DatasetError, prepare, target
from .metafeatures import extract
from .process import spawn, sysctl
from .similarity import fingerprint, sketch

PROTOCOL_VERSION = 1
STATUSES = ("ok", "timeout", "memory", "error", "crash", "refused")
LOAD_SECONDS = 120        # margen para arrancar y leer los datos, aparte del límite

try:
    import psutil
except ImportError:       # no es dependencia de Orange, aunque sus instaladores la llevan
    psutil = None


@dataclass(frozen=True)
class Config:
    folds: int = 5
    repeats: int = 0               # 0 = según las filas: 3 con menos de 500, 2 con menos de 1500
    max_rows: int = 50_000
    seed: int = 0
    time_limit: float = 600.0      # segundos para toda la validación de un algoritmo
    memory_limit_mb: float = 8192.0
    workers: int = 0               # 0 = automático

    @property
    def protocol(self):
        """Identifica lo que hace comparables dos medidas. Los límites no forman parte."""
        text = json.dumps([PROTOCOL_VERSION, self.folds, self.repeats, self.max_rows,
                           self.seed])
        return "p%d-%s" % (PROTOCOL_VERSION, hashlib.sha256(text.encode()).hexdigest()[:12])

    def repeats_for(self, rows):
        return self.repeats or (3 if rows < 500 else 2 if rows < 1500 else 1)


@dataclass
class Item:
    """Un conjunto por medir. ``load`` se llama cuando le toca, no antes."""
    name: str
    load: Callable                 # () -> Table
    family: str = ""
    info: dict = field(default_factory=dict)      # procedencia: fuente, id, licencia…


@dataclass
class Event:
    kind: str                      # dataset | started | result | dataset_error
    dataset: str
    algorithm: str = ""
    result: Optional[dict] = None
    message: object = ""
    done: int = 0                  # mediciones acabadas
    known: int = 0                 # mediciones conocidas hasta ahora


def performance_cores():
    """Núcleos físicos rápidos: en los lentos los tiempos no serían comparables."""
    fast = sysctl("hw.perflevel0.physicalcpu")
    if fast and fast.isdigit():
        return int(fast)
    n = psutil.cpu_count(logical=False) if psutil is not None else None
    return n or max((os.cpu_count() or 2) // 2, 1)


def default_workers():
    """Deja un núcleo libre y unos 2 GB por proceso."""
    n = max(performance_cores() - 1, 1)
    if psutil is not None:
        n = min(n, max(int(psutil.virtual_memory().total / 2 ** 30 * .7 / 2), 1))
    return n


def make_folds(y, task, folds, repeats, seed):
    """Reparto en pliegues, igual para todos los algoritmos: repeticiones × filas."""
    n = len(y)
    out = np.empty((repeats, n), dtype=np.int8)
    for r in range(repeats):
        rs = np.random.RandomState(seed * 1000 + r)
        order = rs.permutation(n)
        if task == CLASSIFICATION:
            order = order[np.argsort(y[order], kind="stable")]
        out[r, order] = np.arange(n) % folds
    return out


# -- un proceso -----------------------------------------------------------------------

_BOOT = ("import sys, json; sys.path[:] = json.loads(sys.argv[1]); "
         "from orangecontrib.orange_gualbe_green.core._worker import main; main(sys.argv[2])")
_ONE_THREAD = {k: "1" for k in (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS", "LOKY_MAX_CPU_COUNT")}


class _Process:
    def __init__(self, prepared, algorithm, config):
        self.prepared, self.algorithm = prepared, algorithm
        self.limit, self.memory = config.time_limit, config.memory_limit_mb
        self.folder = tempfile.mkdtemp(prefix="run-", dir=prepared.folder)
        job = {"data": prepared.folder, "folder": self.folder, "task": prepared.task,
               "algorithm": algorithm.key, "seed": config.seed, "parent": os.getpid(),
               "time_limit": config.time_limit}
        path = os.path.join(self.folder, "job.json")
        _worker.write_json(path, job)
        self.log = open(os.path.join(self.folder, "log.txt"), "wb")
        self.process = spawn(
            [sys.executable, "-c", _BOOT, json.dumps([p for p in sys.path if p]), path],
            env={**os.environ, **_ONE_THREAD}, stdout=self.log, stderr=self.log)
        self.born, self.started, self.peak, self.base = time.monotonic(), None, 0.0, None
        try:
            self.watch = psutil.Process(self.process.pid) if psutil is not None else None
        except psutil.Error:
            self.watch = None

    def poll(self):
        """``None`` mientras sigue; si no, su resultado."""
        code = self.process.poll()
        if code is not None:
            return self._finished(code)
        now = time.monotonic()
        if self.started is None and os.path.exists(os.path.join(self.folder, "started.json")):
            self.started = now
        if self.watch is not None:
            try:
                rss = self.watch.memory_info().rss / 2 ** 20
            except psutil.Error:
                rss = 0.0
            self.peak = max(self.peak, rss)
            if self.started is not None and self.base is None:
                self.base = rss
            if rss > self.memory:
                return self._killed("memory", "limit")
        if self.started is not None and now - self.started > self.limit:
            return self._killed("timeout", "limit")
        if self.started is None and now - self.born > LOAD_SECONDS:
            return self._killed("timeout", "loading")
        return None

    def _killed(self, status, cause):
        self.stop()
        extra = {"memory_mb": max(self.peak - (self.base or 0), 0)} if self.peak else {}
        return {"status": status, "cause": cause, **extra}

    def _finished(self, code):
        self.log.close()
        try:
            with open(os.path.join(self.folder, "result.json"), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
        with open(os.path.join(self.folder, "log.txt"), "rb") as f:
            f.seek(max(os.path.getsize(f.name) - 400, 0))
            tail = " ".join(f.read().decode("utf-8", "replace").split())
        return {"status": "crash", "cause": "exit %d" % code, "message": tail}

    def stop(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.log.close()


# -- un conjunto ----------------------------------------------------------------------

class _Ready:
    """Conjunto preparado en disco, con sus meta-características y su huella."""

    def __init__(self, item, config, root):
        table = item.load()
        ready = prepare(table, config.max_rows, config.folds, config.seed)
        self.item, self.task, self.notes = item, ready.task, ready.notes
        self.original_rows = ready.original_rows
        self.fingerprint = fingerprint(ready.table)
        self.sketch = sketch(ready.table)
        self.meta = extract(ready.table)
        self.profile = Profile.of(ready.table)
        self.folder = tempfile.mkdtemp(prefix="data-", dir=root)
        _worker.save_table(ready.table, self.folder)
        rows = len(ready.table)
        np.save(os.path.join(self.folder, "folds.npy"), make_folds(
            target(ready.table), ready.task, config.folds, config.repeats_for(rows),
            config.seed), allow_pickle=False)
        self.left = 0


# -- ejecución ------------------------------------------------------------------------

def run(base, items, config=None, only=None, on_event=None, should_stop=None, retry=False):
    """Mide ``items`` y guarda cada resultado en ``base``. Devuelve cuántos ha medido.

    ``only``: claves de algoritmos (por defecto, todos los de la tarea). ``retry``: repite
    también los fallos. Lo que ya está medido con el mismo protocolo no se repite; un fallo
    por tiempo o memoria se repite solo si ahora el límite es mayor.

    Se llama desde un hilo propio. Si ``should_stop`` devuelve ``True``, mata los procesos
    en marcha y lanza ``Cancelled``; lo ya guardado se conserva.
    """
    config = config or Config()
    workers = config.workers or default_workers()
    emit = on_event or (lambda event: None)
    items = iter(items)
    queue, running = deque(), []
    state = {"done": 0, "known": 0}
    environment = base.environment_id()
    root = tempfile.mkdtemp(prefix="orange-green-")
    loader = ThreadPoolExecutor(1)
    loading, exhausted = None, False

    def event(kind, dataset, **more):
        emit(Event(kind, dataset, done=state["done"], known=state["known"], **more))

    def plan(ready):
        dataset = base.add_dataset(
            name=ready.item.name, family=ready.item.family, task=ready.task,
            fingerprint=ready.fingerprint, sketch=ready.sketch, meta=ready.meta,
            profile=ready.profile, original_rows=ready.original_rows, notes=ready.notes,
            info=ready.item.info)
        for a in algorithms(ready.task):
            if only is not None and a.key not in only:
                continue
            old = base.run_status(dataset, a.key, a.version, config.protocol)
            if old is not None and not _repeat(old, config, retry):
                continue
            state["known"] += 1
            refusal = a.refusal(ready.profile)
            if refusal is not None:
                save(dataset, ready, a, {"status": "refused", "cause": "limit",
                                         "message": str(refusal)})
                continue
            queue.append((dataset, ready, a))
            ready.left += 1
        event("dataset", ready.item.name)
        if not ready.left:
            shutil.rmtree(ready.folder, ignore_errors=True)

    def save(dataset, ready, algorithm, result):
        base.add_run(dataset, algorithm.key, algorithm.version, config.protocol, result,
                     environment, config.time_limit, config.memory_limit_mb)
        state["done"] += 1
        event("result", ready.item.name, algorithm=algorithm.key, result=result)

    try:
        while True:
            if should_stop is not None and should_stop():
                raise Cancelled()
            if loading is None and not exhausted and len(queue) < workers:
                item = next(items, None)
                exhausted = item is None
                if item is not None:
                    loading = (item, loader.submit(_Ready, item, config, root))
            if loading is not None and loading[1].done():
                item, future = loading
                loading = None
                try:
                    plan(future.result())
                except Cancelled:
                    raise
                except DatasetError as e:
                    event("dataset_error", item.name, message=e.message)
                except Exception as e:  # pylint: disable=broad-except
                    event("dataset_error", item.name, message="%s: %s" % (
                        type(e).__name__, " ".join(str(e).split())[:300]))
            while queue and len(running) < workers and _memory_free(config, running):
                dataset, ready, a = queue.popleft()
                running.append((dataset, _Process(ready, a, config)))
                event("started", ready.item.name, algorithm=a.key)
            for entry in list(running):
                dataset, process = entry
                result = process.poll()
                if result is None:
                    continue
                running.remove(entry)
                save(dataset, process.prepared, process.algorithm, result)
                shutil.rmtree(process.folder, ignore_errors=True)
                process.prepared.left -= 1
                if not process.prepared.left:
                    shutil.rmtree(process.prepared.folder, ignore_errors=True)
            if exhausted and loading is None and not queue and not running:
                return state["done"]
            time.sleep(.03)
    finally:
        for _, process in running:
            process.stop()
        loader.shutdown(wait=True, cancel_futures=True)
        shutil.rmtree(root, ignore_errors=True)


def _repeat(old, config, retry):
    status, time_limit, memory_limit = old
    if status == "ok":
        return False
    if retry:
        return True
    if status == "timeout":
        return config.time_limit > time_limit
    return status == "memory" and config.memory_limit_mb > memory_limit


def _memory_free(config, running):
    """No lanza otro proceso si el ordenador anda justo de memoria."""
    if not running or psutil is None:
        return True
    return psutil.virtual_memory().available > min(config.memory_limit_mb, 4096) * 2 ** 20


def describe(config):
    return asdict(config)


__all__ = ["Config", "Event", "Item", "STATUSES", "default_workers", "get", "make_folds", "run"]
