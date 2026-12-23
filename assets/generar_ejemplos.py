# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.

"""Genera los workflows de ejemplo de Help → Example Workflows.

Uso, con el Python de Orange.app (3.40; con la 3.41 no valdrían para la anterior):
    python assets/generar_ejemplos.py [--imagenes CARPETA]

``--imagenes`` guarda además una captura del lienzo de cada uno (en macOS, con
``QT_QPA_PLATFORM=cocoa`` para que salga con la letra del sistema).

Al importarlo, las bases, los modelos y el idioma pasan a una carpeta temporal: ni los ejemplos
ni sus pruebas leen ni escriben los del usuario.
"""
import os
import sys

from ejemplos_lienzo import abre, datos_de_orange, dibuja, genera, temporal, termina

from orangecontrib.orange_gualbe_green import i18n
from orangecontrib.orange_gualbe_green.core import store

ALMACEN = os.path.join(temporal(), "datos")         # no existe hasta que algo escriba en él
os.environ["XDG_CONFIG_HOME"] = temporal()          # el idioma elegido
i18n.write_help_pref = lambda lang: None
store.default_root = lambda: ALMACEN

RECOMIENDA, EVALUA, DESCRIBE = "OWAlgorithmRecommender", "OWGreenEvaluation", "OWMetaFeatures"
# El ordenador y el país los pone Green Evaluation al abrirse: no pueden ser los de quien genera
DE_CADA_UNO = dict(what="trio", power_key="", zone_key="", target_base="")
SIN_CALIBRAR = dict(calibration=2, threshold=2)     # Calibrated Learner solo entrena


def en_es(en, es):
    return en + "\n\n" + es


