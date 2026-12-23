# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Soporte multi-idioma (inglés / español) del add-on, sin dependencias de Qt.

* ``tr(key)`` devuelve la traducción de una cadena escrita en inglés.
* El idioma activo se persiste en ``~/.config/orange_gualbe_green/settings.json``
  y lo comparten todos los widgets.
* ``LocalizedMessage`` / ``LocalizedError`` permiten que el núcleo produzca
  mensajes que los widgets muestran en el idioma activo.
"""
import json
import locale
import os

LANGUAGES = ("en", "es")
LANGUAGE_NAMES = {"en": "English", "es": "Español"}
_state = {"lang": None}


def config_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "orange_gualbe_green", "settings.json")


def _default_language():
    try:
        loc = locale.getlocale()[0] or os.environ.get("LANG", "")
    except Exception:  # pylint: disable=broad-except
        loc = os.environ.get("LANG", "")
    return "es" if str(loc).lower().startswith("es") else "en"


def get_language():
    if _state["lang"] is None:
        lang = None
        try:
            with open(config_path(), encoding="utf-8") as f:
                lang = json.load(f).get("language")
        except (OSError, ValueError):
            lang = None
        _state["lang"] = lang if lang in LANGUAGES else _default_language()
        write_help_pref(_state["lang"])
    return _state["lang"]


def help_pref_path():
    """Fichero JS, dentro de la ayuda generada, que fija el idioma que muestra
    la documentación abierta con F1 / "?" (el visor de Orange no conserva
    localStorage entre sesiones y no admite parametros en la URL)."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "_help", "html", "_static", "lang_pref.js")


def write_help_pref(lang):
    path = help_pref_path()
    try:
        if os.path.isdir(os.path.dirname(path)):
            with open(path, "w", encoding="utf-8") as f:
                f.write('window.ORANGE_GUALBE_GREEN_LANG = "%s";\n' % lang)
    except OSError:
        pass


def set_language(lang, persist=True):
    if lang not in LANGUAGES:
        raise ValueError(lang)
    _state["lang"] = lang
    write_help_pref(lang)
    if persist:
        try:
            os.makedirs(os.path.dirname(config_path()), exist_ok=True)
            with open(config_path(), "w", encoding="utf-8") as f:
                json.dump({"language": lang}, f)
        except OSError:
            pass


_missing = set()


def tr(key):
    """Traduce ``key`` (texto en inglés) al idioma activo."""
    if get_language() == "es":
        value = ES.get(key)
        if value is None:
            _missing.add(key)
            return key
        return value
    return key


def missing_keys():
    return sorted(_missing)


class LocalizedMessage:
    """Mensaje con clave en inglés y argumentos de formato."""

    def __init__(self, key, *fmt):
        self.key = key
        self.fmt = fmt

    def __str__(self):
        return self.key.format(*self.fmt)

    def text(self):
        return tr(self.key).format(*self.fmt)

    def __repr__(self):
        return "LocalizedMessage(%r, %r)" % (self.key, self.fmt)


class LocalizedError(Exception):
    def __init__(self, key, *fmt):
        super().__init__(key.format(*fmt) if fmt else key)
        self.message = LocalizedMessage(key, *fmt)

    def text(self):
        return self.message.text()


def msg_text(m):
    """Texto traducido de un LocalizedMessage, LocalizedError o str."""
    if isinstance(m, (LocalizedMessage, LocalizedError)):
        return m.text()
    return tr(str(m))


def all_texts(key):
    """La cadena en todos los idiomas (para reconocer textos guardados)."""
    return tuple(t for t in (key, ES.get(key)) if t)


def localized(value):
    """Texto en el idioma activo de un valor que puede ser un ``dict``
    ``{"en": ..., "es": ...}`` (textos de los algoritmos, que pueden venir de
    paquetes de terceros) o una cadena en inglés (se traduce con ``tr``)."""
    if value is None:
        return ""
    if isinstance(value, dict):
        lang = get_language()
        return value.get(lang) or value.get("en") or next(iter(value.values()), "")
    return tr(str(value))


