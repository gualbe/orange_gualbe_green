# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""OpenML (https://www.openml.org) y sus colecciones revisadas."""
import math
from dataclasses import replace

from ..dataset import CLASSIFICATION, REGRESSION
from .base import Entry, Source, description
from .http import SourceError

API = "https://www.openml.org/api/v1/json/"
PAGE = 10_000
# Colecciones: clave -> (identificador del estudio, tarea, nombre)
SUITES = {
    "cc18": (99, CLASSIFICATION, "OpenML-CC18"),
    "ctr23": (353, REGRESSION, "OpenML-CTR23"),
    "amlb-c": (271, CLASSIFICATION, "AutoML Benchmark (classification)"),
    "amlb-r": (269, REGRESSION, "AutoML Benchmark (regression)"),
}


def _number(text, kind=int):
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return kind(value) if math.isfinite(value) and value >= 0 else None


class OpenML(Source):
    key = "openml"
    name = "OpenML"

    def suites(self, refresh=False, should_stop=None):
        """Colecciones de cada conjunto: id -> claves."""
        out = {}
        for key, (study, _, _) in SUITES.items():
            answer = self.http.json(API + "study/%d" % study, refresh=refresh,
                                    should_stop=should_stop)
            try:
                ids = answer["study"]["data"]["data_id"]
            except (KeyError, TypeError) as e:
                raise SourceError("The server sent an answer that cannot be read.") from e
            for i in ids:
                out.setdefault(str(i), []).append(key)
        return out

    def entries(self, refresh=False, progress=None, should_stop=None):
        suites = self.suites(refresh, should_stop)
        out, offset = [], 0
        while True:
            url = API + "data/list/status/active/limit/%d" % PAGE
            if offset:
                url += "/offset/%d" % offset
            try:
                rows = self.http.json(url, refresh=refresh,
                                      should_stop=should_stop)["data"]["dataset"]
            except SourceError as e:
                # OpenML responde con un error 412 cuando una página está vacía
                if offset and "412" in str(e):
                    break
                raise
            except (KeyError, TypeError) as e:
                raise SourceError("The server sent an answer that cannot be read.") from e
            out += [_entry(r, suites) for r in rows]
            if progress is not None:
                progress(len(out), None)
            if len(rows) < PAGE:
                break
            offset += PAGE
        return out

    def details(self, entry, should_stop=None):
        try:
            d = self.http.json(API + "data/" + entry.id,
                               should_stop=should_stop)["data_set_description"]
        except (KeyError, TypeError) as e:
            raise SourceError("The server sent an answer that cannot be read.") from e
        listed = lambda v: [] if not v else v if isinstance(v, list) else str(v).split(",")
        return replace(entry, licence=str(d.get("licence") or ""), extra={
            **entry.extra,
            "url": "https://www.openml.org/data/v1/download/%s" % d.get("file_id"),
            "md5": d.get("md5_checksum") or None, "target": d.get("default_target_attribute"),
            "ignore": listed(d.get("ignore_attribute")) + listed(d.get("row_id_attribute")),
            "about": description(d.get("description")), "tags": listed(d.get("tag")),
            "origin": str(d.get("original_data_url") or ""), "format": d.get("format")})

    def _read(self, entry, data):
        from .readers import read_arff
        target = str(entry.extra.get("target") or "")
        if not target or "," in target:
            raise SourceError("The dataset does not say which column is the target.")
        return read_arff(data, target, entry.task, entry.extra.get("ignore", ()), entry.name)


def _entry(row, suites):
    q = {x["name"]: x["value"] for x in row.get("quality", ())}
    rows, total = _number(q.get("NumberOfInstances")), _number(q.get("NumberOfFeatures"))
    classes = _number(q.get("NumberOfClasses"))
    missing = _number(q.get("NumberOfMissingValues"))
    task = CLASSIFICATION if (classes or 0) >= 2 else REGRESSION if classes == 0 else None
    symbolic = _number(q.get("NumberOfSymbolicFeatures"))
    if symbolic and task == CLASSIFICATION:
        symbolic -= 1                                  # el objetivo
    key = str(row["did"])
    return Entry(
        "openml", key, str(row["name"]), task, rows, total - 1 if total else None,
        classes or None, symbolic, missing / (rows * total) if missing and rows and total
        else 0.0 if missing == 0 else None, _number(q.get("MinorityClassSize")) or None,
        page="https://www.openml.org/d/" + key, suites=tuple(suites.get(key, ())),
        extra={"version": row.get("version"), "format": row.get("format"),
               "uploader_md5": row.get("md5_checksum") or ""})
