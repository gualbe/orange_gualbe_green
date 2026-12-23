# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Lo común a todas las fuentes: la ficha de un conjunto, los filtros y la descarga."""
import copy
import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass, field, replace
from typing import Optional

from ..dataset import CLASSIFICATION, REGRESSION
from ..similarity import family_key
from .http import DEFAULT_MAX_MB, Http, SourceError  # noqa: F401


@dataclass(frozen=True)
class Entry:
    """Ficha de un conjunto de una fuente. ``None`` = la fuente no lo dice."""
    source: str
    id: str
    name: str
    task: Optional[str] = None
    rows: Optional[int] = None
    columns: Optional[int] = None          # sin contar el objetivo
    classes: Optional[int] = None
    categorical: Optional[int] = None
    missing: Optional[float] = None        # proporción de celdas
    minority: Optional[int] = None         # filas de la clase menor
    licence: str = ""
    page: str = ""                         # página para personas
    size: Optional[int] = None             # bytes de la descarga
    family: str = ""
    suites: tuple = ()
    extra: dict = field(default_factory=dict, hash=False, compare=False)

    @property
    def key(self):
        return "%s:%s" % (self.source, self.id)


@dataclass(frozen=True)
class Filter:
    text: str = ""
    task: Optional[str] = None
    min_rows: int = 0
    max_rows: Optional[int] = None
    min_columns: int = 0
    max_columns: Optional[int] = None
    max_classes: Optional[int] = None
    missing: Optional[bool] = None
    categorical: Optional[bool] = None
    suite: Optional[str] = None
    one_per_family: bool = False

    def accepts(self, e):
        within = lambda v, low, high: (v is None and not low and high is None) or (
            v is not None and v >= low and (high is None or v <= high))
        words = self.text.lower().split()
        where = (e.name + " " + e.id + " " + str(e.extra.get("about", ""))).lower()
        return (all(w in where for w in words)
                and (self.task is None or e.task == self.task)
                and within(e.rows, self.min_rows, self.max_rows)
                and within(e.columns, self.min_columns, self.max_columns)
                and (self.max_classes is None or (e.classes or 0) <= self.max_classes)
                and (self.missing is None or bool(e.missing) == self.missing)
                and (self.categorical is None or bool(e.categorical) == self.categorical)
                and (self.suite is None or self.suite in e.suites))


def search(entries, criteria):
    """Fichas que cumplen el filtro; con ``one_per_family``, la primera de cada familia."""
    out, seen = [], set()
    for e in entries:
        if not criteria.accepts(e):
            continue
        family = e.family or family_key(e.name)
        if criteria.one_per_family and (e.task, family) in seen:
            continue
        seen.add((e.task, family))
        out.append(e)
    return out


_OPEN = re.compile(
    r"^(public(ly available)?|public domain.*|.*\bcc[ _-]?0\b.*|cc[ _-]*by([ _-]*sa)?[ _-]*([1-4]([.,]\d)?"
    r"( int.*| license| licence)?)?|.*creative commons attribution(-sharealike)?( [1-4]\.0.*)?|"
    r".*publicdomain.*|mit\b.*|.*\bodbl\b.*|open data(base| commons).*|pddl.*|"
    r"(.*\b)?apache[ -]2.*|bsd\b.*|l?gpl\b.*|agpl\b.*)$", re.I)
_CLOSED = re.compile(r"(\bnc\b|non-?commercial|\bnd\b|no-?deriv|proprietary|restricted|"
                     r"all rights|copyright|research only|academic)", re.I)


def licence_status(licence):
    """``open``, ``restricted`` o ``unknown``."""
    text = str(licence or "").strip()
    if not text:
        return "unknown"
    if _CLOSED.search(text):
        return "restricted"
    return "open" if _OPEN.match(text) else "unknown"


# «None yet. See our contributing guide…» en PMLB y la plantilla sin rellenar de OpenML
_FILLER = re.compile(r"\s*none yet\b.{0,80}", re.I)
_TEMPLATE = re.compile(r"\b(author|source|please cite)\b(?=\W*:)|\b(date )?unknown\b", re.I)


def description(text):
    """La descripción que da la fuente, o ``""`` si solo es un texto de relleno."""
    text = str(text or "").strip()
    if _FILLER.fullmatch(text) or not re.search(r"\w", _TEMPLATE.sub("", text)):
        return ""
    return text[:4000]


class Listing(list):
    """Fichas de un listado; ``missing``, cuántas no se han podido pedir."""
    missing = 0


