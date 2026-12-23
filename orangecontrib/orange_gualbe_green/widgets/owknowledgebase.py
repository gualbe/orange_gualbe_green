# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Knowledge Base: crear, ampliar y examinar las bases con que se entrenan los modelos."""
import os
import shutil
import sqlite3
import time
from collections import Counter

import numpy as np
from AnyQt.QtCore import QSize, QTimer
from AnyQt.QtWidgets import (QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout,
                             QInputDialog, QLabel, QMenu, QMessageBox, QPushButton, QSpinBox,
                             QTabWidget, QVBoxLayout, QWidget)

from Orange.data import ContinuousVariable, DiscreteVariable, Domain, StringVariable, Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, MultiInput, Output

from .. import api
from ..core.algorithms import algorithms
from ..core.knowledge import EXTENSION
from ..core.metafeatures import FEATURES
from ..i18n import LocalizedError, msg_text, tr
from ._base import GreenWidget
from ._common import (GREY, RED, STATUS_LABELS, TASK_COLORS, TASK_LABELS, Bar, Column,
                      LogAxis, Note, RowsTable, algorithm_name, boolean, count, dots, esc, num, number,
                      percent, plot, sanitize_settings, seconds, text)
from ._shared import base_name, bus, store



def _files():
    return "%s (*%s)" % (tr("Knowledge base"), EXTENSION)


def _measure(key, selection, tables, config, retry, state):
    """Mide lo que falte y lo guarda según termina. Parar no pierde nada."""
    items = selection.items() if selection is not None else []
    known = api.Tables(tables)
    items += [api.item(known, e) for e in known.entries()]
    with store().open_knowledge(key) as base:
        before = len(base.runs())
        done = api.run(base, items, config, on_event=state.set_partial_result,
                       should_stop=state.is_interruption_requested, retry=retry)
        return done, len(base.runs()) - before


def read_base(key):
    """Todo lo que se enseña de una base."""
    with store().open_knowledge(key) as base:
        out = {"summary": base.summary(), "datasets": base.datasets(), "runs": base.runs(),
               "key": key}
        clock = {(t["dataset"], t["algorithm"], t["version"], t["protocol"]): t
                 for t in base.timings()}
    by_dataset = {}
    for r in out["runs"]:
        r["timing"] = clock.get((r["dataset"], r["algorithm"], r["version"], r["protocol"]))
        by_dataset.setdefault(r["dataset"], []).append(r)
    out["datasets"].sort(key=lambda d: d["name"].lower())
    for d in out["datasets"]:
        runs = [r for r in by_dataset.get(d["id"], ()) if r["algorithm"] not in BASELINES]
        metric = api.METRICS[d["task"]][0]
        good = [r for r in runs if r["quality"].get(metric) is not None]
        best = max(good, key=lambda r: r["quality"][metric]) if good else None
        d.update(tried=len(runs), good=len(good), total=TOTALS[d["task"]],
                 best=best and best["algorithm"], quality=best and best["quality"][metric])
    return out


BASELINES = {a.key for t in TASK_LABELS for a in algorithms(t) if a.baseline}
TOTALS = {t: len(algorithms(t, baselines=False)) for t in TASK_LABELS}


def algorithm_rows(content):
    """Resumen de cada algoritmo: pérdida media, veces casi el mejor, tiempo y fallos."""
    best = {d["id"]: (d["task"], d["quality"]) for d in content["datasets"]}
    found = {}
    for r in content["runs"]:
        if r["algorithm"] in BASELINES:
            continue
        task, top = best[r["dataset"]]
        row = found.setdefault((task, r["algorithm"]), {"loss": [], "seconds": [],
                                                       "status": Counter()})
        row["status"][r["status"]] += 1
        value = r["quality"].get(api.METRICS[task][0])
        if value is not None and top is not None:
            row["loss"].append(top - value)
        t = r["timing"]
        if t is not None and t["fit_cpu"] is not None:
            row["seconds"].append((t["fit_cpu"] + t["predict_cpu"]) * (t["speed"] or 1))
    out = []
    for (task, key), row in found.items():
        failed = {s: n for s, n in row["status"].items() if s not in ("ok", "refused")}
        out.append({"task": task, "algorithm": key, "measured": row["status"]["ok"],
                    "loss": float(np.mean(row["loss"])) if row["loss"] else None,
                    "near": float(np.mean(np.array(row["loss"]) <= .01)) if row["loss"] else None,
                    "seconds": float(np.median(row["seconds"])) if row["seconds"] else None,
                    "failed": failed, "refused": row["status"]["refused"]})
    return sorted(out, key=lambda r: (r["task"], np.inf if r["loss"] is None else r["loss"]))


