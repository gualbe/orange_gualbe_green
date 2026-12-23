# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Penn Machine Learning Benchmarks (https://epistasislab.github.io/pmlb/)."""
import csv
import io
from dataclasses import replace

from ..dataset import CLASSIFICATION, REGRESSION
from .base import Entry, Source, description
from .http import SourceError

RAW = "https://raw.githubusercontent.com/EpistasisLab/pmlb/master/"
FILES = "https://media.githubusercontent.com/media/EpistasisLab/pmlb/master/datasets/"
LICENCE = "MIT (PMLB); original sources have their own terms"


class PMLB(Source):
    key = "pmlb"
    name = "PMLB"

    def entries(self, refresh=False, progress=None, should_stop=None):
        text = self.http.text(RAW + "pmlb/all_summary_stats.tsv", refresh=refresh,
                              should_stop=should_stop)
        out = []
        try:
            for r in csv.DictReader(io.StringIO(text), delimiter="\t"):
                task = {"classification": CLASSIFICATION, "regression": REGRESSION}.get(r["task"])
                binary, nominal = int(r["n_binary_features"]), int(r["n_categorical_features"])
                name = r["dataset"]
                out.append(Entry(
                    "pmlb", name, name, task, int(r["n_instances"]), int(r["n_features"]),
                    int(float(r["n_classes"])) if task == CLASSIFICATION else None,
                    binary + nominal, 0.0, licence=LICENCE,
                    page="https://epistasislab.github.io/pmlb/profile/%s.html" % name,
                    extra={"imbalance": float(r["imbalance"] or 0)}))
        except (KeyError, ValueError, TypeError) as e:
            raise SourceError("The server sent an answer that cannot be read.") from e
        return out

    def details(self, entry, should_stop=None):
        import yaml
        url = "%s%s/%s.tsv.gz" % (FILES, entry.id, entry.id)
        size, tag = self.http.size(url, should_stop)
        kinds, about = {}, {}
        try:
            text = self.http.text("%sdatasets/%s/metadata.yaml" % (RAW, entry.id),
                                  should_stop=should_stop)
            spec = yaml.safe_load(text) or {}
            for f in spec.get("features") or ():
                kinds[str(f["name"])] = ("numeric" if f.get("type") == "continuous"
                                         else "nominal")
            about = {"about": description(spec.get("description"))}
        except (SourceError, yaml.YAMLError, KeyError, TypeError, AttributeError):
            kinds = {}                     # sin ficha, los tipos se deducen de los datos
        return replace(entry, size=size, extra={
            **entry.extra, "url": url, "kinds": kinds, **about,
            "expected_sha256": tag if len(tag) == 64 else None})

    def _read(self, entry, data):
        from .readers import read_delimited
        # PMLB marca como «categorical» columnas que son recuentos: con muchos valores
        # distintos se leen como números
        table = read_delimited(data, "target", entry.task, "\t", _kinds(entry, data), (),
                               entry.name)
        return table


def _kinds(entry, data):
    kinds = entry.extra.get("kinds") or {}
    if not kinds:
        return None
    import pandas as pd
    levels = pd.read_csv(io.BytesIO(data), sep="\t", nrows=20_000, low_memory=False).nunique()
    return {c: ("numeric" if k == "numeric" or levels.get(c, 0) > 30 else "nominal")
            for c, k in kinds.items()}
