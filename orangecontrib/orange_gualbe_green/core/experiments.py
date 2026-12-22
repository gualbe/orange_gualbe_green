# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Experimentos: mide los algoritmos en los conjuntos y lo guarda en una base.

Se hace en dos fases, porque piden cosas contrarias:

1. **Tiempos y memoria**, con el ordenador tranquilo y pocos procesos a la vez. Varios
   procesos a la vez se frenan entre sí (frecuencia, caché y memoria) aunque sobren núcleos.
   Se vigila la CPU que gastan los demás programas y se repite lo que sale contaminado.
2. **Calidad**, con la validación cruzada completa y todos los núcleos. Sus tiempos no se
   guardan: qué algoritmos se quedan fuera por tardar se decide con los de la fase 1, así
   que un fallo no depende de lo ocupado que esté el ordenador.

Cada pareja conjunto × algoritmo va en su propio proceso, con un solo hilo: un fallo no afecta
a los demás y su causa queda guardada. Cada resultado se escribe en cuanto termina, así que
parar y seguir otro día no pierde nada.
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

from . import _worker, speed
from .algorithms import Profile, algorithms, get
from .cancel import Cancelled, check
from .dataset import CLASSIFICATION, DatasetError, prepare, target
from .load import LoadMonitor, psutil
from .metafeatures import extract
from .process import spawn, sysctl
from .similarity import fingerprint, sketch

PROTOCOL_VERSION = 2
STATUSES = ("ok", "timeout", "memory", "error", "crash", "refused")
TIME, QUALITY = "time", "quality"
LOAD_SECONDS = 120        # margen para arrancar y leer los datos, aparte del límite
SLOWER = .92              # velocidad, respecto a la habitual, por debajo de la que se repite


@dataclass(frozen=True)
class Config:
    folds: int = 5
    repeats: int = 0               # 0 = según las filas: 3 con menos de 500, 2 con menos de 1500
    max_rows: int = 50_000
    seed: int = 0
    time_limit: float = 600.0      # segundos de CPU para toda la validación de un algoritmo
    memory_limit_mb: float = 8192.0
    workers: int = 0               # procesos a la vez al medir la calidad; 0 = automático
    time_workers: int = 0          # ídem al medir tiempos; 0 = automático
    max_load: float = 1.0          # núcleos que otros pueden ocupar sin estropear un tiempo
    idle_wait: float = 60.0        # segundos que se espera a que el ordenador se calme
    attempts: int = 3              # veces que se mide, como mucho, un tiempo contaminado

    @property
    def protocol(self):
        """Identifica lo que hace comparables dos medidas. Los límites no forman parte."""
        text = json.dumps([PROTOCOL_VERSION, self.folds, self.repeats, self.max_rows,
                           self.seed])
        return "p%d-%s" % (PROTOCOL_VERSION, hashlib.sha256(text.encode()).hexdigest()[:12])

    def repeats_for(self, rows):
        return self.repeats or (3 if rows < 500 else 2 if rows < 1500 else 1)

    def fits(self, rows):
        """Entrenamientos de una validación completa."""
        return self.folds * self.repeats_for(rows)


@dataclass
class Item:
    """Un conjunto por medir. ``load`` se llama cuando le toca, no antes."""
    name: str
    load: Callable                 # () -> Table
    family: str = ""
    info: dict = field(default_factory=dict)      # procedencia: fuente, id, licencia…


@dataclass
class Event:
    kind: str                      # phase | dataset | started | result | waiting | dataset_error
    dataset: str = ""
    algorithm: str = ""
    result: Optional[dict] = None
    message: object = ""
    phase: str = ""                # time | quality
    done: int = 0                  # mediciones acabadas en esta fase
    known: int = 0                 # mediciones conocidas hasta ahora