class OWKnowledgeBase(GreenWidget):
    name = "Knowledge Base"
    description = "Create, extend, join and examine knowledge bases: what each algorithm achieves " \
                  "and costs on each dataset."
    icon = "icons/knowledgebase.svg"
    priority = 20
    keywords = ["experiments", "benchmark", "meta-learning", "base de conocimiento"]

    class Inputs:
        chosen = Input("Datasets", api.DatasetSelection)
        data = MultiInput("Data", Table, filter_none=True)

    class Outputs:
        base = Output("Knowledge Base", api.KnowledgeRef)
        datasets = Output("Datasets Table", Table)
        results = Output("Results Table", Table)

    base_key = Setting("factory")
    minutes = Setting(10.0)
    max_rows = Setting(50_000)
    workers = Setting(0)
    retry = Setting(False)
    current_tab = Setting(0)

    def __init__(self):
        super().__init__()
        sanitize_settings(self, {
            "base_key": text, "minutes": number(.5, 600), "max_rows": number(100, 10 ** 7, int),
            "workers": number(0, 256, int), "retry": boolean, "current_tab": number(0, 3, int)})
        self.selection, self.tables = None, []
        self.content, self.started, self.last = None, None, None
        self.refresher = QTimer(self, interval=4000)
        self.refresher.timeout.connect(self._refresh_running)

        box = self.tbox(self.controlArea, "Knowledge base")
        self.base_combo = QComboBox()
        self.base_combo.activated.connect(self._base_chosen)
        box.layout().addWidget(self.base_combo)
        row = gui.hBox(box)
        self.new_button = self.tbutton(row, "New…", self._ask_new, autoDefault=False)
        self.copy_button = self.tbutton(row, "Copy…", self._ask_copy, autoDefault=False)
        self.more_button = self.tbutton(row, "More", None, autoDefault=False)
        self.menu = QMenu(self)
        self.actions_ = {}
        for key, call in (("Rename…", self._ask_rename), ("Add another base to this one…",
                                                         self._ask_merge),
                          ("Import a file…", self._ask_import), ("Export to a file…",
                                                                self._ask_export),
                          ("Delete…", self._ask_delete)):
            action = self.menu.addAction("")
            action.triggered.connect(lambda _=False, call=call: call())
            self.bind(action.setText, key)
            self.actions_[key] = action
        self.more_button.setMenu(self.menu)
        self.base_note = Note()
        box.layout().addWidget(self.base_note)

        box = self.tbox(self.controlArea, "Measure the connected datasets")
        self.input_note = Note()
        box.layout().addWidget(self.input_note)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        box.layout().addLayout(form)
        spin = QDoubleSpinBox()
        spin.setRange(.5, 600)
        spin.setDecimals(1)
        spin.setValue(self.minutes)
        spin.setSuffix(" min")
        spin.valueChanged.connect(lambda v: setattr(self, "minutes", v))
        self._field(form, "CPU limit per algorithm:", spin,
                    "For the whole cross-validation of an algorithm on a dataset.")
        spin = QSpinBox()
        spin.setRange(100, 10 ** 7)
        spin.setSingleStep(1000)
        spin.setValue(self.max_rows)
        spin.valueChanged.connect(self._rows_changed)
        self._field(form, "Rows, at most:", spin,
                    "Larger datasets are sampled. Results with another value of this limit are "
                    "kept apart: they cannot be compared.")
        spin = QSpinBox()
        spin.setMinimumWidth(120)               # para que quepa «Automático (11)»
        spin.setRange(0, 256)
        spin.setValue(self.workers)
        self.bind_fn(lambda spin=spin: spin.setSpecialValueText(
            tr("Automatic ({})").format(api.default_workers())))
        spin.valueChanged.connect(lambda v: setattr(self, "workers", v))
        self._field(form, "Processes at once:", spin,
                    "Only to measure accuracy. Times are always measured with few processes, so "
                    "that they do not slow each other down.")
        self.tcheck(box, "retry", "Try again what failed")
        row = gui.hBox(box)
        self.run_button = self.tbutton(row, "Measure", self.measure_all, autoDefault=False)
        self.stop_button = self.tbutton(row, "Stop", self.stop, autoDefault=False)
        self.progress_note = Note()
        box.layout().addWidget(self.progress_note)
        gui.rubber(self.controlArea)

        self.tabs = QTabWidget()
        self.mainArea.layout().addWidget(self.tabs)
        self._make_tabs()
        self.bind_fn(lambda: [self.tabs.setTabText(i, tr(k)) for i, k in enumerate(
            ("Datasets", "Algorithms", "Diversity", "Near copies"))])
        self.tabs.setCurrentIndex(self.current_tab)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.i18n_init("knowledgebase")
        bus.knowledge.connect(self._bases_changed)
        self.busy(False)
        self._list_bases()
        self.read()

    def sizeHint(self):
        return QSize(1340, 740)

    def _field(self, form, key, control, tip):
        label = QLabel()
        self.bind(label.setText, key)
        for w in (label, control):
            self.bind(w.setToolTip, tip)
        form.addRow(label, control)

    def _make_tabs(self):
        self.table = RowsTable([
            Column("Name", lambda d: d["name"], width=190),
            Column("Task", lambda d: d["task"], lambda d: tr(TASK_LABELS[d["task"]]),
                   color=lambda d: TASK_COLORS[d["task"]]),
            Column("Rows", lambda d: d["rows"], lambda d: num(d["rows"], 0)),
            Column("Features", lambda d: d["columns"], lambda d: num(d["columns"], 0)),
            Column("Classes", lambda d: d["classes"] or None,
                   lambda d: num(d["classes"], 0) if d["classes"] else ""),
            Column("Results", lambda d: d["good"] / d["total"],
                   lambda d: "%d / %d" % (d["good"], d["total"]), width=115,
                   bar=lambda d: Bar(fill=d["good"] / d["total"]),
                   about="Algorithms with a result, of all those of the task."),
            Column("Best algorithm", lambda d: d["best"] and algorithm_name(d["task"], d["best"])),
            Column("Accuracy", lambda d: d["quality"],
                   lambda d: num(d["quality"], 3) if d["quality"] is not None else "",
                   about="MCC in classification, R² in regression, of the best algorithm."),
            Column("Family", lambda d: d["family"]),
            Column("Source", lambda d: d["info"].get("source", "")),
            Column("Licence", lambda d: d["info"].get("licence", "")),
        ], key=lambda d: d["id"])
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        self.family_button, self.remove_button = QPushButton(), QPushButton()
        self.bind(self.family_button.setText, "Change family…")
        self.bind(self.family_button.setToolTip,
                  "Datasets about the same thing must share a family: they are never used to "
                  "test a model trained with the others.")
        self.bind(self.remove_button.setText, "Remove from the base…")
        self.family_button.clicked.connect(lambda: self._ask_family())
        self.remove_button.clicked.connect(lambda: self._ask_remove())
        for b in (self.family_button, self.remove_button):
            b.setAutoDefault(False)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        self.table.changed.connect(self._enable_buttons)
        self.tabs.addTab(page, "")

        self.algorithms = RowsTable([
            Column("Task", lambda r: r["task"], lambda r: tr(TASK_LABELS[r["task"]]),
                   color=lambda r: TASK_COLORS[r["task"]]),
            Column("Algorithm", lambda r: algorithm_name(r["task"], r["algorithm"])),
            Column("Average loss", lambda r: r["loss"], lambda r: num(r["loss"], 3), width=210,
                   bar=lambda r: None if r["loss"] is None else Bar(
                       fill=r["loss"] / self.worst_loss, color=TASK_COLORS[r["task"]]),
                   about="How much worse than the best algorithm of each dataset."),
            Column("Almost the best", lambda r: r["near"], lambda r: percent(r["near"]),
                   about="Datasets in which it loses 0.01 or less."),
            Column("Time", lambda r: r["seconds"], lambda r: seconds(r["seconds"]),
                   about="Median CPU time of one training on the reference computer."),
            Column("Measured", lambda r: r["measured"], lambda r: num(r["measured"], 0)),
            Column("Failures", lambda r: sum(r["failed"].values()), self._failures_text,
                   right=False, color=lambda r: RED if r["failed"] else GREY),
            Column("Not tried (limits)", lambda r: r["refused"], lambda r: num(r["refused"], 0)),
        ], key=lambda r: (r["task"], r["algorithm"]))
        self.worst_loss = 1
        self.tabs.addTab(self.algorithms, "")

        self.map = plot(left=LogAxis("left", count),
                        bottom=LogAxis("bottom", count), mouse=True)
        self.tabs.addTab(self.map.framed(), "")

        self.copies = RowsTable([
            Column("Dataset", lambda r: r["a"]), Column("Looks like", lambda r: r["b"]),
            Column("Equal columns", lambda r: r["value"], lambda r: percent(r["value"])),
            Column("Same family", lambda r: r["same"], lambda r: tr("Yes") if r["same"]
                   else tr("No: give them the same one"),
                   color=lambda r: None if r["same"] else RED, right=False),
        ])
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 4, 0, 0)
        self.copies_note = Note()
        lay.addWidget(self.copies_note)
        lay.addWidget(self.copies, 1)
        self.tabs.addTab(page, "")

    @staticmethod
    def _failures_text(r):
        return ", ".join("%s: %d" % (tr(STATUS_LABELS[s]), n)
                         for s, n in sorted(r["failed"].items())) or "0"

    # - entradas -
    @Inputs.chosen
    def set_chosen(self, selection):
        self.selection = selection

    @Inputs.data
    def set_data(self, index, data):
        self.tables[index] = data

    @Inputs.data.insert
    def insert_data(self, index, data):
        self.tables.insert(index, data)

    @Inputs.data.remove
    def remove_data(self, index):
        self.tables.pop(index)

    def handleNewSignals(self):
        self.show_inputs()

    # - lista de bases -
    @property
    def factory(self):
        return self.base_key == "factory"

    def _list_bases(self):
        bases = store().knowledge_bases()
        self.base_combo.clear()
        for key, summary in bases:
            self.base_combo.addItem(base_name(key, summary), key)
        i = self.base_combo.findData(self.base_key)
        if i < 0 and self.base_combo.count():
            i = 0
            self.base_key = self.base_combo.itemData(0)
        self.base_combo.setCurrentIndex(i)

    def _bases_changed(self):
        self._list_bases()
        if self.task is None:
            self.read()

    def _base_chosen(self, i):
        self.choose(self.base_combo.itemData(i))

    def choose(self, key):
        if key != self.base_key:
            self.base_key = key
            self.base_combo.setCurrentIndex(self.base_combo.findData(key))
            self.read()

    def read(self):
        """Lee la base elegida y la enseña y la envía."""
        self.clear_msg(self.Error.failure)
        try:
            self.content = read_base(self.base_key)
        except (LocalizedError, OSError, sqlite3.Error, ValueError) as error:
            self.content = None
            self.problem(error if isinstance(error, (LocalizedError, OSError))
                         else LocalizedError("The knowledge base is damaged."))
        self.show_all()
        self.send_all()

    # - acciones (las preguntas van aparte para poder probarlas) -
    def _attempt(self, call, *args):
        """Ejecuta una acción sobre el almacén; si falla, lo dice y no deja nada a medias."""
        self.clear_msg(self.Error.failure)
        try:
            return call(*args)
        except (LocalizedError, OSError) as error:
            self.problem(error)
        except (sqlite3.Error, shutil.Error) as error:
            self.problem(OSError(str(error)))
        return None

    def _ask_name(self, title, value=""):
        name, ok = QInputDialog.getText(self, tr(title).rstrip("…"), tr("Name:"), text=value)
        return name.strip() if ok else ""

    def _sure(self, question):
        yes = QMessageBox.StandardButton.Yes
        return QMessageBox.question(self, tr(self.name), question, yes
                                    | QMessageBox.StandardButton.No) == yes

    def _ask_new(self):
        name = self._ask_name("New…")
        if name:
            self.create_base(name)

    def create_base(self, name):
        def call():
            key, base = store().create_knowledge(name)
            base.close()
            return key
        self._go_to(self._attempt(call))

    def _ask_copy(self):
        name = self._ask_name("Copy…", tr("{} (copy)").format(self.base_combo.currentText()))
        if name:
            self.copy(name)

    def copy(self, name):
        def call():
            key, base = store().copy_knowledge(self.base_key, name)
            base.close()
            return key
        self._go_to(self._attempt(call))

    def _go_to(self, key):
        if key is not None:
            self.base_key = key
            bus.knowledge.emit()

    def _ask_rename(self):
        name = self._ask_name("Rename…", self.base_combo.currentText())
        if name:
            self.rename(name)

    def rename(self, name):
        def call():
            with store().open_knowledge(self.base_key) as base:
                base.set("name", name)
        self._attempt(call)
        bus.knowledge.emit()

    def _ask_merge(self):
        others = [(self.base_combo.itemText(i), self.base_combo.itemData(i))
                  for i in range(self.base_combo.count())
                  if self.base_combo.itemData(i) != self.base_key]
        names = ["%d. %s" % (i, n) for i, (n, _) in enumerate(others, 1)]
        if names:
            name, ok = QInputDialog.getItem(self, tr("Add another base to this one…").rstrip("…"),
                                            tr("Base to add:"), names, 0, False)
            if ok:
                self.merge(others[names.index(name)][1])

    def merge(self, key):
        def call():
            s = store()
            with s.open_knowledge(self.base_key) as base, s.open_knowledge(key) as other:
                return base.merge(other)
        added = self._attempt(call)
        if added is not None:
            bus.knowledge.emit()
            self.say(self.Information.note, "Added to the base. Datasets: {}. Results: {}.", *added)

    def _ask_import(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Import a file…").rstrip("…"),
                                              os.path.expanduser("~"), _files())
        if path:
            self.import_file(path)

    def import_file(self, path):
        def call():
            key, base = store().import_knowledge(path)
            base.close()
            return key
        self._go_to(self._attempt(call))

    def _ask_export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, tr("Export to a file…").rstrip("…"), os.path.join(
                os.path.expanduser("~"), self.base_combo.currentText() + EXTENSION), _files())
        if path:
            self.export(path if path.endswith(EXTENSION) else path + EXTENSION)

    def export(self, path):
        def call():
            with store().open_knowledge(self.base_key) as base:
                base.export(path)
        self._attempt(call)

    def _ask_delete(self):
        n = sum(self.content["summary"]["datasets"].values()) if self.content else 0
        if self._sure(tr("Delete the base “{}” (datasets: {})? This cannot be undone.").format(
                self.base_combo.currentText(), n)):
            self.delete()

    def delete(self):
        self._attempt(store().delete_knowledge, self.base_key)
        self.base_key = "factory"
        bus.knowledge.emit()

    def _ask_family(self):
        rows = self.table.selected()
        name, ok = QInputDialog.getText(self, tr("Change family…").rstrip("…"), tr("Family:"),
                                        text=rows[0]["family"] if rows else "")
        if ok and name.strip():
            self.set_family(name.strip())

    def set_family(self, family):
        def call():
            with store().open_knowledge(self.base_key) as base:
                for d in self.table.selected():
                    base.set_family(d["id"], family)
        self._attempt(call)
        bus.knowledge.emit()

    def _ask_remove(self):
        n = len(self.table.selected())
        if n and self._sure(tr("Remove the chosen datasets ({}) and their results from the base? "
                               "This cannot be undone.").format(n)):
            self.remove_chosen()

    def remove_chosen(self):
        ids = self.table.selected_keys()

        def call():
            with store().open_knowledge(self.base_key) as base:
                base.remove_datasets(ids)
        self._attempt(call)
        bus.knowledge.emit()

    # - medir -
    def _rows_changed(self, value):
        self.max_rows = value

    def connected(self):
        return (len(self.selection) if self.selection is not None else 0) + len(self.tables)

    def measure_all(self):
        if not self.connected() or self.factory or self.content is None:
            return
        self.clear_notes()
        self.problems, self.loaded, self.started = [], 0, time.monotonic()
        self.last = None
        config = api.Config(time_limit=60 * self.minutes, max_rows=self.max_rows,
                            workers=self.workers)
        self.launch(_measure, self.base_key, self.selection, list(self.tables), config, self.retry)
        self.refresher.start()

    def stop(self):
        if self.task is not None:
            self.halt()
            self.refresher.stop()
            self.progress_note.setText(tr("Stopped. What was measured is kept: “Measure” goes on "
                                          "from here."))
            bus.knowledge.emit()

    def busy(self, value):
        self.stop_button.setEnabled(value)
        self.base_combo.setEnabled(not value)
        for b in (self.new_button, self.copy_button, self.more_button):
            b.setEnabled(not value)
        self._enable_buttons()

    def on_partial_result(self, event):
        self.last = event
        if event.kind == "phase":
            self.loaded = 0
        elif event.kind == "dataset":
            self.loaded += 1
        elif event.kind == "dataset_error":
            self.loaded += 1
            if (event.dataset, event.message) not in self.problems:
                self.problems.append((event.dataset, event.message))
                self.say(self.Warning.note, "Not measured: {}", "; ".join(
                    "%s (%s)" % (n, msg_text(m).rstrip(".")) for n, m in dict(
                        self.problems).items()))
        self._show_progress()

    def _show_progress(self):
        e = self.last
        if e is None:
            return
        n = self.connected()
        # lo que falta por conocer se supone como un conjunto entero
        total = max(e.known + (n - min(self.loaded, n)) * max(TOTALS.values()), 1)
        part = min(e.done / total, 1)
        self.progressBarSet(50 * (part + (e.phase == "quality")))
        head = tr("1 of 2: times, with the computer quiet") if e.phase == "time" else \
            tr("2 of 2: accuracy")
        lines = ["<b>%s</b>" % head, tr("Results: {}").format(num(e.done, 0))]
        if e.dataset:
            lines.append(esc(e.dataset) + (" · " + esc(_known_name(e.algorithm))
                                           if e.algorithm else ""))
        if e.kind == "waiting":
            lines.append(tr("Other programs are using the computer: waiting."))
        self.progress_note.setText("<br>".join(lines))

    def _refresh_running(self):
        if self.task is not None and self.last is not None:
            try:
                self.content = read_base(self.base_key)
            except (LocalizedError, OSError, sqlite3.Error):
                return
            self.show_all()

    def completed(self, result):
        done, new = result
        self.refresher.stop()
        self.progress_note.setText(tr("Finished in {}. New results: {}.").format(
            seconds(time.monotonic() - self.started), num(new, 0)) if done else
            tr("Nothing to measure: it was all in the base."))
        self._later(bus.knowledge.emit)

    def failed(self):
        self.refresher.stop()
        self._later(bus.knowledge.emit)

    # - vistas -
    def _enable_buttons(self):
        own = self.task is None and not self.factory and self.content is not None
        chosen = bool(self.table.selected()) if hasattr(self, "table") else False
        if hasattr(self, "family_button"):
            self.family_button.setEnabled(own and chosen)
            self.remove_button.setEnabled(own and chosen)
        self.run_button.setEnabled(own and bool(self.connected()))
        for key in ("Rename…", "Add another base to this one…"):
            self.actions_[key].setEnabled(own)
        self.actions_["Delete…"].setEnabled(self.task is None and not self.factory)
        self.actions_["Export to a file…"].setEnabled(self.content is not None)

    def retranslate_dynamic(self):
        self._list_bases()
        for t in (self.table, self.algorithms, self.copies):
            t.retranslate()
        self.show_all()

    def show_inputs(self):
        n = self.connected()
        if not n:
            message = tr("Connect the Dataset Catalog, or tables with a target.")
        else:
            message = tr("Connected datasets: {}").format("<b>%s</b>" % num(n, 0))
            if self.selection is not None and self.content is not None:
                here = {(d["info"].get("source"), d["info"].get("id"))
                        for d in self.content["datasets"]}
                known = sum((e.source, e.id) in here for e in self.selection.entries)
                if known:
                    message += tr(" (already in the base: {})").format(num(known, 0))
            if self.factory:
                message += "<br>" + tr("The built-in base cannot be changed: create a new one or "
                                       "a copy.")
        self.input_note.setText(message)
        self._enable_buttons()

    def show_all(self):
        c = self.content
        self.show_inputs()
        if c is None:
            self.base_note.setText("–")
            for t in (self.table, self.algorithms, self.copies):
                t.set_rows([])
            self.map.clear()
            return
        s = c["summary"]
        lines = ["%s: %s" % (tr(TASK_LABELS[t]), tr("{} (families: {})").format(
            num(s["datasets"].get(t, 0), 0), num(s["families"].get(t, 0), 0)))
            for t in TASK_LABELS]
        lines.append(tr("CPU hours of experiments: {}").format(num(s["cpu_hours"], 1)))
        if s["doubtful_timings"]:
            lines.append(tr("Doubtful times (the computer was busy): {}").format(
                num(s["doubtful_timings"], 0)))
        self.base_note.setText("<br>".join(lines))
        self.table.set_rows(c["datasets"])
        rows = algorithm_rows(c)
        self.worst_loss = max([r["loss"] for r in rows if r["loss"] is not None] + [1e-9])
        self.algorithms.set_rows(rows)
        self._draw_map()
        if self.tabs.currentIndex() == 3:
            self._show_copies()

    def _tab_changed(self, i):
        self.current_tab = i
        if i == 3:
            self._show_copies()

    def _show_copies(self):
        """Se busca solo al abrir la pestaña: hay que comparar todos con todos."""
        if self.content is None:
            return
        names = {d["id"]: d["name"] for d in self.content["datasets"]}

        def call():
            with store().open_knowledge(self.base_key) as base:
                return base.near_duplicates()
        found = self._attempt(call) or []
        self.copies.set_rows([{"a": names.get(a, "?"), "b": names.get(b, "?"), "value": v,
                               "same": same} for a, b, v, same in found])
        self.copies_note.setText(tr(
            "Datasets that share most of their columns, value by value. They must have the same "
            "family, or the tests of the models would be too optimistic.") if found else tr(
            "There are no datasets that share most of their columns."))

    def _draw_map(self):
        self.map.clear()
        for task, color in TASK_COLORS.items():
            rows = [d for d in self.content["datasets"] if d["task"] == task]
            if rows:
                self.map.addItem(dots(
                    np.log10([d["original_rows"] for d in rows]),
                    np.log10([d["columns"] for d in rows]), color, 9, 130, tip=str,
                    data=["%s\n%s" % (d["name"], tr("{} rows and {} features").format(
                        num(d["original_rows"], 0), num(d["columns"], 0))) for d in rows]))
        self.map.set_heading(" · ".join("<span style='color:%s'>●</span> %s" % (
            TASK_COLORS[t], tr(k)) for t, k in TASK_LABELS.items()))
        self.map.setLabel("bottom", tr("Rows"))
        self.map.setLabel("left", tr("Features"))
        self.map.autoRange()

    # - salidas -
    def send_all(self):
        c = self.content
        if c is None:
            for out in (self.Outputs.base, self.Outputs.datasets, self.Outputs.results):
                out.send(None)
            return
        self.Outputs.base.send(api.KnowledgeRef(self.base_key, base_name(
            self.base_key, c["summary"])))
        self.Outputs.datasets.send(datasets_table(c))
        self.Outputs.results.send(results_table(c))

    def send_report(self):
        if self.content is None:
            return
        self.report_items(((tr("Knowledge base"), self.base_combo.currentText()),))
        self.report_raw(self.base_note.text())
        self.report_table(tr("Algorithms"), self.algorithms)
        self.report_plot(tr("Diversity"), self.map)


