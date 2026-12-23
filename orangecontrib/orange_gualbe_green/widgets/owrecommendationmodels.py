# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Recommendation Models: entrenar, comparar y gestionar los modelos de recomendación."""
import os

from AnyQt.QtCore import QSize, Qt
from AnyQt.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QInputDialog, QLineEdit,
                             QListWidget, QListWidgetItem, QMessageBox, QPushButton, QSplitter,
                             QVBoxLayout, QWidget)

from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import MultiInput, Output

from .. import api
from ..core.store import MODEL_EXTENSION
from ..i18n import LocalizedError, tr
from ._base import GreenWidget
from ._common import (GREEN, GREY, RED, TASK_COLORS, TASK_LABELS, Column, Note, RowsTable,
                      algorithm_name, boolean, expectations, named_bars, num, percent, plot,
                      sanitize_settings, tested, verdict)
from ._shared import base_name, bus, load_model, model_name, store

VERDICTS = {"better": ("Better than always the same", GREEN),
            "unclear": ("No proven difference", GREY), "worse": ("Worse: do not use it", RED),
            None: ("Not validated", GREY)}
MAX_COMPARED = 4


def _files():
    return "%s (*%s)" % (tr("Recommendation model"), MODEL_EXTENSION)


def _train(keys, repeats, state):
    state.set_status(tr("Training and testing the model…"))
    s, bases = store(), []
    try:
        for key in keys:
            bases.append(s.open_knowledge(key))
        return api.train(bases, repeats=repeats, should_stop=state.is_interruption_requested,
                         progress=lambda v: state.set_progress_value(100 * v))
    finally:
        for b in bases:
            b.close()


def read_models():
    """Una fila por versión de cada modelo del almacén."""
    s = store()
    active = s.active()
    rows = []
    for about in s.models():
        key = about["id"]
        for v in about["versions"]:
            rows.append({
                "key": key, "version": v["version"], "name": model_name(about),
                "factory": key == "factory", "created": v["created"][:10],
                "notes": v["notes"] or about["notes"], "datasets": v["datasets"],
                "validation": v["validation"],
                "sources": ", ".join(b["name"] for b in v["sources"]),
                "active": active is not None and (active.model, active.version)
                == (key, v["version"])})
    return rows


def _loss(task, which="top3"):
    return lambda r: (r["validation"].get(task) or {}).get(which)


