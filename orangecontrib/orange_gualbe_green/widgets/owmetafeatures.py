# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Meta-Features: cómo es un conjunto de datos y qué sitio ocupa entre los conocidos."""
import numpy as np
from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import QSplitter

from Orange.data import ContinuousVariable, Domain, StringVariable, Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from .. import api
from ..core.metafeatures import BY_KEY
from ..i18n import localized, tr
from ._base import GreenWidget
from ._common import (GREEN, RED, TASK_COLORS, TASK_LABELS, Bar, Column, Note,
                      RowsTable, boolean, dots, esc, num, percent, plot, sanitize_settings,
                      seconds, short)
from ._shared import active_model, bus

GROUPS = {"size": "Size", "columns": "Features", "structure": "Structure", "target": "Target",
          "relation": "Relation with the target", "landmark": "Quick models"}


def _compute(data, model, landmarks, state):
    state.set_status(tr("Describing the data…"))
    ready = api.prepare(data)
    meta = api.extract(ready.table, landmarks=landmarks)
    out = {"meta": meta, "ready": ready, "model": None, "rows": []}
    model = model or active_model()
    tasks = model.recommender.tasks
    known = {}
    if ready.task in tasks:
        tm = tasks[ready.task]
        out["model"], out["tm"] = model, tm
        out["points"], out["here"], out["share"] = api.project(tm, meta)
        out["novelty"] = tm.novelty(meta.vector(tm.data.feature_keys)[None])
        places = api.position(tm, meta)
        for j, key in enumerate(tm.data.feature_keys):
            column = tm.data.features[:, j]
            column = column[np.isfinite(column)]
            if len(column):
                known[key] = (places[key], np.quantile(column, [0, .05, .25, .5, .75, .95, 1]))
    for n, key in enumerate(api.feature_keys(ready.task, landmarks)):
        place, levels = known.get(key, (None, None))
        out["rows"].append({"key": key, "order": n, "value": meta.values[key], "place": place,
                            "levels": levels})
    return out


def _bar(row):
    q, v = row["levels"], row["value"]
    if q is None or not np.isfinite(v):
        return None
    low, high = min(q[0], v), max(q[-1], v)
    at = lambda x: (x - low) / (high - low) if high > low else .5
    out = v < q[0] - 1e-9 or v > q[-1] + 1e-9
    return Bar(span=(at(q[1]), at(q[5])), inner=(at(q[2]), at(q[4])), mark=at(v),
               color=RED if out else GREEN)