def _known_name(key):
    for task in TASK_LABELS:
        try:
            return algorithm_name(task, key)
        except LocalizedError:
            pass
    return key


def _codes(values, options):
    where = {v: i for i, v in enumerate(options)}
    return [where.get(v, np.nan) for v in values]


def datasets_table(content):
    """Una fila por conjunto, con sus meta-características."""
    rows = content["datasets"]
    if not rows:
        return None
    with store().open_knowledge(content["key"]) as base:
        metas = [base.features(d["id"]).values for d in rows]
    names = sorted({d["best"] for d in rows if d["best"]})
    keys = [f.key for f in FEATURES]
    domain = Domain(
        [DiscreteVariable("task", values=tuple(TASK_LABELS))]
        + [ContinuousVariable(k) for k in ("rows", "columns", "classes")]
        + [ContinuousVariable(k) for k in keys]
        + [ContinuousVariable("best quality")],
        DiscreteVariable("best algorithm", values=tuple(names)),
        [StringVariable(k) for k in ("dataset", "family", "source", "licence", "page")])
    x = np.array([[_codes([d["task"]], TASK_LABELS)[0], d["rows"], d["columns"],
                   d["classes"] or np.nan, *(m.get(k, np.nan) for k in keys),
                   np.nan if d["quality"] is None else d["quality"]]
                  for d, m in zip(rows, metas)], dtype=float)
    out = Table.from_numpy(
        domain, x, np.array(_codes([d["best"] for d in rows], names), dtype=float),
        np.array([[d["name"], d["family"], *(str(d["info"].get(k, "")) for k in (
            "source", "licence", "page"))] for d in rows], dtype=object))
    out.name = content["summary"]["name"]
    return out


