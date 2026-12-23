# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""UCI Machine Learning Repository (https://archive.ics.uci.edu).

Solo ofrece los conjuntos que UCI sirve ya como un único CSV con sus columnas descritas.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from ..cancel import Cancelled
from ..dataset import CLASSIFICATION, REGRESSION
from .base import Entry, Listing, Source, description
from .http import SourceError, Unreachable

API = "https://archive.ics.uci.edu/api/"
PATIENCE = 4                    # fichas sin respuesta antes de dejar de preguntar
BATCH_SECONDS = 1.0             # cada cuánto se enseña lo que ha llegado
LICENCE = "CC BY 4.0"           # la que UCI aplica a los conjuntos donados


class UCI(Source):
    key = "uci"
    name = "UCI"
    by_batches = True

    def entries(self, refresh=False, progress=None, should_stop=None, partial=None):
        """El listado solo trae nombres: se piden las fichas, cuatro a la vez, con caché.

        Si el servidor deja de contestar, no se insiste con cada una de las que faltan: sale lo
        que se tiene, y ``missing`` dice cuántas faltan. Al pedirlo otra vez, sigue por ahí.
        """
        try:
            listed = self.http.json(API + "datasets/list?filter=python", refresh=refresh,
                                    should_stop=should_stop)["data"]
            ids = [str(int(r["id"])) for r in listed]
        except (KeyError, TypeError, ValueError) as e:
            raise SourceError("The server sent an answer that cannot be read.") from e
        out, offline, silent, lost = Listing(), self._offline(), [], None

        def one(key):
            """La ficha, ``None`` si está rota (no impide ver las demás) o el error de red."""
            problem = None
            if len(silent) < PATIENCE:
                try:
                    found = self._entry(key, refresh, should_stop)
                    silent.clear()
                    return found
                except Unreachable as e:
                    problem = e
                    silent.append(key)
                except SourceError:
                    return None
            try:
                return offline._entry(key)           # la guardada, aunque sea antigua
            except Unreachable as e:
                return problem or e
            except SourceError:
                return None

        shown = time.monotonic()
        with ThreadPoolExecutor(4) as pool:
            futures = [pool.submit(one, k) for k in ids]
            try:
                for done, f in enumerate(futures, 1):
                    found = f.result()
                    if isinstance(found, Unreachable):
                        out.missing += 1
                        lost = lost or found
                    elif found is not None:
                        out.append(found)
                    if progress is not None:
                        progress(done, len(ids))
                    if partial is not None and time.monotonic() - shown >= BATCH_SECONDS:
                        partial(out[:], len(ids))
                        shown = time.monotonic()
            except Cancelled:
                for f in futures:
                    f.cancel()
                raise
        if lost is not None and not out:
            raise lost
        return out

    def _entry(self, key, refresh=False, should_stop=None):
        try:
            d = self.http.json(API + "dataset?id=" + key, max_age=30 * 86400, refresh=refresh,
                               should_stop=should_stop)["data"]
            # el lector quita los espacios de la cabecera; aquí también, o no coinciden
            variables = [{**v, "name": str(v["name"]).strip()} for v in d.get("variables") or ()]
            targets = [v for v in variables if v.get("role") == "Target"]
            features = [v for v in variables if v.get("role") == "Feature"]
            tasks = [str(t).lower() for t in d.get("tasks") or ()]
            return Entry(
                "uci", key, str(d["name"]), _task(tasks, targets), d.get("num_instances"),
                len(features) or d.get("num_features"), None,
                sum(v.get("type") in ("Categorical", "Binary") for v in features),
                None if d.get("has_missing_values") == "yes" else 0.0, licence=LICENCE,
                page=str(d.get("repository_url") or ""), extra={
                    "url": d.get("data_url"), "targets": [str(v["name"]) for v in targets],
                    "kinds": {str(v["name"]): _KINDS.get(v.get("type"), "string")
                              for v in variables},
                    "ignore": [str(v["name"]) for v in variables
                               if v.get("role") not in ("Feature", "Target")],
                    "about": description(d.get("abstract")), "area": d.get("area") or "",
                    "characteristics": d.get("characteristics") or []})
        except (KeyError, TypeError, AttributeError) as e:
            raise SourceError("The server sent an answer that cannot be read.") from e

    def details(self, entry, should_stop=None):
        return replace(entry, extra={**entry.extra, "target": _single(entry)})

    def _read(self, entry, data):
        from .readers import read_delimited
        target = _single(entry)
        others = [t for t in entry.extra["targets"] if t != target]
        kinds = {c: k for c, k in entry.extra["kinds"].items() if k != "string"}
        return read_delimited(data, target, entry.task, ",", kinds,
                              [*entry.extra["ignore"], *others], entry.name)


_KINDS = {"Categorical": "nominal", "Binary": "nominal", "Integer": "numeric",
          "Continuous": "numeric", "Date": "date"}


def _task(tasks, targets):
    kind = targets[0].get("type") if targets else None
    if kind in ("Categorical", "Binary"):
        return CLASSIFICATION
    if "regression" in tasks and "classification" not in tasks:
        return REGRESSION
    if "classification" in tasks and "regression" not in tasks:
        return CLASSIFICATION
    return REGRESSION if kind == "Continuous" else None


def _single(entry):
    targets = entry.extra.get("targets") or []
    if not targets:
        raise SourceError("The dataset does not say which column is the target.")
    return targets[0]