class Source:
    """Una fuente conectada. Las subclases dan ``entries``, ``details`` y ``_read``."""
    key = ""
    name = ""
    online = True
    by_batches = False           # ``entries`` admite ``partial(fichas hasta ahora, total)``

    def __init__(self, root, http=None):
        self.root = root
        self.http = http or Http(os.path.join(root, "cache"))

    def entries(self, refresh=False, progress=None, should_stop=None):
        """Todas las fichas, con lo que dice el listado de la fuente."""
        raise NotImplementedError

    def cached_entries(self, should_stop=None):
        """El listado guardado la última vez, sin usar la red, o ``None`` si no hay."""
        try:
            return self._offline().entries(should_stop=should_stop)
        except SourceError:
            return None

    def _offline(self):
        """Una copia que solo usa la caché: otro hilo puede estar descargando con esta."""
        twin = copy.copy(self)
        twin.http = Http(self.http.cache_dir)
        twin.http.offline = True
        return twin

    def details(self, entry, should_stop=None):
        """La ficha completa: licencia, objetivo, dirección y huella de la descarga."""
        return entry

    def search(self, criteria=Filter(), **kwargs):
        return search(self.entries(**kwargs), criteria)

    # - descarga -
    def _folder(self, entry):
        if not re.fullmatch(r"[A-Za-z0-9._+\-]{1,200}", entry.id) or entry.id.startswith("."):
            raise SourceError("Invalid name: {}.", entry.id[:80])
        return os.path.join(self.root, "downloads", self.key, entry.id)

    def is_downloaded(self, entry):
        return os.path.exists(os.path.join(self._folder(entry), "entry.json"))

    def download(self, entry, max_mb=DEFAULT_MAX_MB, progress=None, should_stop=None):
        """Descarga el conjunto, si no está ya, y devuelve su ficha completa."""
        folder = self._folder(entry)
        record = os.path.join(folder, "entry.json")
        if os.path.exists(record):
            saved = self._saved(record)
            if saved is not None and _sha256(os.path.join(folder, "data")) \
                    == saved.extra.get("sha256"):
                return saved
        entry = self.details(entry, should_stop)
        url = entry.extra.get("url")
        if not url:
            raise SourceError("The source gives no address for this dataset.")
        sha = self.http.download(url, os.path.join(folder, "data"), max_mb,
                                 entry.extra.get("md5"), entry.extra.get("expected_sha256"),
                                 progress, should_stop)
        entry = replace(entry, extra={**entry.extra, "sha256": sha})
        from ..store import write_atomic
        write_atomic(record, json.dumps(asdict(entry), ensure_ascii=False).encode("utf-8"))
        return entry

    @staticmethod
    def _saved(record):
        try:
            with open(record, encoding="utf-8") as f:
                values = json.load(f)
            values["suites"] = tuple(values["suites"])
            if "about" in values["extra"]:          # las guardadas por la 0.1 traen el relleno
                values["extra"]["about"] = description(values["extra"]["about"])
            return Entry(**values)
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def load(self, entry, max_mb=DEFAULT_MAX_MB, progress=None, should_stop=None):
        """Tabla de Orange del conjunto; lo descarga si hace falta."""
        from .readers import read_bytes
        entry = self.download(entry, max_mb, progress, should_stop)
        return self._read(entry, read_bytes(os.path.join(self._folder(entry), "data")))

    def _read(self, entry, data):
        raise NotImplementedError

    def forget(self, entry):
        """Borra la copia descargada."""
        import shutil
        shutil.rmtree(self._folder(entry), ignore_errors=True)


def _sha256(path):
    try:
        with open(path, "rb") as f:
            digest = hashlib.sha256()
            while block := f.read(1 << 20):
                digest.update(block)
            return digest.hexdigest()
    except OSError:
        return None


def provenance(entry):
    """Lo que se guarda en una base sobre el origen de un conjunto."""
    return {"source": entry.source, "id": entry.id, "page": entry.page,
            "licence": entry.licence, "sha256": entry.extra.get("sha256", "")}


def item(source, entry, **kwargs):
    """``experiments.Item`` de una ficha: se descarga cuando le toca."""
    from ..experiments import Item
    return Item(entry.name, lambda: source.load(entry, **kwargs),
                entry.family or family_key(entry.name), provenance(entry))


__all__ = ["CLASSIFICATION", "REGRESSION", "Entry", "Filter", "Source", "SourceError",
           "description", "item", "licence_status", "provenance", "search"]