# --------------------------------------------------------------------------
# Diccionario inglés -> español. Las claves son exactamente las cadenas usadas
# en el código (widgets y núcleo).
# --------------------------------------------------------------------------
ES = {
    "Cancelled.": "Cancelado.",
    # --- datos ------------------------------------------------------------------
    "The data needs exactly one target variable.":
        "Los datos necesitan una variable objetivo, y solo una.",
    "The data has no features.": "Los datos no tienen atributos.",
    "The data needs at least 10 rows with a known target.":
        "Los datos necesitan al menos 10 filas con el objetivo conocido.",
    "The target has a single value: there is nothing to learn.":
        "El objetivo tiene un solo valor: no hay nada que aprender.",
    # --- algoritmos -------------------------------------------------------------
    "Unknown algorithm: {}.": "Algoritmo desconocido: {}.",
    "The package {} is not installed.": "El paquete {} no está instalado.",
    "{} needs the package {}, which is not installed.":
        "{} necesita el paquete {}, que no está instalado.",
    "More than {} rows.": "Más de {} filas.",
    "More than {} encoded columns.": "Más de {} columnas codificadas.",
    "More than {} classes.": "Más de {} clases.",
    "The data does not fit in memory once encoded.":
        "Los datos, una vez codificados, no caben en la memoria.",
    # --- bases de conocimiento --------------------------------------------------
    "The file {} already exists.": "El archivo {} ya existe.",
    "The file {} does not exist.": "El archivo {} no existe.",
    "The file is larger than {} MB.": "El archivo ocupa más de {} MB.",
    "This file is not a knowledge base.": "Este archivo no es una base de conocimiento.",
    "This knowledge base needs a newer version of the add-on.":
        "Esta base de conocimiento necesita una versión más nueva del add-on.",
    "The knowledge base is incomplete.": "La base de conocimiento está incompleta.",
    "The knowledge base is damaged.": "La base de conocimiento está dañada.",
    "The knowledge base has unexpected contents: {}.":
        "La base de conocimiento tiene un contenido inesperado: {}.",
    "The knowledge base has values that are not valid.":
        "La base de conocimiento tiene valores no válidos.",
    "The knowledge bases have no results for this task.":
        "Las bases de conocimiento no tienen resultados para esta tarea.",
    # --- modelos ----------------------------------------------------------------
    "At least {} datasets with results are needed; there are {}.":
        "Hacen falta al menos {} conjuntos con resultados; hay {}.",
    "At least {} different families are needed; there are {}.":
        "Hacen falta al menos {} familias distintas; hay {}.",
    "At least two algorithms are needed.": "Hacen falta al menos dos algoritmos.",
    "The model has no results for the metric {}.":
        "El modelo no tiene resultados para la métrica {}.",
    "The model has no recommendations for this task.":
        "El modelo no tiene recomendaciones para esta tarea.",
    "This file is not a recommendation model.": "Este archivo no es un modelo de recomendación.",
    "The model file is damaged.": "El archivo del modelo está dañado.",
    "The model file is too large.": "El archivo del modelo es demasiado grande.",
    "This model needs a newer version of the add-on.":
        "Este modelo necesita una versión más nueva del add-on.",
    "This model was trained with other meta-features: train it again.":
        "Este modelo se entrenó con otras meta-características: vuelva a entrenarlo.",
    "Invalid name: {}.": "Nombre no válido: {}.",
    "The built-in knowledge base cannot be changed.":
        "La base de conocimiento de fábrica no se puede modificar.",
    "The built-in model cannot be changed.": "El modelo de fábrica no se puede modificar.",
    "The active version cannot be deleted: activate another one first.":
        "La versión activa no se puede borrar: active antes otra.",
    "The model {} cannot be read.": "El modelo {} no se puede leer.",
    "Version {} of the model {} does not exist.": "La versión {} del modelo {} no existe.",
    # --- fuentes ----------------------------------------------------------------
    "The address {} is not allowed.": "La dirección {} no está permitida.",
    "Too many redirects.": "Demasiadas redirecciones.",
    "The server answered with error {}.": "El servidor ha respondido con el error {}.",
    "No connection with {}.": "No hay conexión con {}.",
    "The connection was lost.": "Se ha perdido la conexión.",
    "The server sent an answer that cannot be read.":
        "El servidor ha enviado una respuesta que no se puede leer.",
    "The downloaded file does not match its checksum.":
        "El archivo descargado no coincide con su huella.",
    "The source gives no address for this dataset.":
        "La fuente no da ninguna dirección para este conjunto.",
    "The dataset does not say which column is the target.":
        "El conjunto no dice qué columna es el objetivo.",
    "The folder {} cannot be read.": "La carpeta {} no se puede leer.",
    # --- lectura ----------------------------------------------------------------
    "The file is damaged.": "El archivo está dañado.",
    "The file takes more than {} MB once decompressed.":
        "El archivo ocupa más de {} MB una vez descomprimido.",
    "This is not an ARFF file.": "Este archivo no es ARFF.",
    "The ARFF header cannot be read: {}.": "La cabecera ARFF no se puede leer: {}.",
    "The file cannot be read: {}.": "El archivo no se puede leer: {}.",
    "The data is too large: more than {} cells.":
        "Los datos son demasiado grandes: más de {} celdas.",
    "The target column {} is not in the file.": "La columna objetivo {} no está en el archivo.",
    "The target column {} is text.": "La columna objetivo {} es texto.",
    "The target has too many different values to be a class.":
        "El objetivo tiene demasiados valores distintos para ser una clase.",
    "The file has no features that can be used.":
        "El archivo no tiene atributos que se puedan usar.",
    "The task of the dataset is unknown.": "No se sabe cuál es la tarea del conjunto.",
    "This has not been downloaded yet.": "Esto aún no se ha descargado.",
    # --- nombres de algoritmos ----------------------------------------------------
    "Majority": "Clase mayoritaria",
    "Mean": "Media",
    "Logistic Regression": "Regresión logística",
    "Linear Discriminant Analysis": "Análisis discriminante lineal",
    "Tree": "Árbol",
    "Random Forest": "Random Forest",
    "Extra Trees": "Extra Trees",
    "Histogram Gradient Boosting": "Histogram Gradient Boosting",
    "Neural Network": "Red neuronal",
    "Ridge Regression": "Regresión Ridge",
    "Naive Bayes": "Naive Bayes",
    "Elastic Net": "Elastic Net",
    "SVM (RBF)": "SVM (RBF)",
    "kNN": "kNN",
    "XGBoost": "XGBoost",
    "CatBoost": "CatBoost",
    # --- comunes de los widgets ---------------------------------------------------
    "Language": "Idioma",
    "Saved options not recognised, set to their default value: {}":
        "Opciones guardadas que no se reconocen; vuelven a su valor por defecto: {}",
    "Classification": "Clasificación",
    "Regression": "Regresión",
    "Measured": "Medido",
    "Predicted": "Previsto",
    "Not tried (limits)": "Sin probar (límites)",
    "Too slow": "Demasiado lento",
    "Out of memory": "Sin memoria",
    "Error": "Error",
    "The process died": "El proceso murió",
    "There is no recommendation model.": "No hay ningún modelo de recomendación.",
    "Built-in model": "Modelo de fábrica",
    "Built-in base": "Base de fábrica",
    "Yes": "Sí",
    "Datasets: {}": "Conjuntos: {}",
    "Dataset": "Conjunto",
    "Datasets": "Conjuntos",
    "Task": "Tarea",
    "Model": "Modelo",
    "Models": "Modelos",
    "Algorithm": "Algoritmo",
    "Algorithms": "Algoritmos",
    "Family": "Familia",
    "Time": "Tiempo",
    "Rows": "Filas",
    "Features": "Atributos",
    "Classes": "Clases",
    "Licence": "Licencia",
    "Name": "Nombre",
    "Name:": "Nombre:",
    "Source": "Fuente",
    "Accuracy": "Acierto",
    "Stop": "Parar",
    "Measure": "Medir",
    "Rows, at most:": "Filas, como mucho:",
    "CPU limit per algorithm:": "Límite de CPU por algoritmo:",
    "{} rows and {} features": "{} filas y {} atributos",
    "Describing the data…": "Describiendo los datos…",
    "Other programs are using the computer: waiting.":
        "Otros programas están usando el ordenador: esperando.",
    "Added to the base. Datasets: {}. Results: {}.":
        "Añadido a la base. Conjuntos: {}. Resultados: {}.",
    "This model has not been validated: there is no evidence of how good its recommendations "
    "are.": "Este modelo no se ha validado: no hay pruebas de lo buenas que son sus "
            "recomendaciones.",
    "Tested on {} datasets it had not seen. Average loss against the best algorithm of each "
    "dataset ({}): {} for the first recommended and <b>{} for the best of the three</b>.":
        "Probado con {} conjuntos que no había visto. Pérdida media frente al mejor algoritmo "
        "de cada conjunto ({}): {} con el primero recomendado y <b>{} con el mejor de los "
        "tres</b>.",
    "Always using {} would lose {}, and always the same three, {}.":
        "Usar siempre {} perdería {}, y siempre los mismos tres, {}.",
    "The improvement is clear, both for the first one alone and for the three together.":
        "La mejora está clara, tanto con el primero solo como con los tres juntos.",
    "The improvement is only clear for the first one.":
        "La mejora solo está clara con el primero.",
    "The improvement is clear for the three together; for the first one alone, only likely.":
        "La mejora está clara con los tres juntos; con el primero solo, es únicamente probable.",
    "The first one alone is likely to improve on that; for the three together there is no "
    "proven difference.":
        "El primero solo probablemente lo mejora; con los tres juntos no hay una diferencia "
        "demostrada.",
    "The improvement is only clear for the three together.":
        "La mejora solo está clara con los tres juntos.",
    "<b>This model is worse than that: do not rely on it.</b>":
        "<b>Este modelo es peor que eso: no conviene fiarse de él.</b>",
    "There is no proven difference.": "No hay una diferencia demostrada.",
    # --- Algorithm Recommender ----------------------------------------------------
    "<b>Try these three and keep the best.</b> They complement each other: when one does badly, "
    "another tends to do well.":
        "<b>Pruebe estos tres y quédese con el mejor.</b> Se complementan: cuando uno va mal, "
        "otro suele ir bien.",
    "None.": "Ninguno.",
    "CPU time of one training": "Tiempo de CPU de un entrenamiento",
    "CPU time of one training on this computer.":
        "Tiempo de CPU de un entrenamiento en este ordenador.",
    "Bottom left is better. Dashed line: no other is both faster and more accurate":
        "Mejor cuanto más abajo y a la izquierda. Línea discontinua: ningún otro es a la vez "
        "más rápido y más certero",
    "Ranking": "Clasificación de algoritmos",
    "Accuracy and time": "Acierto y tiempo",
    "Similar datasets": "Conjuntos parecidos",
    "Similar dataset": "Conjunto parecido",
    "Only the first three are sent.": "Solo se envían los tres primeros.",
    "Connect some data with a target to get a recommendation.":
        "Conecte unos datos con objetivo para obtener una recomendación.",
    "Those figures are for the main measure and accuracy only.":
        "Esas cifras son para la medida principal y atendiendo solo al acierto.",
    "Expected loss of {}: {}. In 8 out of 10 similar datasets, between {} and {}.":
        "Pérdida esperada de {}: {}. En 8 de cada 10 conjuntos parecidos, entre {} y {}.",
    "Left out:": "Descartados:",
    "Expected loss": "Pérdida esperada",
    "Expected loss ({})": "Pérdida esperada ({})",
    "Expected loss: {}": "Pérdida esperada: {}",
    "Training: {} · Risk: {}": "Entrenamiento: {} · Riesgo: {}",
    "Weight of time": "Peso del tiempo",
    "The three recommended": "Los tres recomendados",
    "Those chosen in the ranking": "Los elegidos en la tabla",
    "Measure of accuracy:": "Medida del acierto:",
    "Goal": "Objetivo",
    "Saving time": "Ahorro de tiempo",
    "Learners to send": "Algoritmos que se envían",
    "What to expect": "Qué se puede esperar",
    "This dataset is unlike any the model knows: take the recommendation with caution.":
        "Este conjunto no se parece a ninguno de los que conoce el modelo: tome la "
        "recomendación con cautela.",
    "Risk of failure": "Riesgo de fallo",
    "Evidence": "Respaldo",
    "Weight": "Peso",
    "Its best algorithm": "Su mejor algoritmo",
    "★: one of the three.": "★: uno de los tres.",
    "How much worse than the best algorithm for this dataset. The band holds the loss in 8 out "
    "of 10 similar datasets.":
        "Cuánto peor que el mejor algoritmo para este conjunto. La banda abarca la pérdida en 8 "
        "de cada 10 conjuntos parecidos.",
    "It takes too long, runs out of memory or gives an error.":
        "Tarda demasiado, se queda sin memoria o da un error.",
    "How many similar datasets support the estimate.":
        "Cuántos conjuntos parecidos respaldan la estimación.",
    "How much it counts in this recommendation.": "Cuánto cuenta en esta recomendación.",
    # --- Dataset Catalog ----------------------------------------------------------
    "Reading the list…": "Leyendo la lista…",
    "Opening {}…": "Abriendo {}…",
    "Downloading {} ({} of {})": "Descargando {} ({} de {})",
    "Get the list": "Pedir la lista",
    "Update the list": "Actualizar la lista",
    "Get the rest": "Pedir las que faltan",
    "Waiting for {} to answer. If it is busy, it can take a minute.":
        "Esperando a que conteste {}. Si está saturado, puede tardar un minuto.",
    "reading the list: {} of {}…": "leyendo la lista: {} de {}…",
    "{} missing": "faltan {}",
    "{} stopped answering: {} datasets are missing. Press “Get the rest” later to ask only for "
    "those.":
        "{} ha dejado de contestar: faltan {} conjuntos. Pulse «Pedir las que faltan» más tarde "
        "para pedir solo esos.",
    "Press “Get the list” to ask the source for its datasets.":
        "Pulse «Pedir la lista» para preguntar a la fuente por sus conjuntos.",
    "Choose datasets in the table (Ctrl or Shift for several).":
        "Elija conjuntos en la tabla (Ctrl o Mayús para varios).",
    "Choose a dataset to see its details.": "Elija un conjunto para ver sus detalles.",
    "Choose folder…": "Elegir carpeta…",
    "Chosen": "Elegidos",
    "{} of {} datasets": "{} de {} conjuntos",
    "Chosen: {}. Already here: {}.": "Elegidos: {}. Ya descargados: {}.",
    "Chosen but hidden by the filter: {}.": "Elegidos que el filtro esconde: {}.",
    "Open its page": "Abrir su página",
    "The source gives no description.": "La fuente no da ninguna descripción.",
    "Recommended (reviewed one by one)": "Recomendados (revisados uno a uno)",
    "A folder of this computer": "Una carpeta de este ordenador",
    "Filter": "Filtro",
    "Words in the name": "Palabras del nombre",
    "Task:": "Tarea:",
    "Any": "Cualquiera",
    "Collection:": "Colección:",
    "Only with an open licence": "Solo con licencia abierta",
    "Only one of each family": "Solo uno de cada familia",
    "Versions and samples of the same data teach a model the same thing.":
        "Las versiones y muestras de los mismos datos le enseñan lo mismo a un modelo.",
    "Largest download:": "Descarga máxima:",
    "Download": "Descargar",
    "Choose none": "No elegir ninguno",
    "Choose all shown": "Elegir todos los que se ven",
    "The datasets of the built-in knowledge base, reviewed one by one. Seeing this list does "
    "not use the network.":
        "Los conjuntos de la base de conocimiento de fábrica, revisados uno a uno. Ver esta "
        "lista no usa la red.",
    "Thousands of datasets of all kinds: look at each one before using it.":
        "Miles de conjuntos de todo tipo: conviene mirar cada uno antes de usarlo.",
    "Datasets prepared to compare algorithms.": "Conjuntos preparados para comparar algoritmos.",
    "The classic repository. Only those served as a single table.":
        "El repositorio clásico. Solo los que se sirven como una única tabla.",
    "CSV, TSV, TAB, ARFF and XLSX. If the file does not say which column is the target, it is "
    "the last one.":
        "CSV, TSV, TAB, ARFF y XLSX. Si el archivo no dice qué columna es el objetivo, es la "
        "última.",
    "Rows, at least:": "Filas, al menos:",
    "Features, at most:": "Atributos, como mucho:",
    "Open licence": "Licencia abierta",
    "Licence with restrictions": "Licencia con restricciones",
    "Licence not clear: read its page": "Licencia poco clara: lea su página",
    "Missing": "Ausentes",
    "Here": "Aquí",
    "Green: open. Orange: read its page. Red: it has restrictions.":
        "Verde: abierta. Naranja: lea su página. Rojo: tiene restricciones.",
    "Already downloaded.": "Ya descargado.",
    "Not downloaded: {}": "No se han descargado: {}",
    # --- Knowledge Base -----------------------------------------------------------
    "Knowledge base": "Base de conocimiento",
    "Family:": "Familia:",
    "1 of 2: times, with the computer quiet": "1 de 2: tiempos, con el ordenador tranquilo",
    "2 of 2: accuracy": "2 de 2: acierto",
    "Connect the Dataset Catalog, or tables with a target.":
        "Conecte Dataset Catalog, o tablas con un objetivo.",
    "Diversity": "Diversidad",
    "Base to add:": "Base que se añade:",
    "Stopped. What was measured is kept: “Measure” goes on from here.":
        "Parado. Lo medido se conserva: «Medir» sigue desde aquí.",
    "Nothing to measure: it was all in the base.": "Nada que medir: ya estaba todo en la base.",
    "Datasets that share most of their columns, value by value. They must have the same family, "
    "or the tests of the models would be too optimistic.":
        "Conjuntos que comparten la mayoría de sus columnas, valor a valor. Deben tener la misma "
        "familia, o las pruebas de los modelos saldrían demasiado optimistas.",
    "There are no datasets that share most of their columns.":
        "No hay conjuntos que compartan la mayoría de sus columnas.",
    "{} (copy)": "{} (copia)",
    "Import a file…": "Importar un archivo…",
    "Export to a file…": "Exportar a un archivo…",
    "Delete the base “{}” (datasets: {})? This cannot be undone.":
        "¿Borrar la base «{}» (conjuntos: {})? No se puede deshacer.",
    "Change family…": "Cambiar de familia…",
    "Results: {}": "Resultados: {}",
    "Connected datasets: {}": "Conjuntos conectados: {}",
    " (already in the base: {})": " (ya en la base: {})",
    "The built-in base cannot be changed: create a new one or a copy.":
        "La base de fábrica no se puede modificar: cree una nueva o una copia.",
    "CPU hours of experiments: {}": "Horas de CPU de experimentos: {}",
    "Add another base to this one…": "Añadir otra base a esta…",
    "Remove the chosen datasets ({}) and their results from the base? This cannot be undone.":
        "¿Quitar de la base los conjuntos elegidos ({}) y sus resultados? No se puede deshacer.",
    "Finished in {}. New results: {}.": "Terminado en {}. Resultados nuevos: {}.",
    "Doubtful times (the computer was busy): {}":
        "Tiempos dudosos (el ordenador estaba ocupado): {}",
    "Automatic ({})": "Automático ({})",
    "No: give them the same one": "No: póngales la misma",
    "{} (families: {})": "{} (familias: {})",
    "New…": "Nueva…",
    "Copy…": "Copiar…",
    "More": "Más",
    "Measure the connected datasets": "Medir los conjuntos conectados",
    "For the whole cross-validation of an algorithm on a dataset.":
        "Para toda la validación cruzada de un algoritmo en un conjunto.",
    "Larger datasets are sampled. Results with another value of this limit are kept apart: they "
    "cannot be compared.":
        "De los conjuntos mayores se toma una muestra. Los resultados con otro valor de este "
        "límite se guardan aparte: no se pueden comparar.",
    "Processes at once:": "Procesos a la vez:",
    "Only to measure accuracy. Times are always measured with few processes, so that they do "
    "not slow each other down.":
        "Solo para medir el acierto. Los tiempos se miden siempre con pocos procesos, para que "
        "no se frenen unos a otros.",
    "Try again what failed": "Volver a probar lo que falló",
    "Datasets about the same thing must share a family: they are never used to test a model "
    "trained with the others.":
        "Los conjuntos sobre lo mismo deben compartir familia: así nunca se prueba con uno un "
        "modelo entrenado con los demás.",
    "Remove from the base…": "Quitar de la base…",
    "Rename…": "Renombrar…",
    "Delete…": "Borrar…",
    "Results": "Resultados",
    "Best algorithm": "Mejor algoritmo",
    "Average loss": "Pérdida media",
    "Almost the best": "Casi el mejor",
    "Failures": "Fallos",
    "Looks like": "Se parece a",
    "Equal columns": "Columnas iguales",
    "Same family": "Misma familia",
    "Algorithms with a result, of all those of the task.":
        "Algoritmos con resultado, de todos los de la tarea.",
    "MCC in classification, R² in regression, of the best algorithm.":
        "MCC en clasificación y R² en regresión, del mejor algoritmo.",
    "How much worse than the best algorithm of each dataset.":
        "Cuánto peor que el mejor algoritmo de cada conjunto.",
    "Datasets in which it loses 0.01 or less.": "Conjuntos en los que pierde 0,01 o menos.",
    "Median CPU time of one training on the reference computer.":
        "Mediana del tiempo de CPU de un entrenamiento en el ordenador de referencia.",
    "Not measured: {}": "No se han medido: {}",
    "Near copies": "Casi copias",
    # --- Meta-Features ------------------------------------------------------------
    "The model does not use this one, so there is nothing to compare with.":
        "El modelo no usa esta, así que no hay con qué compararla.",
    "Similar datasets are close together": "Los conjuntos parecidos están cerca",
    "First component": "Primera componente",
    "Second component ({} of the variance in both)":
        "Segunda componente ({} de la varianza entre las dos)",
    "Meta-Features": "Meta-características",
    "Map of datasets": "Mapa de conjuntos",
    "This dataset: {}. The known ones: from {} to {}, with a median of {}.":
        "Este conjunto: {}. Los conocidos: de {} a {}, con una mediana de {}.",
    "No data.": "Sin datos.",
    "The model has no datasets of this task.": "El modelo no tiene conjuntos de esta tarea.",
    "Described in {}": "Descrito en {}",
    "Rows without target, left out: {}": "Filas sin objetivo, descartadas: {}",
    "Datasets of this task: {}": "Conjuntos de esta tarea: {}",
    "More unusual than {} of them": "Más raro que el {} de ellos",
    "Size": "Tamaño",
    "Structure": "Estructura",
    "Target": "Objetivo",
    "Relation with the target": "Relación con el objetivo",
    "Quick models": "Modelos rápidos",
    "Compared with": "Comparado con",
    "Options": "Opciones",
    "Include quick models": "Incluir modelos rápidos",
    "Also trains four very simple models on a small sample. It is the slowest part and the "
    "built-in model does not need it.":
        "Entrena además cuatro modelos muy simples con una muestra pequeña. Es lo más lento, y "
        "el modelo de fábrica no lo necesita.",
    "This dataset is unlike any the model knows.":
        "Este conjunto no se parece a ninguno de los que conoce el modelo.",
    "Group": "Grupo",
    "Meta-feature": "Meta-característica",
    "Value": "Valor",
    "Place among the known datasets": "Sitio entre los conjuntos conocidos",
    "Higher than": "Más alto que",
    "Wide band: 90 % of the datasets of the model. Dark band: the central half. Mark: this "
    "dataset, in red if it is out of range.":
        "Banda ancha: el 90 % de los conjuntos del modelo. Banda oscura: la mitad central. "
        "Marca: este conjunto, en rojo si se sale de lo conocido.",
    "Share of the datasets of the model with a lower value.":
        "Parte de los conjuntos del modelo con un valor menor.",
    # --- Recommendation Models ----------------------------------------------------
    "Recommendation model": "Modelo de recomendación",
    "Training and testing the model…": "Entrenando y probando el modelo…",
    "A new model": "Un modelo nuevo",
    "New version of “{}”": "Versión nueva de «{}»",
    "Notes on this version:": "Notas sobre esta versión:",
    "Each model was tested with the datasets of its own bases: two of them can only be compared "
    "if they come from the same bases. Compare each one with its grey bar.":
        "Cada modelo se ha probado con los conjuntos de sus propias bases: dos solo se pueden "
        "comparar si salen de las mismas. Compare cada uno con su barra gris.",
    "The connected ones.": "Las conectadas.",
    "Tick at least one, or connect Knowledge Base. Several are joined.":
        "Marque al menos una, o conecte Knowledge Base. Si son varias, se unen.",
    "First recommended": "El primero recomendado",
    "Best of the three": "El mejor de los tres",
    "Always {}": "Siempre {}",
    "Always the same three": "Siempre los mismos tres",
    "One at random": "Uno al azar",
    "average loss (less is better)": "pérdida media (menos es mejor)",
    "Nothing to show about this task.": "Nada que enseñar de esta tarea.",
    "Choose a model to see how it does.": "Elija un modelo para ver cómo lo hace.",
    "Trying the three takes {} less time than trying them all.":
        "Probar los tres lleva un {} menos de tiempo que probarlos todos.",
    "Trained with: {}": "Entrenado con: {}",
    "Better than always the same": "Mejor que siempre lo mismo",
    "No proven difference": "Sin diferencia demostrada",
    "Worse: do not use it": "Peor: no lo use",
    "Not validated": "Sin validar",
    "Train with these knowledge bases": "Entrenar con estas bases",
    "Save as": "Guardar como",
    "Name of the model": "Nombre del modelo",
    "Notes (optional)": "Notas (opcional)",
    "Test it five times": "Probarlo cinco veces",
    "Repeats the test with other partitions of the datasets: the figures depend less on chance, "
    "but it takes five times longer.":
        "Repite la prueba con otros repartos de los conjuntos: las cifras dependen menos del "
        "azar, pero tarda cinco veces más.",
    "Train": "Entrenar",
    "Use this one": "Usar este",
    "Notes…": "Notas…",
    "Notes": "Notas",
    "Export…": "Exportar…",
    "Import…": "Importar…",
    "Delete version {} of “{}”? This cannot be undone.":
        "¿Borrar la versión {} de «{}»? No se puede deshacer.",
    "Too few datasets to learn about {}.": "Demasiado pocos conjuntos para aprender de {}.",
    "In use": "En uso",
    "Version": "Versión",
    "Date": "Fecha",
    "Class.": "Clasif.",
    "Regr.": "Regr.",
    "Classification datasets it learned from.":
        "Conjuntos de clasificación con los que ha aprendido.",
    "Regression datasets it learned from.": "Conjuntos de regresión con los que ha aprendido.",
    "Loss (class.)": "Pérdida (clasif.)",
    "Loss (regr.)": "Pérdida (regr.)",
    "Verdict": "Veredicto",
    "The one the other widgets use if no other is connected to them.":
        "El que usan los demás widgets si no se les conecta otro.",
    "Of the best of the three recommended, in datasets it had not seen. Less is better.":
        "Del mejor de los tres recomendados, en conjuntos que no había visto. Menos es mejor.",
    "Against always using the same algorithms.": "Frente a usar siempre los mismos algoritmos.",
    # --- Green Evaluation ---------------------------------------------------------
    "Connect some data with a target.": "Conecte unos datos con objetivo.",
    "Nothing has been trained yet: these are predictions. Press “Measure” to train and measure.":
        "Aún no se ha entrenado nada: esto son previsiones. Pulse «Medir» para entrenar y medir.",
    "Energy of evaluating each algorithm. Solid: measured. Soft: predicted. Green: recommended":
        "Energía de evaluar cada algoritmo. Color pleno: medido. Suave: previsto. Verde: "
        "recomendado",
    "Create one in Knowledge Base": "Cree una en Knowledge Base",
    "Energy": "Energía",
    "<b>None of the algorithms could be measured.</b>":
        "<b>No se ha podido medir ningún algoritmo.</b>",
    "<b>The best: {}</b> ({}: {}).": "<b>El mejor: {}</b> ({}: {}).",
    "Evaluating what was chosen takes <b>{}</b> ({} of CO₂).":
        "Evaluar lo elegido gasta <b>{}</b> ({} de CO₂).",
    "Trying them all would take about {}: <b>{} saved</b>.":
        "Probarlos todos gastaría unos {}: <b>{} de ahorro</b>.",
    "Algorithms without an estimate: {}.": "Algoritmos sin estimación: {}.",
    "With only the three recommended: {} less accuracy and <b>{} less energy</b>.":
        "Solo con los tres recomendados: {} menos de acierto y <b>{} menos de energía</b>.",
    "With only the three recommended: the same accuracy and <b>{} less energy</b>.":
        "Solo con los tres recomendados: el mismo acierto y <b>{} menos de energía</b>.",
    "Choose algorithms in the table.": "Elija algoritmos en la tabla.",
    "About {} of CPU, in {} trainings of each one":
        "Unos {} de CPU, en {} entrenamientos de cada uno",
    "Estimates, not a meter reading. Formula: {}. Electricity: Ember, {}.":
        "Son estimaciones, no la lectura de un contador. Fórmula: {}. Electricidad: Ember, {}.",
    "Algorithms to train": "Algoritmos que se entrenan",
    "Those chosen in the table": "Los elegidos en la tabla",
    "All, to compare": "Todos, para comparar",
    "Energy and CO₂": "Energía y CO₂",
    "Computer:": "Ordenador:",
    "Power of a busy core:": "Potencia de un núcleo:",
    "Electricity of:": "Electricidad de:",
    "CO₂ per kWh:": "CO₂ por kWh:",
    "Overhead (PUE):": "Sobrecoste (PUE):",
    "Energy of the building for each unit the computer uses: 1 at home, around 1.5 in a data "
    "centre.":
        "Energía del edificio por cada unidad que usa el ordenador: 1 en casa, alrededor de 1,5 "
        "en un centro de datos.",
    "Another value": "Otro valor",
    "Add the result to a base": "Añadir el resultado a una base",
    "Add": "Añadir",
    "Other programs were using the computer: the times may be too long.":
        "Otros programas estaban usando el ordenador: puede que los tiempos salgan largos.",
    "The recommendation is for other data: it is ignored.":
        "La recomendación es para otros datos: no se tiene en cuenta.",
    "State": "Estado",
    "CPU time": "Tiempo de CPU",
    "Memory": "Memoria",
    "CO₂": "CO₂",
    "★: one of the three recommended.": "★: uno de los tres recomendados.",
    "The main measure of the task, in cross-validation.":
        "La medida principal de la tarea, en validación cruzada.",
    "Of the whole cross-validation.": "De toda la validación cruzada.",
    "CPU time the model expected, before training.":
        "Tiempo de CPU que esperaba el modelo, antes de entrenar.",
    "≈: with the predicted time.": "≈: con el tiempo previsto.",
}