class OWMetaFeatures(GreenWidget):
    name = "Meta-Features"
    description = "Describe a dataset with numbers that can be compared between datasets, and " \
                  "see its place among those of a recommendation model."
    icon = "icons/metafeatures.svg"
    priority = 40
    keywords = ["meta-learning", "profile", "characteristics", "meta-características"]

    class Inputs:
        data = Input("Data", Table)
        model = Input("Model", api.ModelInUse)

    class Outputs:
        meta = Output("Meta-Features", Table)

    landmarks = Setting(False)
    splitter_state = Setting(b"")

    def __init__(self):
        super().__init__()
        sanitize_settings(self, {"landmarks": boolean})
        self.data = self.model = self.outcome = None

        box = self.tbox(self.controlArea, "Dataset")
        self.data_note = Note()
        box.layout().addWidget(self.data_note)
        box = self.tbox(self.controlArea, "Compared with")
        self.model_note = Note()
        box.layout().addWidget(self.model_note)
        box = self.tbox(self.controlArea, "Options")
        self.tcheck(box, "landmarks", "Include quick models", callback=self.restart,
                    tooltip="Also trains four very simple models on a small sample. It is the "
                            "slowest part and the built-in model does not need it.")
        gui.rubber(self.controlArea)

        self.table = RowsTable([
            Column("Group", lambda r: r["order"], lambda r: tr(GROUPS[BY_KEY[r["key"]].group]),
                   right=False),
            Column("Meta-feature", lambda r: localized(BY_KEY[r["key"]].label)),
            Column("Value", lambda r: r["value"], lambda r: short(r["value"])),
            Column("Place among the known datasets", lambda r: r["place"], lambda r: "",
                   bar=_bar, width=200, tip=self._place_tip,
                   about="Wide band: 90 % of the datasets of the model. Dark band: the central "
                         "half. Mark: this dataset, in red if it is out of range."),
            Column("Higher than", lambda r: r["place"], lambda r: percent(r["place"]),
                   about="Share of the datasets of the model with a lower value."),
        ], key=lambda r: r["key"], multiple=False)
        self.map = plot(mouse=True)
        self.map.setMinimumWidth(240)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.table)
        self.splitter.addWidget(self.map.framed())
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        self.splitter.setSizes([860, 260])
        self.mainArea.layout().addWidget(self.splitter)
        if self.splitter_state:
            self.splitter.restoreState(self.splitter_state)
        self.splitter.splitterMoved.connect(self._remember)
        self.i18n_init("metafeatures")
        bus.models.connect(self._model_changed)
        self.show_all()

    def sizeHint(self):
        return QSize(1420, 700)

    def _remember(self, *_):
        self.splitter_state = bytes(self.splitter.saveState())

    @Inputs.data
    def set_data(self, data):
        self.data = data

    @Inputs.model
    def set_model(self, model):
        self.model = model

    def handleNewSignals(self):
        self.restart()

    def _model_changed(self):
        if self.model is None and self.data is not None:
            self.restart()

    def restart(self):
        self.halt()
        self.clear_notes()
        self.outcome = None
        if self.data is not None:
            self.launch(_compute, self.data, self.model, self.landmarks)
        else:
            self.publish()

    def completed(self, result):
        self.outcome = result
        self.publish()

    def failed(self):
        self.publish()

    def publish(self):
        self.show_all()
        if self.outcome is None:
            self.Outputs.meta.send(None)
            return
        meta = self.outcome["meta"]
        domain = Domain([ContinuousVariable(k) for k in meta.values], metas=[
            StringVariable("dataset"), StringVariable("task")])
        out = Table.from_numpy(domain, np.array([list(meta.values.values())]), metas=np.array(
            [[self.data.name, meta.task]], dtype=object))
        out.name = "%s: meta-features" % self.data.name
        self.Outputs.meta.send(out)

    # - vistas -
    def retranslate_dynamic(self):
        self.table.retranslate()
        self.show_all()

    def _place_tip(self, row):
        if row["levels"] is None:
            return tr("The model does not use this one, so there is nothing to compare with.")
        q = row["levels"]
        return tr("This dataset: {}. The known ones: from {} to {}, with a median of {}.").format(
            short(row["value"]), short(q[0]), short(q[-1]), short(q[3]))

    def show_all(self):
        r = self.outcome
        self.map.clear()
        self.map.set_heading("")
        self.clear_msg(self.Warning.note)
        if r is None:
            self.data_note.setText(tr("No data."))
            self.model_note.setText("–")
            self.table.set_rows([])
            return
        ready, meta = r["ready"], r["meta"]
        d = ready.table.domain
        lines = ["<b>%s</b>" % esc(self.data.name), "%s · %s" % (
            tr(TASK_LABELS[ready.task]), esc(d.class_var.name))]
        lines.append(tr("{} rows and {} features").format(num(len(ready), 0),
                                                         num(len(d.attributes), 0)))
        if len(ready) != ready.original_rows:
            lines.append(tr("Rows without target, left out: {}").format(
                num(ready.original_rows - len(ready), 0)))
        lines.append(tr("Described in {}").format(seconds(meta.seconds)))
        self.data_note.setText("<br>".join(lines))
        self.table.set_rows(r["rows"])
        if r["model"] is None:
            self.model_note.setText(tr("The model has no datasets of this task."))
            return
        tm, (place, unusual, outside) = r["tm"], r["novelty"]
        self.model_note.setText("<b>%s</b><br>%s<br>%s" % (
            esc(r["model"].label), tr("Datasets of this task: {}").format(num(len(tm.data), 0)),
            tr("More unusual than {} of them").format(percent(place[0]))))
        if unusual[0]:
            self.say(self.Warning.note, "This dataset is unlike any the model knows.")
        self._draw_map()

    def _draw_map(self):
        r, tm = self.outcome, self.outcome["tm"]
        points, here = r["points"], r["here"]
        color = TASK_COLORS[tm.data.task]
        self.map.addItem(dots(points[:, 0], points[:, 1], color, 8, 90, data=tm.data.names,
                              tip=str))
        self.map.addItem(dots([here[0]], [here[1]], RED, 16, 255, data=[self.data.name],
                              tip=str, outline="w", symbol="star"))
        self.map.set_heading(tr("Similar datasets are close together"))
        self.map.setLabel("bottom", tr("First component"))
        self.map.setLabel("left", tr("Second component ({} of the variance in both)").format(
            percent(r["share"])))
        self.map.autoRange()

    def send_report(self):
        if self.outcome is None:
            return
        self.report_raw(self.data_note.text())
        self.report_table(tr("Meta-Features"), self.table)
        self.report_plot(tr("Map of datasets"), self.map)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWMetaFeatures).run(Table("heart_disease"))