EJEMPLOS = [
    dict(
        fichero="1-recommend.ows",
        titulo="Green Computing 1: three algorithms to try, before training any",
        descripcion="Algorithm Recommender looks at some data on animals and says which algorithms "
                    "to try, with their expected loss, time and risk. / Algorithm Recommender mira "
                    "unos datos de animales y dice qué algoritmos probar, con su pérdida esperada, "
                    "su tiempo y su riesgo.",
        nodos={
            "datos": ("OWFile", None, (130, 190), datos_de_orange("zoo.tab")),
            "ar": (RECOMIENDA, None, (370, 190), {}),
            "tabla": ("OWTable", "Ranking", (610, 190), {}),
        },
        enlaces=[("datos", "Data", "ar", "Data"),
                 ("ar", "Ranking", "tabla", "Data")],
        notas=[(60, 20, 390, 100, en_es(
                    "Open Algorithm Recommender: the three cards are the algorithms to try. "
                    "Nothing has been trained, and the model did not know these data.",
                    "Abra Algorithm Recommender: las tres tarjetas son los algoritmos que "
                    "conviene probar. No se ha entrenado nada, y el modelo no conocía estos "
                    "datos.")),
               (500, 20, 390, 100, en_es(
                    "They are chosen to complement each other, so they need not be the first "
                    "three of the ranking.",
                    "Se eligen para que se complementen: no tienen por qué ser los tres primeros "
                    "del ranking.")),
               (60, 290, 830, 100, en_es(
                    "Try the three. With the built-in model, in classification they improve on "
                    "always using the same ones, by a small but clear margin; the first one alone, "
                    "only probably. In regression, no difference has been proven.",
                    "Pruebe los tres. Con el modelo de fábrica, en clasificación mejoran a usar "
                    "siempre los mismos, por un margen pequeño pero claro; el primero solo, "
                    "probablemente. En regresión no hay diferencia demostrada."))]),
    dict(
        fichero="2-describe.ows",
        titulo="Green Computing 2: is this dataset like the known ones?",
        descripcion="Meta-Features describes two datasets with numbers and compares them with "
                    "those the recommendation learned from. / Meta-Features describe dos conjuntos "
                    "de datos con números y los compara con aquellos de los que aprendió la "
                    "recomendación.",
        nodos={
            "corazon": ("OWFile", "Heart disease", (110, 190), datos_de_orange("heart_disease.tab")),
            "genes": ("OWFile", "Yeast genes", (110, 320), datos_de_orange("brown-selected.tab")),
            "m1": (DESCRIBE, "Meta-Features (heart)", (330, 190), {}),
            "m2": (DESCRIBE, "Meta-Features (genes)", (330, 320), {}),
            "junta": ("OWConcatenate", None, (560, 255), {}),
            "tabla": ("OWTable", "Both together", (760, 255), {}),
        },
        enlaces=[("corazon", "Data", "m1", "Data"),
                 ("genes", "Data", "m2", "Data"),
                 ("m1", "Meta-Features", "junta", "Additional Data"),
                 ("m2", "Meta-Features", "junta", "Additional Data"),
                 ("junta", "Data", "tabla", "Data")],
        notas=[(60, 20, 390, 115, en_es(
                    "Open both Meta-Features: they describe any dataset with the same numbers. In "
                    "the map, the star is this dataset and the dots, those the model knows.",
                    "Abra los dos Meta-Features: describen cualquier conjunto con los mismos "
                    "números. En el mapa, la estrella es este conjunto y los puntos, los que "
                    "conoce el modelo.")),
               (500, 20, 390, 115, en_es(
                    "The table shows both together, one row per dataset: number of rows and "
                    "columns, gaps, classes, relation with the target…",
                    "La tabla los enseña juntos, una fila por conjunto: número de filas y "
                    "columnas, huecos, clases, relación con el objetivo…")),
               (60, 410, 830, 115, en_es(
                    "The heart data are not unusual: the model learned from them. The genes are "
                    "more unusual than most of the known datasets: few rows for so many columns, "
                    "and almost all with gaps. The more unusual, the more caution with the "
                    "recommendation.",
                    "Los datos del corazón no son raros: el modelo aprendió de ellos. Los genes "
                    "son más raros que la mayoría de los conjuntos conocidos: pocas filas para "
                    "tantas columnas, y casi todas con huecos. Cuanto más raros, más cautela con "
                    "la recomendación."))]),
    dict(
        fichero="3-measure.ows",
        titulo="Green Computing 3: measure accuracy, time, energy and CO₂",
        descripcion="Green Evaluation trains the three recommended algorithms when you press "
                    "Measure, and the best one is checked with rows set apart. / Green Evaluation "
                    "entrena los tres recomendados al pulsar «Medir», y el mejor se comprueba con "
                    "filas apartadas.",
        nodos={
            "datos": ("OWFile", None, (90, 260), datos_de_orange("brown-selected.tab")),
            "reparto": ("OWDataSampler", "Set 30% apart", (240, 260),
                        dict(sampling_type=0, sampleSizePercentage=70, use_seed=True)),
            "ar": (RECOMIENDA, None, (420, 150), {}),
            "ge": (EVALUA, None, (610, 220), DE_CADA_UNO),
            "modelo": ("OWCalibratedLearner", "Train the best", (770, 320), SIN_CALIBRAR),
            "nota": ("OWPredictions", None, (920, 420), {}),
        },
        enlaces=[("datos", "Data", "reparto", "Data"),
                 ("reparto", "Data Sample", "ar", "Data"),
                 ("reparto", "Data Sample", "ge", "Data"),
                 ("ar", "Recommendation", "ge", "Recommendation"),
                 ("ge", "Best Learner", "modelo", "Base Learner"),
                 ("reparto", "Data Sample", "modelo", "Data"),
                 ("modelo", "Model", "nota", "Predictors"),
                 ("reparto", "Remaining Data", "nota", "Data")],
        notas=[(40, 20, 310, 150, en_es(
                    "1. Open Green Evaluation: so far, all are predictions. Press “Measure” to "
                    "train the three recommended algorithms and measure them.",
                    "1. Abra Green Evaluation: de momento, todo son previsiones. Pulse «Medir» "
                    "para entrenar los tres algoritmos recomendados y medirlos.")),
               (690, 20, 300, 210, en_es(
                    "2. Below, the best one is trained and predicts the rows set apart, which had "
                    "no part in the choice. Open Predictions to see how it does. (Predictions needs "
                    "a trained model: Calibrated Learner makes it, without calibrating.)",
                    "2. Abajo se entrena el mejor y predice las filas apartadas, que no han "
                    "intervenido en la elección. Abra Predictions para ver cómo le va. "
                    "(Predictions necesita un modelo entrenado: lo hace Calibrated Learner, sin "
                    "calibrar.)")),
               (40, 420, 640, 115, en_es(
                    "Energy and CO₂ are estimates, not a meter reading: choose your computer and "
                    "your country in Green Evaluation. An accuracy measured on so few rows is "
                    "only a guide.",
                    "La energía y el CO₂ son estimaciones, no la lectura de un contador: elija su "
                    "ordenador y su país en Green Evaluation. El acierto con unas pocas filas es "
                    "solo orientativo."))],
        vacios=["Train the best", "Predictions"]),
    dict(
        fichero="4-own-model.ows",
        titulo="Green Computing 4: a recommendation model with your own data",
        descripcion="Knowledge Base measures new datasets, Recommendation Models learns from them, "
                    "and Algorithm Recommender uses the new model. / Knowledge Base mide conjuntos "
                    "nuevos, Recommendation Models aprende de ellos y Algorithm Recommender usa el "
                    "modelo nuevo.",
        nodos={
            "zoo": ("OWFile", "Your data (zoo)", (110, 210), datos_de_orange("zoo.tab")),
            "catalogo": ("OWDatasetCatalog", None, (110, 340), {}),
            "kb": ("OWKnowledgeBase", None, (330, 270), {}),
            "rm": ("OWRecommendationModels", None, (560, 210), {}),
            "otros": ("OWFile", "Other data", (560, 340), datos_de_orange("brown-selected.tab")),
            "ar": (RECOMIENDA, None, (800, 270), {}),
        },
        enlaces=[("zoo", "Data", "kb", "Data"),
                 ("catalogo", "Datasets", "kb", "Datasets"),
                 ("kb", "Knowledge Base", "rm", "Knowledge Base"),
                 ("rm", "Model", "ar", "Model"),
                 ("otros", "Data", "ar", "Data")],
        notas=[(60, 20, 830, 145, en_es(
                    "1. In Knowledge Base, press “Copy…” (the built-in base cannot be changed) and "
                    "then “Measure”, to try every algorithm.\n"
                    "2. In Recommendation Models, type a name and press “Train”.\n"
                    "3. Algorithm Recommender now recommends with your model.",
                    "1. En Knowledge Base, pulse «Copiar…» (la de fábrica no se puede "
                    "cambiar) y luego «Medir», para probar todos los algoritmos.\n"
                    "2. En Recommendation Models, escriba un nombre y pulse «Entrenar».\n"
                    "3. Algorithm Recommender ya recomienda con su modelo.")),
               (60, 430, 400, 145, en_es(
                    "For more datasets, open Dataset Catalog. The list it shows is already in the "
                    "built-in base: for others, choose OpenML, PMLB or UCI and press “Get the "
                    "list”. The network is not used until then.",
                    "Para añadir más, abra Dataset Catalog. La lista que enseña ya está en la "
                    "base de fábrica: para otros, elija OpenML, PMLB o UCI y pulse «Pedir la "
                    "lista». Hasta entonces no se usa la red.")),
               (500, 430, 390, 145, en_es(
                    "One dataset hardly changes the model: add dozens from your field. The verdict "
                    "may change by chance; with “Test it five times” it depends less on it.",
                    "Un conjunto apenas cambia el modelo: añada decenas de su campo. El veredicto "
                    "puede variar por azar; con «Probarlo cinco veces» depende menos de él."))],
        vacios=["Knowledge Base"]),
]


def main():
    imagenes = sys.argv[sys.argv.index("--imagenes") + 1] if "--imagenes" in sys.argv else None
    for ejemplo in EJEMPLOS:
        ruta = genera(ejemplo)
        print(os.path.basename(ruta), os.path.getsize(ruta), "bytes")
        if imagenes:
            esquema, _, segundos = abre(ruta)
            dibuja(esquema, os.path.join(imagenes, ejemplo["fichero"][:-4] + ".png"))
            print(f"  abierto en {segundos:.1f} s")
    termina()


if __name__ == "__main__":
    main()
