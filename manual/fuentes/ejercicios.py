# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Hace de verdad los ejercicios del manual, guarda sus capturas e imprime sus cifras.

    python ejercicios.py CARPETA_DE_CAPTURAS [1 2 4 5 6 7 9]     (con el Python de Orange)

El 2 incluye el 3, y el 7 incluye el 8. Miden: conviene lanzarlos de uno en uno y con el ordenador
tranquilo. El 6 no descarga nada: usa la copia que dejó assets/construir_base.py.
"""
import os
import shutil
import sys
import time

from lienzo import DATA, Flujo, errores, filas, foto, foto_enlaces, hasta, limpio, listo, pausa

from AnyQt.QtCore import Qt
from AnyQt.QtWidgets import QComboBox, QRadioButton, QSpinBox

TRES = ("First Learner", "Second Learner", "Third Learner")
DESCARGAS = os.path.expanduser("~/Library/Caches/orange_gualbe_green/downloads")


def pulsa(w, texto):
    next(b for b in w.findChildren(QRadioButton) if b.text() == texto).click()
    pausa(.3)


def elige(combo, dato):
    combo.setCurrentIndex(combo.findData(dato))
    combo.activated.emit(combo.currentIndex())
    pausa(.4)


def recomienda(f, clave="ar"):
    ar = f.w(clave)
    hasta(lambda: ar.outcome is not None)
    listo(ar)
    return ar


def di_ar(ar):
    print("medida", ar.outcome.metric, "· trío", ar.outcome.portfolio)
    filas(ar.table)


def comprueba(ts):
    """Espera a Test and Score, que no enseña su estado, y dice sus resultados."""
    ts.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    ts.show()
    hasta(lambda: ts._OWTestAndScore__state.name == "Done")
    pausa(1)
    m = ts.score_table.model
    for i in range(m.rowCount()):
        print("  ", {str(m.headerData(j, Qt.Orientation.Horizontal)): m.data(m.index(i, j))
                     for j in range(m.columnCount())})


def mide(ge):
    t = time.monotonic()
    ge.measure_now()
    listo(ge)
    print("medir: %.0f s ·" % (time.monotonic() - t), limpio(ge.head.text()))
    filas(ge.table)


def uno():
    f = Flujo()
    f.archivo("f", "heart_disease.tab")
    ar, ts = f.pon("ar", "AR"), f.pon("ts", "TS")
    f.une(("f", DATA, "ar", DATA))
    di_ar(recomienda(f))
    foto(ar, "ej1_ar")
    f.une(("f", DATA, "ts", DATA), *[("ar", o, "ts", "Learner") for o in TRES])
    foto_enlaces(f.nodos["ar"], f.nodos["ts"], "ej1_enlaces", [(o, "Learner") for o in TRES])
    comprueba(ts)
    foto(ts, "ej1_ts", (1080, 560))
    ar.tabs.setCurrentIndex(1)
    foto(ar, "ej1_parecidos")
    filas(ar.similar)
    ar.tabs.setCurrentIndex(0)
    f.archivo("f", "titanic.tab")
    pausa(1)
    di_ar(recomienda(f))


def dos_y_tres():
    f = Flujo()
    f.archivo("f", "heart_disease.tab")
    f.pon("ar", "AR")
    ge = f.pon("ge", "GE")
    f.une(("f", DATA, "ar", DATA))
    recomienda(f)
    f.une(("f", DATA, "ge", DATA), ("ar", "Recommendation", "ge", "Recommendation"))
    listo(ge)
    foto(ge, "ej2_antes")
    filas(ge.table)
    mide(ge)
    foto(ge, "ej2_despues")
    zona = next(c for c in ge.findChildren(QComboBox) if c.findData("DE") >= 0)
    for pais in ("FR", "DE", "ES"):
        elige(zona, pais)
        print(pais, limpio(ge.head.text()))
    ge.pue = 1.5
    ge._energy_changed()
    print("PUE 1,5:", limpio(ge.head.text()))
    ge.pue = 1.0
    ge._energy_changed()
    pulsa(ge, "Todos, para comparar")
    mide(ge)
    foto(ge, "ej3_despues")


def cuatro():
    f = Flujo()
    f.archivo("f", "housing.tab")
    ar = f.pon("ar", "AR")
    f.une(("f", DATA, "ar", DATA))
    di_ar(recomienda(f))
    foto(ar, "ej4_acierto")
    for peso in (50, 100):
        ar.slider.setValue(peso)
        pausa(1)
        listo(ar)
        print("deslizador", peso)
        di_ar(ar)
        if peso == 50:
            foto(ar, "ej4_peso50")
    ar.slider.setValue(0)
    elige(ar.metric_combo, ar.metric_combo.itemData(2))
    listo(ar)
    print(ar.metric_combo.currentText())
    di_ar(ar)


def cinco():
    f = Flujo()
    for i, nombre in enumerate(("heart_disease", "brown-selected", "iris", "titanic", "zoo")):
        f.archivo("f%d" % i, nombre + ".tab")
        mf = f.pon("m%d" % i, "MF")
        f.une(("f%d" % i, DATA, "m%d" % i, DATA))
        hasta(lambda w=mf: w.outcome is not None)
        listo(mf)
        print(nombre, limpio(mf.model_note.text()))
        if i < 2:
            filas(mf.table)
            foto(mf, "ej5_" + nombre.split("_")[0].split("-")[0])


def seis():
    from orangecontrib.orange_gualbe_green.core import store
    f = Flujo()
    c = f.pon("c", "Cat")
    f.pon("ar", "AR")
    f.une(("c", DATA, "ar", DATA))
    listo(c)
    elige(c.task_combo, "classification")
    giros = c.findChildren(QSpinBox)
    for giro, valor in zip(giros, (100, 1000, 20)):
        giro.setValue(valor)
    c.open_check.click()
    c.family_check.click()
    pausa(.3)
    print(c.count_label.text())
    foto(c, "ej6_filtrado")
    c.search_edit.setText("wine")
    pausa(.3)
    c.table.select_keys([e.key for e in c.shown() if e.name == "wine_recognition"])
    pausa(.3)
    destino = os.path.join(store.default_root(), "downloads", "pmlb", "wine_recognition")
    shutil.copytree(os.path.join(DESCARGAS, "pmlb", "wine_recognition"), destino)
    c.get_button.click()
    listo(c)
    foto(c, "ej6_descargado")
    di_ar(recomienda(f))
    foto(f.w("ar"), "ej6_ar")
    c.search_edit.clear()
    c.open_check.click()
    c.family_check.click()
    elige(c.task_combo, "regression")
    for giro, valor in zip(giros, (10000, 0, 0)):
        giro.setValue(valor)
    pausa(.3)
    print("reto:", c.count_label.text())


def siete_y_ocho():
    f = Flujo()
    k = f.pon("k", "KB")
    k.tabs.setCurrentIndex(1)
    foto(k, "kb_tab1")
    filas(k.algorithms)
    k.tabs.setCurrentIndex(0)
    for i, nombre in enumerate(("zoo", "brown-selected", "housing")):
        f.archivo("f%d" % i, nombre + ".tab")
        f.une(("f%d" % i, DATA, "k", DATA))
    print(limpio(k.input_note.text()), "· medir activo:", k.run_button.isEnabled())
    k.copy("Fábrica + mis datos")
    pausa(.6)
    t = time.monotonic()
    k.run_button.click()
    hasta(lambda: k.last is not None and k.last.done >= 5)
    foto(k, "ej7_midiendo")
    listo(k)
    pausa(1)
    print("medir: %.0f s ·" % (time.monotonic() - t), limpio(k.progress_note.text()),
          limpio(k.base_note.text()))
    nuevos = [d for d in k.content["datasets"] if d["name"] in ("zoo", "brown-selected", "housing")]
    for d in nuevos:
        print("  ", {c: d[c] for c in ("name", "family", "good", "total", "best", "quality")})
    k.table.select_keys([d["id"] for d in nuevos if d["name"] == "brown-selected"])
    k.table.scrollTo(k.table.currentIndex())
    foto(k, "ej7_medida")
    k.table.clearSelection()
    k.run_button.click()
    listo(k)
    print("otra vez:", limpio(k.progress_note.text()))

    m = f.pon("m", "RM")
    f.une(("k", "Knowledge Base", "m", "Knowledge Base"))
    m.name_edit.setText("Mi modelo")
    m.notes_edit.setText("Fábrica + zoo, brown y housing")
    foto(m, "ej8_rellena")
    t = time.monotonic()
    m.train_button.click()
    listo(m)
    pausa(1)
    print("entrenar: %.0f s" % (time.monotonic() - t))
    filas(m.table)
    claves = [(r["key"], r["version"]) for r in m.rows]
    m.table.select_keys(claves)
    pausa(.5)
    foto(m, "ej8_comparar")
    print([limpio(x.text()) for x in m.texts.values()])
    m.table.select_keys([c for c in claves if c[0] != "factory"])
    pausa(.3)
    m.buttons["Use this one"].click()
    pausa(.6)
    foto(m, "ej8_en_uso")
    m.target_combo.setCurrentIndex(1)
    m.notes_edit.setText("Examinado cinco veces")
    m.thorough = True
    t = time.monotonic()
    m.train_button.click()
    listo(m)
    pausa(1)
    print("entrenar con cinco: %.0f s" % (time.monotonic() - t))
    filas(m.table)


def nueve(nombre="brown-selected", capturas=True):
    toma = foto if capturas else lambda *a, **k: None
    f = Flujo()
    f.archivo("f", nombre + ".tab")
    s = f.pon("s", "Sampler")
    f.une(("f", DATA, "s", DATA))
    s.sampling_type, s.sampleSizePercentage = s.FixedProportion, 70
    s.commit()
    pausa(.5)
    ar, ge = f.pon("ar", "AR"), f.pon("ge", "GE")
    f.une(("s", "Data Sample", "ar", DATA))
    di_ar(recomienda(f))
    f.une(("s", "Data Sample", "ge", DATA), ("ar", "Recommendation", "ge", "Recommendation"))
    listo(ge)
    mide(ge)
    toma(ge, "ej9_ge")
    ts, cal, pred = f.pon("ts", "TS"), f.pon("cal", "Cal"), f.pon("p", "Pred")
    f.une(("s", "Data Sample", "ts", DATA), ("s", "Remaining Data", "ts", "Test Data"),
          ("ge", "Best Learner", "ts", "Learner"))
    pulsa(ts, "Test on test data")
    comprueba(ts)
    if capturas:
        foto_enlaces(f.nodos["s"], f.nodos["ts"], "ej9_enlaces",
                     [("Data Sample", "Data"), ("Remaining Data", "Test Data")])
    pulsa(cal, "No calibration")
    pulsa(cal, "No threshold optimization")
    f.une(("s", "Data Sample", "cal", DATA), ("ge", "Best Learner", "cal", "Base Learner"),
          ("cal", "Model", "p", "Predictors"), ("s", "Remaining Data", "p", DATA))
    pausa(3)
    toma(cal, "ej9_cal")
    toma(pred, "ej9_pred", (1080, 620))
    print("modelo entrenado:", cal.model is not None, "· predictores:", len(pred.predictors))


EJERCICIOS = {"1": uno, "2": dos_y_tres, "4": cuatro, "5": cinco, "6": seis, "7": siete_y_ocho,
              "9": nueve, "9r": lambda: nueve("housing", False)}
if __name__ == "__main__":
    for n in sys.argv[2:] or EJERCICIOS:
        print("== ejercicio", n, flush=True)
        EJERCICIOS[n]()
    assert not errores, "ha habido errores"
    print("== hecho")