class OWRecommendationModels(GreenWidget):
    name = "Recommendation Models"
    description = "Train recommendation models with your knowledge bases, test them against " \
                  "always using the same algorithm, and manage their versions."
    icon = "icons/recommendationmodels.svg"
    priority = 30
    keywords = ["meta-learning", "train", "version", "modelos de recomendación", "manage"]

    class Inputs:
        bases = MultiInput("Knowledge Base", api.KnowledgeRef, filter_none=True)

    class Outputs:
        model = Output("Model", api.ModelInUse)

    ticked = Setting([])                  # bases marcadas cuando no hay ninguna conectada
    thorough = Setting(False)
    chosen_model = Setting(())            # (clave, versión); vacío: el modelo en uso
    splitter_state = Setting(b"")

    def __init__(self):
        super().__init__()
        sanitize_settings(self, {"ticked": _strings, "thorough": boolean,
                                 "chosen_model": _reference})
        self.connected, self.rows = [], []
        self._filling = False

        box = self.tbox(self.controlArea, "Train with these knowledge bases")
        self.base_list = QListWidget()
        self.base_list.setMaximumHeight(130)
        self.base_list.itemChanged.connect(self._base_ticked)
        box.layout().addWidget(self.base_list)
        self.base_note = Note()
        box.layout().addWidget(self.base_note)
        box = self.tbox(self.controlArea, "Save as")
        self.target_combo = QComboBox()
        self.target_combo.currentIndexChanged.connect(self._target_changed)
        box.layout().addWidget(self.target_combo)
        self.name_edit, self.notes_edit = QLineEdit(), QLineEdit()
        self.bind(self.name_edit.setPlaceholderText, "Name of the model")
        self.bind(self.notes_edit.setPlaceholderText, "Notes (optional)")
        self.name_edit.textChanged.connect(self._enable_buttons)
        box.layout().addWidget(self.name_edit)
        box.layout().addWidget(self.notes_edit)
        self.tcheck(box, "thorough", "Test it five times",
                    tooltip="Repeats the test with other partitions of the datasets: the figures "
                            "depend less on chance, but it takes five times longer.")
        row = gui.hBox(box)
        self.train_button = self.tbutton(row, "Train", self.train, autoDefault=False)
        self.stop_button = self.tbutton(row, "Stop", self.halt, autoDefault=False)
        gui.rubber(self.controlArea)

        self.table = RowsTable([
            Column("In use", lambda r: r["active"], lambda r: "✓" if r["active"] else "",
                   right=False, width=58, color=lambda r: GREEN, about="The one the other widgets use if "
                   "no other is connected to them."),
            Column("Model", lambda r: r["name"], width=150, tip=lambda r: tr(
                "Trained with: {}").format(r["sources"])),
            Column("Version", lambda r: r["version"], lambda r: "v%d" % r["version"], width=60),
            Column("Date", lambda r: r["created"]),
            *[Column(title, lambda r, task=task: r["datasets"].get(task),
                     lambda r, task=task: num(r["datasets"].get(task, 0), 0),
                     color=lambda r, task=task: TASK_COLORS[task], about=about, width=56)
              for task, title, about in (
                  ("classification", "Class.", "Classification datasets it learned from."),
                  ("regression", "Regr.", "Regression datasets it learned from."))],
            *[c for task, title in (("classification", "Loss (class.)"),
                                    ("regression", "Loss (regr.)"))
              for c in (
                  Column(title, _loss(task), lambda r, task=task: num(_loss(task)(r), 3),
                         about="Of the best of the three recommended, in datasets it had not "
                               "seen. Less is better."),
                  Column("Verdict", lambda r, task=task: tr(self._verdict(r, task)[0]),
                         color=lambda r, task=task: self._verdict(r, task)[1],
                         about="Against always using the same algorithms."))],
            Column("Notes", lambda r: r["notes"]),
        ], key=lambda r: (r["key"], r["version"]))
        self.table.changed.connect(self._selection_changed)
        self.table.activated_row.connect(lambda _: self.use())
        upper = QWidget()
        lay = QVBoxLayout(upper)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.table)
        row = QHBoxLayout()
        self.buttons = {}
        for key, call in (("Use this one", self.use), ("Rename…", self._ask_rename),
                          ("Notes…", self._ask_notes), ("Export…", self._ask_export),
                          ("Import…", self._ask_import), ("Delete…", self._ask_delete)):
            b = self.buttons[key] = QPushButton()
            b.setAutoDefault(False)
            self.bind(b.setText, key)
            b.clicked.connect(lambda _=False, call=call: call())
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)

        lower = QWidget()
        lay = QHBoxLayout(lower)
        lay.setContentsMargins(0, 0, 0, 0)
        self.plots, self.texts = {}, {}
        for task in TASK_LABELS:
            col = QVBoxLayout()
            self.plots[task], self.texts[task] = plot(), Note()
            self.texts[task].setAlignment(Qt.AlignmentFlag.AlignTop)
            col.addWidget(self.plots[task].framed(), 1)
            col.addWidget(self.texts[task])
            lay.addLayout(col, 1)
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.splitter.addWidget(upper)
        self.splitter.addWidget(lower)
        self.splitter.setSizes([260, 420])
        self.splitter.setChildrenCollapsible(False)
        self.mainArea.layout().addWidget(self.splitter)
        if self.splitter_state:
            self.splitter.restoreState(self.splitter_state)
        self.splitter.splitterMoved.connect(
            lambda *_: setattr(self, "splitter_state", bytes(self.splitter.saveState())))
        self.i18n_init("recommendationmodels")
        bus.models.connect(self.read)
        bus.knowledge.connect(self._fill_bases)
        self._fill_bases()
        self.busy(False)
        self.read()

    def sizeHint(self):
        return QSize(1400, 760)

    @staticmethod
    def _verdict(row, task):
        if not row["datasets"].get(task):
            return "", GREY
        return VERDICTS[verdict(row["validation"].get(task))]

    # - bases -
    @Inputs.bases
    def set_base(self, index, base):
        self.connected[index] = base

    @Inputs.bases.insert
    def insert_base(self, index, base):
        self.connected.insert(index, base)

    @Inputs.bases.remove
    def remove_base(self, index):
        self.connected.pop(index)

    def handleNewSignals(self):
        self._fill_bases()

    def _fill_bases(self):
        """Lista las bases del almacén. Si hay alguna conectada, mandan las conectadas."""
        self._filling = True
        self.base_list.clear()
        wired = {b.key for b in self.connected}
        chosen = wired or set(self.ticked)
        for key, summary in store().knowledge_bases():
            if "error" in summary:
                continue
            n = summary["datasets"]
            item = QListWidgetItem("%s (%s)" % (base_name(key, summary), num(sum(n.values()), 0)))
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
                          if not wired else Qt.ItemFlag.ItemIsEnabled)
            item.setCheckState(Qt.CheckState.Checked if key in chosen
                               else Qt.CheckState.Unchecked)
            self.base_list.addItem(item)
        self._filling = False
        self.base_note.setText(tr("The connected ones.") if wired else tr(
            "Tick at least one, or connect Knowledge Base. Several are joined."))
        self._enable_buttons()

    def _base_ticked(self, _):
        if not self._filling:
            self.ticked = self.bases_to_use()
            self._enable_buttons()

    def bases_to_use(self):
        items = (self.base_list.item(i) for i in range(self.base_list.count()))
        return [i.data(Qt.ItemDataRole.UserRole) for i in items
                if i.checkState() == Qt.CheckState.Checked]

    # - entrenar -
    def _target_changed(self, _=None):
        self.name_edit.setVisible(self.target_combo.currentData() is None)
        self._enable_buttons()

    def train(self):
        keys = self.bases_to_use()
        if keys and self._can_save():
            self.clear_notes()
            self._saving = (self.target_combo.currentData(), self.name_edit.text().strip(),
                            self.notes_edit.text().strip())
            self.launch(_train, keys, 5 if self.thorough else 1)

    def _can_save(self):
        return self.target_combo.currentData() is not None or bool(self.name_edit.text().strip())

    def completed(self, recommender):
        model, name, notes = self._saving
        try:
            ref = store().save_model(recommender, name=name or None, model=model, notes=notes)
        except (LocalizedError, OSError) as error:
            self.problem(error)
            return
        self.chosen_model = (ref.model, ref.version)
        self.name_edit.clear()
        self.notes_edit.clear()
        missing = [t for t in TASK_LABELS if t not in recommender.tasks]
        if missing:
            self.say(self.Information.note, "Too few datasets to learn about {}.", ", ".join(
                tr(TASK_LABELS[t]).lower() for t in missing))
        self._later(bus.models.emit)

    def busy(self, value):
        self.stop_button.setEnabled(value)
        self.base_list.setEnabled(not value)
        self._enable_buttons()

    # - lista -
    def read(self):
        self.clear_msg(self.Error.failure)
        try:
            self.rows = read_models()
        except (LocalizedError, OSError) as error:
            self.rows = []
            self.problem(error)
        known = {(r["key"], r["version"]) for r in self.rows}
        if self.chosen_model not in known:
            self.chosen_model = ()
        self.table.set_rows(self.rows, keep=[self.chosen_model] if self.chosen_model else [
            (r["key"], r["version"]) for r in self.rows if r["active"]])
        current = self.target_combo.currentData()
        self.target_combo.blockSignals(True)
        self.target_combo.clear()
        self.target_combo.addItem(tr("A new model"), None)
        seen = set()
        for r in self.rows:
            if not r["factory"] and r["key"] not in seen:
                seen.add(r["key"])
                self.target_combo.addItem(tr("New version of “{}”").format(r["name"]), r["key"])
        self.target_combo.setCurrentIndex(max(self.target_combo.findData(current), 0)
                                          if current else 0)
        self.target_combo.blockSignals(False)
        self._target_changed()
        self.show_comparison()
        self.send_model()

    def current(self):
        rows = self.table.selected()
        return rows[0] if rows else None

    def _selection_changed(self):
        row = self.current()
        # la que está en uso no se fija: si cambia el modelo en uso, la salida cambia con él
        self.chosen_model = () if row is None or row["active"] else (row["key"], row["version"])
        self._enable_buttons()
        self.show_comparison()
        self.send_model()

    def _enable_buttons(self, *_):
        if not hasattr(self, "buttons") or not hasattr(self, "train_button"):
            return
        idle, chosen = self.task is None, self.table.selected()
        row = chosen[0] if len(chosen) == 1 else None
        own = idle and row is not None and not row["factory"]
        self.train_button.setEnabled(idle and bool(self.bases_to_use()) and self._can_save())
        self.buttons["Use this one"].setEnabled(row is not None and not row["active"])
        for key in ("Rename…", "Notes…", "Delete…"):
            self.buttons[key].setEnabled(own)
        self.buttons["Export…"].setEnabled(row is not None)
        self.buttons["Import…"].setEnabled(idle)

    def send_model(self):
        row, model = self.current(), None
        if row is None:
            row = next((r for r in self.rows if r["active"]), None)
        if row is not None:
            try:
                model = load_model(row["key"], row["version"])
            except (LocalizedError, OSError) as error:
                self.problem(error)
        self.Outputs.model.send(model)

    # - acciones (las preguntas van aparte para poder probarlas) -
    def _attempt(self, call, *args, **kwargs):
        self.clear_msg(self.Error.failure)
        try:
            out = call(*args, **kwargs)
        except (LocalizedError, OSError) as error:
            self.problem(error)
            return None
        bus.models.emit()
        return out

    def use(self):
        row = self.current()
        if row is not None:
            self.chosen_model = ()
            self._attempt(store().activate, row["key"], row["version"])

    def _ask_rename(self):
        row = self.current()
        name, ok = QInputDialog.getText(self, tr("Rename…").rstrip("…"), tr("Name:"),
                                        text=row["name"])
        if ok and name.strip():
            self.rename(name.strip())

    def rename(self, name):
        self._attempt(store().rename, self.current()["key"], name)

    def _ask_notes(self):
        row = self.current()
        notes, ok = QInputDialog.getMultiLineText(self, tr("Notes…").rstrip("…"), tr(
            "Notes on this version:"), row["notes"])
        if ok:
            self.annotate(notes.strip())

    def annotate(self, notes):
        row = self.current()
        self._attempt(store().annotate, row["key"], notes, row["version"])

    def _ask_export(self):
        row = self.current()
        path, _ = QFileDialog.getSaveFileName(
            self, tr("Export…").rstrip("…"), os.path.join(os.path.expanduser("~"), "%s v%d%s" % (
                row["name"], row["version"], MODEL_EXTENSION)), _files())
        if path:
            self.export(path if path.endswith(MODEL_EXTENSION) else path + MODEL_EXTENSION)

    def export(self, path):
        row = self.current()
        self._attempt(store().export_model, row["key"], path, row["version"])

    def _ask_import(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Import…").rstrip("…"),
                                              os.path.expanduser("~"), _files())
        if path:
            self.import_file(path)

    def import_file(self, path):
        ref = self._attempt(store().import_model, path)
        if ref is not None:
            self.table.select_keys([(ref.model, ref.version)])

    def _ask_delete(self):
        row = self.current()
        yes = QMessageBox.StandardButton.Yes
        if QMessageBox.question(self, tr("Delete…").rstrip("…"), tr(
                "Delete version {} of “{}”? This cannot be undone.").format(
                    row["version"], row["name"]), yes | QMessageBox.StandardButton.No) == yes:
            self.delete()

    def delete(self):
        row = self.current()
        self._attempt(store().delete, row["key"], row["version"])

    # - comparación -
    def retranslate_dynamic(self):
        self.table.retranslate()
        self._fill_bases()
        self.read()

    def show_comparison(self):
        rows = self.table.selected()[:MAX_COMPARED]
        for task in TASK_LABELS:
            known = [r for r in rows if tested(r["validation"].get(task))]
            p, note = self.plots[task], self.texts[task]
            p.clear()
            p.getAxis("left").setTicks([[]])
            p.set_heading("%s: %s" % (tr(TASK_LABELS[task]), tr("average loss (less is better)")),
                          TASK_COLORS[task])
            if not known:
                note.setText(tr("Nothing to show about this task.") if rows
                             else tr("Choose a model to see how it does."))
            elif len(known) == 1:
                self._show_one(p, note, task, known[0]["validation"][task])
            else:
                self._show_several(p, note, task, known)

    def _show_one(self, p, note, task, v):
        name = algorithm_name(task, v["fixed_name"])
        values = [v["top1"], v["fixed1"], v["top3"], v["fixed3"], v["random1"]]
        color = TASK_COLORS[task]
        named_bars(p, [tr("First recommended"), tr("Always {}").format(name),
                       tr("Best of the three"), tr("Always the same three"),
                       tr("One at random")], values, [color, GREY, color, GREY, GREY],
                   [num(x, 3) for x in values], soft=(1, 3, 4))
        note.setText(expectations(v, task) + "<br>" + tr(
            "Trying the three takes {} less time than trying them all.").format(
                percent(v["time_saved3"])))

    @staticmethod
    def _show_several(p, note, task, rows):
        names, values, colors, soft = [], [], [], []
        for r in rows:
            v = r["validation"][task]
            names += ["%s v%d" % (r["name"], r["version"]), tr("Always the same three")]
            values += [v["top3"], v["fixed3"]]
            colors += [TASK_COLORS[task], GREY]
            soft.append(len(names) - 1)
        named_bars(p, names, values, colors, [num(x, 3) for x in values], soft)
        note.setText(tr("Each model was tested with the datasets of its own bases: two of them "
                        "can only be compared if they come from the same bases. Compare each one "
                        "with its grey bar."))

    def send_report(self):
        self.report_table(tr("Models"), self.table)
        for task in TASK_LABELS:
            self.report_plot(tr(TASK_LABELS[task]), self.plots[task])
            self.report_raw(self.texts[task].text())


def _strings(v):
    if not isinstance(v, (list, tuple)):
        raise ValueError(v)
    return [x for x in v if isinstance(x, str)]


def _reference(v):
    if isinstance(v, (list, tuple)) and (not v or len(v) == 2 and isinstance(v[0], str)
                                         and isinstance(v[1], int)):
        return tuple(v)
    raise ValueError(v)


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWRecommendationModels).run()