def performance_cores():
    """Núcleos físicos rápidos: en los lentos los tiempos no serían comparables."""
    fast = sysctl("hw.perflevel0.physicalcpu")
    if fast and fast.isdigit():
        return int(fast)
    n = psutil.cpu_count(logical=False) if psutil is not None else None
    return n or max((os.cpu_count() or 2) // 2, 1)


def default_workers():
    """Para la calidad: deja un núcleo libre y unos 2 GB por proceso."""
    n = max(performance_cores() - 1, 1)
    if psutil is not None:
        n = min(n, max(int(psutil.virtual_memory().total / 2 ** 30 * .7 / 2), 1))
    return n


def default_time_workers():
    """Para los tiempos: uno por cada seis núcleos rápidos.

    Piloto en un M4 Max (12 rápidos), con 36 parejas y frente a medirlas solas: la CPU sale un
    2 % mayor con 2 procesos, un 5 % con 4 y un 10 % con 11, y más cuanto más dura el ajuste.
    Corregida con la velocidad, con 2 queda en un 1 % sin sesgo, lo mismo que repetir la
    medida; con 4 ya queda sesgo en los largos. Véase ``assets/piloto_tiempos.py``.
    """
    return max(performance_cores() // 6, 1)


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
    """Una medición en marcha. ``cap``: segundos de CPU a partir de los que se corta."""

    def __init__(self, prepared, algorithm, config, mode, cap):
        self.prepared, self.algorithm, self.mode = prepared, algorithm, mode
        self.cap, self.memory = cap, config.memory_limit_mb
        self.folder = tempfile.mkdtemp(prefix="run-", dir=prepared.folder)
        job = {"mode": mode, "data": prepared.folder, "folder": self.folder,
               "task": prepared.task, "algorithm": algorithm.key, "seed": config.seed,
               "parent": os.getpid(), "budget": config.time_limit / config.fits(prepared.rows)}
        path = os.path.join(self.folder, "job.json")
        _worker.write_json(path, job)
        self.log = open(os.path.join(self.folder, "log.txt"), "wb")
        self.process = spawn(
            [sys.executable, "-c", _BOOT, json.dumps([p for p in sys.path if p]), path],
            env={**os.environ, **_ONE_THREAD}, stdout=self.log, stderr=self.log)
        self.born, self.started, self.peak, self.base = time.monotonic(), None, 0.0, None
        self.cpu_start = 0.0
        try:
            self.watch = psutil.Process(self.process.pid) if psutil is not None else None
        except psutil.Error:
            self.watch = None

    def poll(self):
        """``None`` mientras sigue; si no, su resultado."""
        code = self.process.poll()
        if code is not None:
            return self._finished(code)
        now, first = time.monotonic(), False
        if self.started is None and os.path.exists(os.path.join(self.folder, "started.json")):
            self.started, first = now, True
        rss, cpu = 0.0, now - self.born
        if self.watch is not None:
            try:
                rss = self.watch.memory_info().rss / 2 ** 20
                cpu = sum(self.watch.cpu_times()[:2])
            except psutil.Error:
                return None                       # acaba de terminar: se ve en la próxima
        self.peak = max(self.peak, rss)
        if first:
            self.base, self.cpu_start = rss, cpu
        if rss > self.memory:
            return self._killed("memory", "limit")
        if self.started is None:
            return self._killed("timeout", "loading") if now - self.born > LOAD_SECONDS else None
        used = cpu - self.cpu_start
        if used > self.cap:
            if self.mode == QUALITY:
                return self._killed("timeout", "stuck")
            # se sabe que habría tardado más: vale como cota inferior
            return self._killed("timeout", "limit", fit_cpu=used, predict_cpu=0.0)
        if now - self.started > 10 * self.cap + LOAD_SECONDS:
            return self._killed("timeout", "stalled")
        return None

    def _killed(self, status, cause, **extra):
        self.stop()
        if self.peak:
            extra["memory_mb"] = max(self.peak - (self.base or 0), 0)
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
        rows = self.rows = len(ready.table)
        np.save(os.path.join(self.folder, "folds.npy"), make_folds(
            target(ready.table), ready.task, config.folds, config.repeats_for(rows),
            config.seed), allow_pickle=False)
        self.left = 0


# -- ejecución ------------------------------------------------------------------------

class _Pool:
    """Reparte las mediciones de una fase entre los procesos.

    ``plan(ready)`` devuelve ``[(algoritmo, tope de CPU)]`` de cada conjunto, y
    ``finish(ready, algoritmo, resultado)`` recibe cada medida. Al medir tiempos, leer un
    conjunto ocupa el sitio de una medición: también gasta CPU.
    """

    def __init__(self, config, mode, workers, plan, finish, event, should_stop=None):
        self.config, self.mode, self.workers = config, mode, workers
        self.plan, self.finish, self.event = plan, finish, event
        self.should_stop = should_stop
        self.monitor = LoadMonitor()
        self.queue, self.running, self.waiting = deque(), [], None

    def execute(self, items):
        items, loading, exhausted = iter(items), None, False
        root = tempfile.mkdtemp(prefix="orange-green-")
        loader = ThreadPoolExecutor(1)
        exclusive = self.mode == TIME
        try:
            while True:
                check(self.should_stop)
                self._sample()
                if loading is not None and loading[1].done():
                    self._loaded(*loading)
                    loading = None
                while self.queue and self._room(exclusive and loading is not None):
                    ready, algorithm, cap = self.queue.popleft()
                    process = _Process(ready, algorithm, self.config, self.mode, cap)
                    self.running.append(process)
                    self.event("started", ready.item.name, algorithm=algorithm.key)
                if loading is None and not exhausted and len(self.queue) < self.workers and (
                        not exclusive or len(self.running) < self.workers):
                    item = next(items, None)
                    exhausted = item is None
                    if item is not None:
                        loading = (item, loader.submit(_Ready, item, self.config, root))
                for process in list(self.running):
                    self._collect(process)
                if exhausted and loading is None and not self.queue and not self.running:
                    return
                time.sleep(.05 if exclusive else .03)
        finally:
            for process in self.running:
                process.stop()
            self.running.clear()
            loader.shutdown(wait=True, cancel_futures=True)
            shutil.rmtree(root, ignore_errors=True)

    def _sample(self, force=False):
        if self.mode == TIME:
            self.monitor.sample([p.watch for p in self.running if p.watch is not None], force)

    def _loaded(self, item, future):
        try:
            ready = future.result()
            chosen = self.plan(ready)
        except Cancelled:
            raise
        except DatasetError as e:
            self.event("dataset_error", item.name, message=e.message)
            return
        except Exception as e:  # pylint: disable=broad-except
            self.event("dataset_error", item.name, message="%s: %s" % (
                type(e).__name__, " ".join(str(e).split())[:300]))
            return
        self.event("dataset", item.name)
        ready.left = len(chosen)
        self.queue.extend((ready, a, cap) for a, cap in chosen)
        if not chosen:
            shutil.rmtree(ready.folder, ignore_errors=True)

    def _room(self, loading):
        if len(self.running) + loading >= self.workers or not _memory_free(self.config,
                                                                           self.running):
            return False
        if self.mode != TIME:
            return True
        if not self.monitor.ready:
            return False
        load = self.monitor.cores()
        if not load > self.config.max_load:           # también si no se sabe
            self.waiting = None
            return True
        now = time.monotonic()
        if self.waiting is None:
            self.waiting = now
            self.event("waiting", message=round(load, 2))
        return now - self.waiting > self.config.idle_wait

    def _collect(self, process):
        result = process.poll()
        if result is None:
            return
        self._sample(force=True)
        self.running.remove(process)
        if self.mode == TIME:
            result["load"] = self.monitor.cores(process.started or process.born)
        ready = process.prepared
        self.finish(ready, process.algorithm, result)
        shutil.rmtree(process.folder, ignore_errors=True)
        ready.left -= 1
        if not ready.left:
            shutil.rmtree(ready.folder, ignore_errors=True)


class _Usual:
    """Velocidad habitual del ordenador, para reconocer las medidas lentas."""

    def __init__(self):
        self.seen = deque(maxlen=100)
        self.first = max(speed.measure() for _ in range(3))

    def value(self):
        return float(np.median(self.seen)) if len(self.seen) >= 20 else self.first

    def clean(self, result, max_load):
        """¿Es de fiar un tiempo? Los fallos que no dependen del reloj siempre lo son."""
        if result["status"] not in ("ok", "timeout"):
            return True
        fast = result.get("speed")
        ok = not result.get("load", 0) > max_load and (
            fast is None or fast >= SLOWER * self.value())
        if fast is not None:
            self.seen.append(fast)
        return bool(ok)


def run(base, items, config=None, only=None, on_event=None, should_stop=None, retry=False,
        phases=(TIME, QUALITY)):
    """Mide ``items`` y guarda cada resultado en ``base``. Devuelve cuántas mediciones ha hecho.

    ``only``: claves de algoritmos (por defecto, todos los de la tarea). ``retry``: repite
    también los fallos. Lo que ya está medido con el mismo protocolo no se repite; un fallo
    por tiempo o memoria se repite solo si ahora el límite es mayor.

    Se llama desde un hilo propio. Si ``should_stop`` devuelve ``True``, mata los procesos
    en marcha y lanza ``Cancelled``; lo ya guardado se conserva.
    """
    config, items = config or Config(), list(items)
    total = 0
    for phase in phases:
        step = _Phase(base, config, only, on_event, should_stop, retry, phase)
        total += step.times(items) if phase == TIME else step.quality(items)
    return total


class _Phase:
    def __init__(self, base, config, only, on_event, should_stop, retry, phase):
        self.base, self.config, self.only, self.retry = base, config, only, retry
        self.on_event, self.should_stop, self.phase = on_event, should_stop, phase
        self.done = self.known = 0
        self.environment = base.environment_id()
        self.event("phase")

    def event(self, kind, dataset="", **more):
        if self.on_event is not None:
            self.on_event(Event(kind, dataset, phase=self.phase, done=self.done,
                                known=self.known, **more))

    def _dataset(self, ready):
        item = ready.item
        ready.id = self.base.add_dataset(
            name=item.name, family=item.family, task=ready.task,
            fingerprint=ready.fingerprint, sketch=ready.sketch, meta=ready.meta,
            profile=ready.profile, original_rows=ready.original_rows, notes=ready.notes,
            info=item.info)
        return [a for a in algorithms(ready.task) if self.only is None or a.key in self.only]

    def _pool(self, workers, plan, finish):
        return _Pool(self.config, self.phase, workers, plan, finish, self.event,
                     self.should_stop)

    # - tiempos -
    def times(self, items):
        config, usual = self.config, _Usual()
        workers = config.time_workers or default_time_workers()
        doubtful = {}

        def plan(ready):
            out = []
            for a in self._dataset(ready):
                old = self.base.timing(ready.id, a.key, a.version, config.protocol)
                if a.refusal(ready.profile) is None and self._time_missing(old):
                    out.append((a, 1.5 * config.time_limit / config.fits(ready.rows) + 1))
            self.known += len(out)
            return out

        def finish(ready, a, result):
            result["clean"] = usual.clean(result, config.max_load)
            result["workers"] = workers
            attempts = self.base.add_timing(ready.id, a.key, a.version, config.protocol, result,
                                            self.environment, config.time_limit,
                                            config.memory_limit_mb)
            if not result["clean"] and attempts < config.attempts:
                doubtful[id(ready.item)] = ready.item
            self.done += 1
            self.event("result", ready.item.name, algorithm=a.key, result=result)

        # lo contaminado se repite al final, cuando lo que estorbaba puede haber pasado
        while items:
            self._pool(workers, plan, finish).execute(items)
            items = list(doubtful.values())
            doubtful.clear()
        return self.done

    def _time_missing(self, old):
        if old is None:
            return True
        if not old["clean"] and old["attempts"] < self.config.attempts:
            return True
        return _repeat((old["status"], old["time_limit"], old["memory_limit"]), self.config,
                       self.retry)

    # - calidad -
    def quality(self, items):
        config = self.config

        def plan(ready):
            out = []
            for a in self._dataset(ready):
                old = self.base.run_status(ready.id, a.key, a.version, config.protocol)
                t = self.base.timing(ready.id, a.key, a.version, config.protocol)
                # se descartó por un tiempo contaminado que ya se ha vuelto a medir bien
                forgiven = old is not None and old[0] == "timeout" and old[3] != "stuck" \
                    and t is not None and t["status"] == "ok"
                if old is not None and not forgiven and not _repeat(old[:3], config, self.retry):
                    continue
                self.known += 1
                refusal = a.refusal(ready.profile)
                if refusal is not None:
                    finish(ready, a, {"status": "refused", "cause": "limit",
                                      "message": str(refusal)})
                    continue
                if t is not None and t["status"] != "ok":
                    finish(ready, a, {k: t[k] for k in ("status", "cause", "message")})
                    continue
                # solo es una red por si algo se atasca: el límite ya se ha aplicado
                expected = config.time_limit if t is None else \
                    (t["fit_cpu"] + t["predict_cpu"]) * config.fits(ready.rows)
                out.append((a, 5 * expected + 60))
            return out

        def finish(ready, a, result):
            self.base.add_run(ready.id, a.key, a.version, config.protocol, result,
                              self.environment, config.time_limit, config.memory_limit_mb)
            self.done += 1
            self.event("result", ready.item.name, algorithm=a.key, result=result)

        self._pool(config.workers or default_workers(), plan, finish).execute(items)
        return self.done


def time_pairs(items, pairs, config=None, workers=1, on_result=None, should_stop=None,
               on_event=None):
    """Mide el tiempo de unas parejas concretas sin guardarlo en ninguna base.

    ``pairs``: ``{nombre del conjunto: [claves]}``. ``on_result(nombre, clave, resultado)``.
    Sirve para comprobar si las medidas se repiten.
    """
    config = config or Config()

    def plan(ready):
        return [(get(ready.task, k), 1.5 * config.time_limit / config.fits(ready.rows) + 1)
                for k in pairs[ready.item.name]]

    def finish(ready, a, result):
        on_result(ready.item.name, a.key, dict(result, rows=ready.rows))

    def event(kind, dataset="", **more):
        if on_event is not None:
            on_event(Event(kind, dataset, phase=TIME, **more))

    _Pool(config, TIME, workers, plan, finish, event, should_stop).execute(items)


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


__all__ = ["Config", "Event", "Item", "STATUSES", "default_time_workers", "default_workers",
           "get", "make_folds", "run", "time_pairs"]
