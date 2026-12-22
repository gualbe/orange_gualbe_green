# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Cuánta CPU gastan los demás programas mientras se mide.

Un tiempo tomado con el ordenador ocupado no vale. Se resta, de toda la CPU gastada por el
sistema, la de este proceso y la de los que ha lanzado; lo que queda es ajeno.

En los Mac con núcleos de dos clases solo se miran los de rendimiento, que es donde se mide:
macOS deja en los de eficiencia sus tareas de fondo (Spotlight, fotos…), que pueden durar horas
y no estorban.
"""
import time
from collections import deque

from .process import sysctl

try:
    import psutil
except ImportError:       # no es dependencia de Orange, aunque sus instaladores la llevan
    psutil = None

PERIOD = .5               # segundos entre muestras
WINDOW = 3.0              # intervalo mínimo: en menos, los contadores son muy gruesos


class LoadMonitor:
    """Hay que llamar a ``sample`` a menudo con los procesos propios que siguen vivos."""

    def __init__(self):
        self._samples = deque(maxlen=50_000)
        self._last_seen, self._gone = {}, 0.0
        # los de eficiencia van primero en la lista del sistema
        slow, fast = (sysctl("hw.perflevel%d.physicalcpu" % i) or "" for i in (1, 0))
        self._fast = int(fast) if slow.isdigit() and int(slow) and fast.isdigit() else 0

    def sample(self, processes=(), force=False):
        now = time.monotonic()
        if psutil is None or (not force and self._samples
                              and now - self._samples[-1][0] < PERIOD):
            return
        cores = psutil.cpu_times(percpu=True)[-self._fast:] if self._fast \
            else [psutil.cpu_times()]
        busy = sum(sum(t) - t.idle - getattr(t, "iowait", 0) - getattr(t, "guest", 0)
                   for t in cores)
        self._samples.append((now, busy - self._ours(processes)))

    def _ours(self, processes):
        alive = {}
        for p in processes:
            try:
                c = p.cpu_times()
                alive[p.pid] = c.user + c.system
            except psutil.Error:
                alive[p.pid] = self._last_seen.get(p.pid, 0.0)
        try:
            import resource
            ended = sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])
            own = sum(resource.getrusage(resource.RUSAGE_SELF)[:2])
        except ImportError:                    # Windows: lo último que se vio de cada uno
            self._gone += sum(v for k, v in self._last_seen.items() if k not in alive)
            ended, own = self._gone, time.process_time()
        self._last_seen = alive
        return own + ended + sum(alive.values())

    @property
    def ready(self):
        """¿Hay ya muestras bastantes para saber si el ordenador está tranquilo?"""
        return psutil is None or (
            len(self._samples) > 1 and self._samples[-1][0] - self._samples[0][0] >= WINDOW)

    def cores(self, since=None):
        """Núcleos ocupados por otros, de media, desde ``since``. NaN si no se sabe."""
        if len(self._samples) < 2:
            return float("nan")
        end, used = self._samples[-1]
        start = min(since if since is not None else end, end - WINDOW)
        first = self._samples[0]
        for s in reversed(self._samples):
            if s[0] <= start:
                first = s
                break
        width = end - first[0]
        return max((used - first[1]) / width, 0.0) if width > .2 else float("nan")
