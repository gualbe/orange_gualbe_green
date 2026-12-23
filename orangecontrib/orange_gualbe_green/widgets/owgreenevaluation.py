# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Green Evaluation: entrena los algoritmos elegidos y mide lo que cuestan de verdad."""
import math

import numpy as np
from AnyQt.QtCore import QLocale, QSize, Qt
from AnyQt.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QLabel, QSpinBox, QSplitter)

from Orange.base import Learner
from Orange.data import ContinuousVariable, DiscreteVariable, Domain, StringVariable, Table
from Orange.widgets import gui
from Orange.widgets.settings import Setting
from Orange.widgets.utils.widgetpreview import WidgetPreview
from Orange.widgets.widget import Input, Output

from .. import api
from ..core.algorithms import get
from ..core.energy import CARBON, CARBON_SOURCE, CARBON_YEAR, FORMULA_SOURCE, POWER, guess_power
from ..i18n import LocalizedError, localized, msg_text, tr
from ._base import GreenWidget
from ._common import (GREEN, GREY, RED, STATUS_LABELS, Bar, Column, Note, NumberAxis, RowsTable,
                      algorithm_name, energy, esc, grams, metric_name, named_bars, num, number,
                      one_of, percent, plot, sanitize_settings, seconds, size, text)
from ._shared import active_model, base_name, bus, speed, store

TRIO, CHOSEN, ALL = "trio", "chosen", "all"
CUSTOM = "custom"


def _advise(data, state):
    state.set_status(tr("Describing the data…"))
    return "advice", api.Advice.of(data, active_model(), speed())


def _measure(data, keys, config, predicted, state):
    return "evaluation", api.evaluate(
        data, keys, config, predicted, on_event=state.set_partial_result,
        should_stop=state.is_interruption_requested)


def guess_zone():
    code = QLocale.system().name().rpartition("_")[2]
    return code if code in CARBON else "WORLD"