def results_table(content):
    """Una fila por conjunto y algoritmo."""
    runs = content["runs"]
    if not runs:
        return None
    data = {d["id"]: d for d in content["datasets"]}
    metrics = [m for t in TASK_LABELS for m in api.METRICS[t]]
    names, states = sorted({r["algorithm"] for r in runs}), sorted({r["status"] for r in runs})
    domain = Domain(
        [DiscreteVariable("task", values=tuple(TASK_LABELS)),
         DiscreteVariable("algorithm", values=tuple(names)),
         DiscreteVariable("status", values=tuple(states))]
        + [ContinuousVariable(m) for m in metrics]
        + [ContinuousVariable(k) for k in ("fit seconds", "predict seconds", "memory MB")],
        metas=[StringVariable("dataset"), StringVariable("cause")])
    value = lambda v: np.nan if v is None else v
    x = np.array([[_codes([data[r["dataset"]]["task"]], TASK_LABELS)[0],
                   names.index(r["algorithm"]), states.index(r["status"]),
                   *(value(r["quality"].get(m)) for m in metrics),
                   *((np.nan,) * 3 if r["timing"] is None else (
                       value(r["timing"][k]) for k in ("fit_cpu", "predict_cpu", "memory_mb")))]
                  for r in runs], dtype=float)
    out = Table.from_numpy(domain, x, metas=np.array(
        [[data[r["dataset"]]["name"], r["cause"]] for r in runs], dtype=object))
    out.name = "%s: results" % content["summary"]["name"]
    return out


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWKnowledgeBase).run()