class OWGreenEvaluation(GreenWidget):
    name = "Green Evaluation"
    description = "Train the recommended algorithms, measure their accuracy, time, memory, " \
                  "energy and CO₂, and compare them with trying them all."
    icon = "icons/greenevaluation.svg"
    priority = 60
    keywords = ["energy", "carbon", "co2", "time", "green", "energía", "evaluación"]

    class Inputs:
        data = Input("Data", Table)
        advice = Input("Recommendation", api.Advice)

    class Outputs:
        results = Output("Results Table", Table)
        best = Output("Best Learner", Learner)

    what = Setting(TRIO)
    minutes = Setting(10.0)
    max_rows = Setting(50_000)
    power_key = Setting("")               # vacía: el de este ordenador
    watts = Setting(12.0)
    zone_key = Setting("")                # vacía: la del sistema
    intensity = Setting(459.0)
    pue = Setting(1.0)
    target_base = Setting("")

    def __init__(self):
        super().__init__()
        sanitize_settings(self, {
            "what": one_of((TRIO, CHOSEN, ALL)), "minutes": number(.5, 600),
            "max_rows": number(100, 10 ** 7, int), "power_key": one_of(("", CUSTOM, *POWER)),
            "watts": number(.1, 1000), "zone_key": one_of(("", CUSTOM, *CARBON)),
            "intensity": number(0, 5000), "pue": number(1, 5), "target_base": text})
        self.power_key = self.power_key or guess_power()
        self.zone_key = self.zone_key or guess_zone()
        self.data = self.given = self.advice = self.evaluation = None
        self.trio, self.predicted, self.running = [], {}, []

        box = self.tbox(self.controlArea, "Algorithms to train")
        self.tradios(box, "what", ((TRIO, "The three recommended"),
                                   (CHOSEN, "Those chosen in the table"),
                                   (ALL, "All, to compare")), self._plan_changed)
        self.plan_note = Note()
        box.layout().addWidget(self.plan_note)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        box.layout().addLayout(form)
        spin = self._decimal("minutes", .5, 600, " min", 1)
        self._field(form, "CPU limit per algorithm:", spin)
        spin = QSpinBox()
        spin.setRange(100, 10 ** 7)
        spin.setSingleStep(1000)
        spin.setValue(self.max_rows)
        spin.valueChanged.connect(self._rows_changed)
        self._field(form, "Rows, at most:", spin)
        row = gui.hBox(box)
        self.run_button = self.tbutton(row, "Measure", self.measure_now, autoDefault=False)
        self.stop_button = self.tbutton(row, "Stop", self.halt, autoDefault=False)

        box = self.tbox(self.controlArea, "Energy and CO₂")
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        box.layout().addLayout(form)
        self._field(form, "Computer:", self.tchoice("power_key", [
            (k, lambda p=p: localized(p.label)) for k, p in POWER.items()]
            + [(CUSTOM, "Another value")], self._energy_changed))
        self.watts_spin = self._decimal("watts", .1, 1000, " W", 2, self._energy_changed)
        self._field(form, "Power of a busy core:", self.watts_spin)
        self._field(form, "Electricity of:", self.tchoice("zone_key", [
            (k, lambda label=label: localized(label)) for k, (_, label) in CARBON.items()]
            + [(CUSTOM, "Another value")], self._energy_changed))
        self.intensity_spin = self._decimal("intensity", 0, 5000, " g/kWh", 0,
                                            self._energy_changed)
        self._field(form, "CO₂ per kWh:", self.intensity_spin)
        pue = self._decimal("pue", 1, 5, "", 2, self._energy_changed)
        self._field(form, "Overhead (PUE):", pue)
        self.bind(pue.setToolTip, "Energy of the building for each unit the computer uses: 1 at "
                                  "home, around 1.5 in a data centre.")
        self.source_note = Note()
        box.layout().addWidget(self.source_note)

        box = self.tbox(self.controlArea, "Add the result to a base")
        self.base_combo = QComboBox()
        self.base_combo.activated.connect(
            lambda i: setattr(self, "target_base", self.base_combo.itemData(i)))
        box.layout().addWidget(self.base_combo)
        self.add_button = self.tbutton(box, "Add", self.add_to_base, autoDefault=False)
        gui.rubber(self.controlArea)

        self.head = Note()
        self.mainArea.layout().addWidget(self.head)
        self.table = RowsTable([
            Column("Algorithm", lambda r: r["name"], lambda r: r["name"]
                   + (" ★" if r["trio"] else ""), about="★: one of the three recommended.",
                   color=lambda r: GREEN if r["trio"] else None, width=205),
            Column("State", lambda r: tr(STATUS_LABELS.get(r["m"].status, "Error")),
                   color=self._state_color, tip=self._state_tip, width=100),
            Column("Accuracy", lambda r: r["quality"], lambda r: num(r["quality"], 3)
                   if r["quality"] is not None else "", bar=self._quality_bar, width=150,
                   about="The main measure of the task, in cross-validation."),
            Column("CPU time", lambda r: r["m"].cpu_seconds, lambda r: seconds(r["m"].cpu_seconds)
                   if r["m"].measured else "", about="Of the whole cross-validation."),
            Column("Predicted", lambda r: r["m"].predicted_seconds,
                   lambda r: seconds(r["m"].predicted_seconds),
                   about="CPU time the model expected, before training."),
            Column("Memory", lambda r: r["m"].memory_mb or None,
                   lambda r: size(r["m"].memory_mb * 2 ** 20) if r["m"].memory_mb else ""),
            Column("Energy", lambda r: r["kwh"], lambda r: self._about(r, energy(r["kwh"])),
                   about="≈: with the predicted time."),
            Column("CO₂", lambda r: r["grams"], lambda r: self._about(r, grams(r["grams"]))),
        ], key=lambda r: r["m"].algorithm)
        self.table.changed.connect(self._chosen_changed)
        self.bars = plot(bottom=NumberAxis("bottom"))
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.splitter.addWidget(self.table)
        self.splitter.addWidget(self.bars.framed())
        self.splitter.setSizes([350, 330])
        self.splitter.setChildrenCollapsible(False)
        self.mainArea.layout().addWidget(self.splitter, 1)
        self.i18n_init("greenevaluation")
        bus.models.connect(self._model_changed)
        bus.knowledge.connect(self._fill_bases)
        self._fill_bases()
        self._energy_changed()
        self.busy(False)

    def sizeHint(self):
        return QSize(1420, 800)

    def _field(self, form, key, control):
        label = QLabel()
        self.bind(label.setText, key)
        form.addRow(label, control)

    def _decimal(self, attr, low, high, suffix, digits, callback=None):
        spin = QDoubleSpinBox()
        spin.setRange(low, high)
        spin.setDecimals(digits)
        spin.setSuffix(suffix)
        spin.setValue(getattr(self, attr))

        def changed(v):
            setattr(self, attr, v)
            if callback is not None:
                callback()
        spin.valueChanged.connect(changed)
        return spin

    # - entradas -
    @Inputs.data
    def set_data(self, data):
        self.data = data

    @Inputs.advice
    def set_advice(self, advice):
        self.given = advice

    def handleNewSignals(self):
        self.restart()

    def _model_changed(self):
        if self.given is None and self.data is not None and self.task is None:
            self.restart()

    def restart(self):
        self.halt()
        self.clear_notes()
        self.advice = self.evaluation = None
        self.trio, self.predicted = [], {}
        if self.data is None:
            self.publish()
        elif self.given is not None:
            if not self._matches(self.given):
                self.say(self.Warning.note, "The recommendation is for other data: it is ignored.")
                self.launch(_advise, self.data)
            else:
                self._use_advice(self.given)
        else:
            self.launch(_advise, self.data)

    def _matches(self, advice):
        """Si la recomendación es para estos datos."""
        try:
            return (advice.task, advice.data_name, advice.original_rows) == (
                api.task_of(self.data), self.data.name, len(self.data))
        except LocalizedError:
            return False

    def _use_advice(self, advice):
        self.advice = advice
        r = advice.recommend()
        self.trio = list(r.portfolio)
        self.predicted = {c.algorithm: c.seconds for c in r.candidates}
        self.publish()

    # - medir -
    @property
    def config(self):
        return api.Config(time_limit=60 * self.minutes, max_rows=self.max_rows, idle_wait=10)

    def _rows_changed(self, value):
        self.max_rows = value
        self._plan_changed()

    def keys(self):
        if self.advice is None:
            return []
        if self.what == TRIO:
            return self.trio
        if self.what == ALL:
            return list(self.predicted)
        return [k for k in self.table.selected_keys() if k in self.predicted]

    def _fits(self):
        return self.config.fits(min(self.advice.original_rows, self.max_rows))

    def _plan_changed(self):
        keys = self.keys()
        known = [self.predicted[k] for k in keys if math.isfinite(self.predicted[k])]
        if self.advice is None:
            self.plan_note.setText("–")
        elif not keys:
            self.plan_note.setText(tr("Choose algorithms in the table."))
        else:
            self.plan_note.setText("%s<br>%s" % (
                esc(", ".join(algorithm_name(self.advice.task, k) for k in keys)),
                tr("About {} of CPU, in {} trainings of each one").format(
                    seconds(sum(known) * self._fits()), self._fits())))
        self.run_button.setEnabled(self.task is None and bool(keys))

    def _chosen_changed(self):
        if self.what == CHOSEN:
            self._plan_changed()

    def measure_now(self):
        keys = self.keys()
        if keys and self.data is not None:
            self.clear_notes()
            self.running = keys
            self.launch(_measure, self.data, keys, self.config, dict(self.predicted))

    def on_partial_result(self, event):
        n = max(len(self.running), 1)
        self.progressBarSet(50 * (min(event.done / n, 1) + (event.phase == "quality")))
        if event.kind == "waiting":
            self.setStatusMessage(tr("Other programs are using the computer: waiting."))
        elif event.kind == "started":
            self.setStatusMessage(algorithm_name(self.advice.task, event.algorithm))
        elif event.kind == "dataset_error":
            self.show_localized(self.Error.failure, event.message)

    def completed(self, result):
        kind, value = result
        if kind == "advice":
            self._use_advice(value)
            return
        self.evaluation = value
        if any(m.measured and not m.clean for m in value.chosen()):
            self.say(self.Warning.note, "Other programs were using the computer: the times may "
                                        "be too long.")
        self.publish()

    def failed(self):
        self.publish()

    def busy(self, value):
        self.stop_button.setEnabled(value)
        self._plan_changed()
        self._enable_add()

    # - energía -
    def energy_model(self):
        watts = self.watts if self.power_key == CUSTOM else POWER[self.power_key].watts
        intensity = self.intensity if self.zone_key == CUSTOM else CARBON[self.zone_key][0]
        return api.EnergyModel(watts, float(intensity), pue=self.pue)

    def _energy_changed(self):
        model = self.energy_model()
        for spin, key, value in ((self.watts_spin, self.power_key, model.watts_per_core),
                                 (self.intensity_spin, self.zone_key, model.carbon_intensity)):
            spin.setEnabled(key == CUSTOM)
            spin.blockSignals(True)
            spin.setValue(value)
            spin.blockSignals(False)
        self.publish()

    # - salidas y vistas -
    def _rows(self):
        if self.advice is None:
            return []
        model, task = self.energy_model(), self.advice.task
        if self.evaluation is not None:
            measures = self.evaluation.measures.values()
        else:
            fits = self._fits()
            measures = [api.Measure(k, predicted_seconds=s * fits)
                        for k, s in self.predicted.items()]
            measures += [api.Measure(k, status="refused", message=m)
                         for k, m in self.advice.refused.items()]
        main = self.advice.metrics[0]
        rows = []
        for m in measures:
            kwh = m.kwh(model)
            rows.append({"m": m, "name": algorithm_name(task, m.algorithm), "kwh": kwh,
                         "grams": None if kwh is None else model.grams(kwh),
                         "quality": m.quality.get(main), "trio": m.algorithm in self.trio})
        rows.sort(key=lambda r: (r["quality"] is None, -(r["quality"] or 0), not r["trio"],
                                 r["kwh"] is None, r["kwh"] or 0))
        return rows

    def publish(self):
        self.show_all()
        e = self.evaluation
        best = None if e is None else e.best()
        self.Outputs.results.send(self._results_table())
        self.Outputs.best.send(None if best is None else self.advice.learner(best.algorithm))

    def retranslate_dynamic(self):
        self.table.retranslate()
        self._fill_bases()
        self.show_all()

    def show_all(self):
        rows = self._rows()
        qualities = [r["quality"] for r in rows if r["quality"] is not None]
        self._best = max(qualities) if qualities else None
        self.table.set_rows(rows)
        self.source_note.setText("<small>%s</small>" % tr(
            "Estimates, not a meter reading. Formula: {}. Electricity: Ember, {}.").format(
                "<a href='https://doi.org/10.1002/advs.202100707'>Green Algorithms</a>",
                CARBON_YEAR))
        self.source_note.setToolTip("\n".join((
            FORMULA_SOURCE, CARBON_SOURCE, POWER[self.power_key].source
            if self.power_key in POWER else "")).strip())
        self.head.setText(self._headline())
        self._draw(rows)
        self._plan_changed()
        self._enable_add()

    def _headline(self):
        if self.advice is None:
            return tr("Connect some data with a target.")
        e, model = self.evaluation, self.energy_model()
        if e is None:
            return tr("Nothing has been trained yet: these are predictions. Press “Measure” to "
                      "train and measure.")
        best = e.best()
        lines = []
        if best is None:
            lines.append(tr("<b>None of the algorithms could be measured.</b>"))
        else:
            lines.append(tr("<b>The best: {}</b> ({}: {}).").format(
                esc(algorithm_name(e.task, best.algorithm)), metric_name(e.metrics[0]),
                num(best.quality[e.metrics[0]], 3)))
        spent, everything, unknown = e.totals(model)
        lines.append(tr("Evaluating what was chosen takes <b>{}</b> ({} of CO₂).").format(
            energy(spent), grams(model.grams(spent))))
        rest = sum(m.status == "predicted" for m in e.measures.values())
        if rest and everything > 0:
            lines.append(tr("Trying them all would take about {}: <b>{} saved</b>.").format(
                energy(everything), percent(1 - spent / everything)))
            if unknown:
                lines.append(tr("Algorithms without an estimate: {}.").format(unknown))
        elif self.trio and all(e.measures[k].measured for k in self.trio):
            lines.append(self._against_trio(e, model, best))
        return " ".join(lines)

    def _against_trio(self, e, model, best):
        """Con todos medidos se ve lo que habría dado hacer caso a la recomendación."""
        main = e.metrics[0]
        values = [e.measures[k].quality.get(main) for k in self.trio]
        values = [v for v in values if v is not None]
        if not values or best is None:
            return ""
        cost = sum(e.measures[k].kwh(model) for k in self.trio)
        total = e.totals(model)[0]
        saved = percent(1 - cost / total if total else None)
        lost = best.quality[main] - max(values)
        if lost < .0005:
            return tr("With only the three recommended: the same accuracy and <b>{} less "
                      "energy</b>.").format(saved)
        return tr("With only the three recommended: {} less accuracy and <b>{} less energy</b>."
                  ).format(num(lost, 3), saved)

    @staticmethod
    def _about(row, value):
        return value if row["m"].measured or value == "–" else "≈ " + value

    @staticmethod
    def _state_color(row):
        return {"ok": GREEN, "predicted": GREY, "refused": GREY}.get(row["m"].status, RED)

    @staticmethod
    def _state_tip(row):
        m = row["m"]
        return msg_text(m.message) if m.message else tr(STATUS_LABELS.get(m.status, "Error"))

    def _quality_bar(self, row):
        q = row["quality"]
        return None if q is None else Bar(
            fill=max(q, 0), color=GREEN if q == self._best else GREY)

    def _draw(self, rows):
        shown = sorted((r for r in rows if r["kwh"] is not None and math.isfinite(r["kwh"])),
                       key=lambda r: r["kwh"])
        if not shown:
            self.bars.clear()
            self.bars.getAxis("left").setTicks([[]])
            self.bars.set_heading("")
            self.bars.setLabel("bottom", "")
            return
        unit, scale = ("Wh", 1e3) if shown[-1]["kwh"] >= 1e-4 else ("mWh", 1e6)
        named_bars(self.bars, [r["name"] for r in shown], [scale * r["kwh"] for r in shown],
                   [GREEN if r["trio"] else GREY for r in shown],
                   [self._about(r, energy(r["kwh"])) for r in shown],
                   soft=[i for i, r in enumerate(shown) if not r["m"].measured])
        self.bars.set_heading(tr("Energy of evaluating each algorithm. Solid: measured. Soft: "
                                 "predicted. Green: recommended"))
        self.bars.setLabel("bottom", unit)

    def _results_table(self):
        e = self.evaluation
        if e is None:
            return None
        rows, states = self._rows(), ("ok", "predicted", "refused", "timeout", "memory", "error",
                                      "crash")
        value = lambda v: np.nan if v is None else v
        domain = Domain(
            [DiscreteVariable("status", values=states)]
            + [ContinuousVariable(m) for m in e.metrics]
            + [ContinuousVariable(k) for k in (
                "CPU seconds", "predicted CPU seconds", "wall seconds", "memory MB", "Wh",
                "g CO2")]
            + [DiscreteVariable("recommended", values=("no", "yes"))],
            metas=[StringVariable("algorithm"), StringVariable("cause")])
        x = np.array([[states.index(r["m"].status if r["m"].status in states else "error"),
                       *(value(r["m"].quality.get(m)) for m in e.metrics),
                       value(r["m"].cpu_seconds), value(r["m"].predicted_seconds),
                       value(r["m"].wall_seconds), r["m"].memory_mb or np.nan,
                       1000 * value(r["kwh"]), value(r["grams"]), r["trio"]]
                      for r in rows], dtype=float)
        out = Table.from_numpy(domain, x, metas=np.array(
            [[get(e.task, r["m"].algorithm).name, r["m"].cause] for r in rows], dtype=object))
        out.name = "%s: green evaluation" % e.name
        return out

    # - añadir a una base -
    def _fill_bases(self):
        self.base_combo.clear()
        for key, summary in store().knowledge_bases():
            if key != "factory" and "error" not in summary:
                self.base_combo.addItem(base_name(key, summary), key)
        i = self.base_combo.findData(self.target_base)
        if i < 0 and self.base_combo.count():
            i, self.target_base = 0, self.base_combo.itemData(0)
        self.base_combo.setCurrentIndex(i)
        if not self.base_combo.count():
            self.bind_empty()
        self._enable_add()

    def bind_empty(self):
        self.base_combo.addItem(tr("Create one in Knowledge Base"), "")

    def _enable_add(self):
        self.add_button.setEnabled(self.task is None and self.evaluation is not None and bool(
            self.evaluation.chosen()) and bool(self.base_combo.currentData()))

    def add_to_base(self):
        self.clear_msg(self.Error.failure)
        try:
            with store().open_knowledge(self.base_combo.currentData()) as base:
                datasets, results = self.evaluation.add_to(base)
        except (LocalizedError, OSError) as error:
            self.problem(error)
            return
        self.say(self.Information.note, "Added to the base. Datasets: {}. Results: {}.", datasets, results)
        bus.knowledge.emit()

    def send_report(self):
        if self.advice is None:
            return
        self.report_items(((tr("Dataset"), self.data.name), (tr("Model"), self.advice.model.label)))
        self.report_raw(self.head.text())
        self.report_table(tr("Algorithms"), self.table)
        self.report_plot(tr("Energy"), self.bars)
        self.report_raw(self.source_note.text())

    def onDeleteWidget(self):
        if self.evaluation is not None:
            self.evaluation.close()
        super().onDeleteWidget()


if __name__ == "__main__":  # pragma: no cover
    WidgetPreview(OWGreenEvaluation).run(set_data=Table("heart_disease"))
