# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Manual de usuario de orange_gualbe_green, en Word (y en PDF con LibreOffice).

    generar_manual.py CARPETA_DE_CAPTURAS CARPETA_DE_SALIDA

Las capturas salen de ejercicios.py y flujos.py; generar.sh lo encadena todo, con la versión web.
Se genera dos veces: la segunda, con los números de página del índice, que se buscan en el PDF de
la primera. Necesita python-docx, pypdf y Pillow.
"""
import json
import os
import subprocess
import sys
import tempfile
import tomllib

import ejercicios_texto
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from maquetacion import GRIS, SUAVE, VERDE_HEX, Manual

NOMBRE = "Manual_usuario_orange_gualbe_green"
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pyproject.toml"),
          "rb") as _f:
    VERSION = tomllib.load(_f)["project"]["version"]
SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
WIDGETS = (
    ("recommender", "Algorithm Recommender", "Propone **tres algoritmos que se complementan** para "
     "sus datos, con su pérdida esperada, su tiempo y su riesgo. Sin entrenar nada."),
    ("greenevaluation", "Green Evaluation", "Los entrena y **mide** acierto, tiempo y memoria; "
     "estima la energía y el CO₂, y lo que se ahorra al no probarlos todos."),
    ("metafeatures", "Meta-Features", "**Describe** un conjunto con números y lo sitúa entre los "
     "que conoce el modelo: ¿es normal o es raro?"),
    ("datasetcatalog", "Dataset Catalog", "**Busca y descarga** conjuntos de OpenML, PMLB, UCI o "
     "una carpeta de su ordenador."),
    ("knowledgebase", "Knowledge Base", "Crea, amplía y examina las **bases de conocimiento**: lo "
     "que acertó y tardó cada algoritmo con cada conjunto."),
    ("recommendationmodels", "Recommendation Models", "**Entrena, prueba y versiona** los modelos "
     "de recomendación que aprenden de esas bases."))


def portada(m):
    for _ in range(3):
        m.doc.add_paragraph()
    p = m.doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, (icono, nombre, _) in enumerate(WIDGETS):
        if i:
            p.add_run("   ")
        m.dibujo(p, m._png("icono_" + icono), 1.7, "Icono de " + nombre)
    m.doc.add_paragraph()
    p = m.doc.add_paragraph(style="Title")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Green Computing para Orange")
    m.p("Manual de usuario del add-on **orange_gualbe_green**", True, 15, GRIS, 4)
    m.p("Guía práctica y visual, con ejercicios paso a paso", True, 12.5, GRIS, 30)
    t = m._tabla(1, [13], (160, 240))
    c = t.rows[0].cells[0]
    m._celda(c, SUAVE, SUAVE, VERDE_HEX)
    m.rico(c.paragraphs[0], "**Qué encontrará en este manual**")
    for tx in ("Cómo elegir algoritmo sin probarlos todos, y qué se puede esperar de ello.",
               "Los seis widgets, con cada control señalado y explicado.",
               "Cuatro workflows de ejemplo que ya vienen montados en Orange.",
               "Nueve ejercicios guiados, con las pantallas y las cifras que se obtienen.",
               "Cómo leer los resultados: pérdida, riesgo, veredicto, energía y CO₂.",
               "Qué hacer ante cada aviso, un glosario y el uso desde Python."):
        m.rico(c.add_paragraph(style="List Bullet"), tx).paragraph_format.space_after = Pt(2)
    m._cierra(t, [13])
    for _ in range(5):
        m.doc.add_paragraph()
    m.p("Versión %s del add-on · Diciembre de 2026" % VERSION, True, 10.5, GRIS, 2)
    m.p("Gualberto Asencio Cortés", True, 10.5, GRIS, 2)
    m.p("Licencia GPL-3.0-or-later · DOI 10.5281/zenodo.25567384", True, 9, GRIS)


def introduccion(m):
    m.h1("1. Qué hace este add-on")
    m.p("Ante unos datos nuevos, lo habitual es probar muchos algoritmos y quedarse con el mejor. "
        "Funciona, pero cuesta tiempo y electricidad, y la mayoría de esos entrenamientos no sirve "
        "para nada. **orange_gualbe_green** propone otra forma de trabajar: usa la experiencia "
        "acumulada con cientos de conjuntos de datos para decirle **qué tres algoritmos merece la "
        "pena probar con los suyos**, y mide lo que cuestan y lo que se ahorra.")
    m.h2("1.1. La idea en una imagen")
    m.figura("idea", "De los datos a la recomendación. La base de conocimiento guarda lo que acertó "
             "y tardó cada algoritmo con 387 conjuntos públicos.", borde=False)
    m.pasos("**Describe** sus datos con unos 30 números (las *meta-características*): cuántas filas hay, "
            "cuánto se parecen los atributos entre sí, si las clases están equilibradas…",
            "**Busca** los conjuntos conocidos en los que los algoritmos se comportan de forma "
            "parecida.",
            "**Estima** cuánto perdería cada algoritmo frente al mejor, cuánto tardaría y qué riesgo "
            "tiene de fallar, y **elige tres que se complementan**.")
    m.p("Todo eso lleva menos de un segundo y no entrena nada con sus datos. A esta técnica, aprender "
        "de la experiencia con otros problemas, se la llama *meta-aprendizaje*.")
    m.h2("1.2. Qué se puede esperar")
    m.p("El modelo de fábrica se ha examinado con conjuntos que no había visto. La *pérdida* es "
        "cuánto peor es lo elegido que el mejor algoritmo de cada conjunto: 0 sería acertar "
        "siempre.", junto=True)
    m.tabla(["Pérdida media", "Clasificación (MCC, 262 conjuntos)", "Regresión (R², 125 conjuntos)"],
            [["Un algoritmo al azar", "0,092", "0,096"],
             ["Siempre el mismo algoritmo", "0,036 (XGBoost)", "0,024 (CatBoost)"],
             ["El primero recomendado", "0,030", "0,023"],
             ["El mejor de siempre los mismos tres", "0,014", "0,009"],
             ["**El mejor de los tres recomendados**", "**0,011**", "**0,008**"]], [6.6, 5.2, 4.8])
    m.lista("**Use los tres, no solo el primero.** El mejor de los tres pierde alrededor de un tercio "
            "de lo que pierde el primero solo, y probarlos lleva cerca de la mitad de tiempo que probar todos los "
            "algoritmos (un 52 % menos en clasificación y un 57 % menos en regresión).",
            "**En clasificación**, los tres mejoran a usar siempre los mismos tres por un margen "
            "pequeño, pero claro. Que el primero solo mejore a usar siempre XGBoost es únicamente "
            "probable.",
            "**En regresión** no hay una diferencia demostrada con usar siempre CatBoost, o siempre "
            "los mismos tres.")
    m.recuadro("atencion", "Son medias: con unos datos concretos puede ir mejor o peor. La "
               "recomendación dice por dónde empezar; no sustituye a comprobar el resultado con sus "
               "datos.")
    m.h2("1.3. Qué no hace")
    m.lista("**No ajusta los algoritmos.** Elige cuál usar, con parámetros fijos y razonables. "
            "Afinar los del ganador es un paso posterior.",
            "**No lee un contador de electricidad.** La energía y el CO₂ se estiman a partir del "
            "tiempo de CPU y la memoria (véase el apartado 5.5).",
            "**No envía sus datos a ninguna parte.** Solo *Dataset Catalog* y *Knowledge Base* usan "
            "la red, para traer conjuntos públicos y solo cuando usted lo pide.")
    m.h2("1.4. Por dónde empezar")
    m.tabla(["Si quiere…", "Vaya a…", "Necesitará"], [
        ["Probarlo cuanto antes", "Apartado 2.1 y ejercicio 1", "Unos 15 minutos"],
        ["Ver un workflow ya montado", "Apartado 2.5", "El add-on instalado"],
        ["Elegir algoritmo en su trabajo diario", "Ejercicios 1 a 5", "Una hora"],
        ["Ver un proyecto de principio a fin", "Ejercicio 9", "15 minutos, tras el 2"],
        ["Crear su propio modelo de recomendación", "Ejercicios 6 a 8", "Haber hecho el 1"],
        ["Saber qué hace un botón", "Capítulo 3", "Tener el widget delante"],
        ["Entender una cifra", "Capítulo 5 y glosario", "–"],
        ["Resolver un aviso o un problema", "Capítulo 6", "–"]], [6.6, 5.2, 4.8])


def primeros_pasos(m):
    m.h1("2. Instalación y primeros pasos")
    m.h2("2.1. Instalar el add-on")
    m.p("Necesita **Orange 3.32 o posterior** y nada más: el resto ya viene con Orange.")
    m.pasos("En Orange, abra el menú **Options → Add-ons…**",
            "Pulse **Add more…**, escriba `orange_gualbe_green` y acepte.",
            "Marque su casilla en la lista, pulse **OK** y espere a que termine.",
            "Reinicie Orange. En el panel de widgets aparece la categoría **Green Computing**, de "
            "color verde.")
    m.recuadro("consejo", "Si prefiere el terminal, use el Python de Orange, no el del sistema. En "
               "macOS: `/Applications/Orange.app/Contents/MacOS/python -m pip install "
               "orange_gualbe_green`. Para actualizar, añada `--upgrade`. Actualizar el add-on u "
               "Orange no borra sus bases ni sus modelos.")
    m.p("XGBoost y CatBoost solo se recomiendan si están instalados. La aplicación Orange los trae; "
        "si instaló Orange con `pip`, puede añadirlos con `pip install xgboost catboost`.")
    m.h2("2.2. Los seis widgets")
    m.con_icono([(m._png("icono_" + i), n, d) for i, n, d in WIDGETS])
    m.p("Hay dos formas de usarlos. **La del día a día** solo necesita los dos primeros. **La de "
        "quien quiere un modelo propio** añade los tres últimos:", junto=True)
    m.figura("wf_mapa", "Mapa de widgets. Arriba, elegir y medir algoritmos para sus datos. Abajo, "
             "crear un modelo de recomendación propio, que pasan a usar los de arriba.")
    m.h2("2.3. Idioma, ayuda y convenciones")
    m.lista("Los **nombres de los widgets y de las conexiones** están siempre en inglés, como en el "
            "resto de Orange, para que los workflows se puedan compartir. Todo lo demás se ve en "
            "español o en inglés.",
            "El **idioma** se cambia al momento con el selector que hay abajo a la derecha en "
            "cualquiera de los seis widgets, y vale para todos.",
            "**F1**, o el botón **?** de abajo a la izquierda, abre la ayuda del widget. **Este manual** se "
            "abre desde el menú **Help → Add-on User Manuals → Green Computing**.",
            "En las tablas, **pulse una cabecera** para ordenar y **deje el ratón encima** de ella "
            "para leer qué significa.")
    m.recuadro("nota", "En este manual, los textos entre comillas y en verde, como «Medir», son "
               "etiquetas de la pantalla. Los nombres de widgets y de conexiones (*Data*, "
               "*Learner*…) se escriben como aparecen en Orange. Los widgets propios de Orange se "
               "muestran en inglés.")
    m.h2("2.4. Cómo se conectan dos widgets")
    m.p("Arrastre desde el arco derecho de un widget hasta el arco izquierdo del otro. Si hay más de "
        "una conexión posible, Orange elige una; para cambiarla o añadir otras, haga **doble clic "
        "en la línea** y arrastre entre las casillas, como en la figura. Un clic en una línea ya "
        "dibujada la quita.", junto=True)
    m.figura("ej1_enlaces", "El cuadro de conexiones de Orange con las tres salidas de Algorithm "
             "Recommender unidas a la entrada Learner de Test and Score.", 10.5)
    m.h2("2.5. Workflows de ejemplo")
    m.p("Desde la versión 0.2.0, el add-on trae cuatro workflows ya montados, con datos que vienen con "
        "Orange y notas en inglés y en español que dicen qué mirar y qué pulsar.")
    m.pasos("Abra el menú **Help → Example Workflows**.",
            "Busque los que empiezan por **Green Computing**: los demás son de Orange o de otros "
            "add-ons.",
            "Elija uno y pulse **Open**.")
    m.figura("ejemplos", "Los cuatro ejemplos en el cuadro Example Workflows.", 11)
    m.tabla(["Ejemplo", "Qué enseña", "Qué hacer en él", "Para seguir"], [
        ["**1.** Three algorithms to try", "Los tres recomendados para unos datos de animales, y que "
         "no tienen por qué ser los tres primeros de la tabla.", "Solo mirar.", "Ejercicio 1"],
        ["**2.** Is this dataset like the known ones?", "Un conjunto corriente y otro raro para el "
         "modelo, descritos con los mismos números.", "Solo mirar.", "Ejercicio 5"],
        ["**3.** Measure accuracy, time, energy and CO₂", "Medir los tres y comprobar el mejor con "
         "filas apartadas.", "«Medir», en Green Evaluation.", "Ejercicios 2 y 9"],
        ["**4.** A recommendation model with your own data", "Ampliar la base de conocimiento, "
         "entrenar un modelo y recomendar con él.", "«Copiar…» y «Medir», en Knowledge Base; "
         "«Entrenar», en Recommendation Models.", "Ejercicios 6 a 8"]], [4.4, 5.6, 4.2, 2.4], 9)
    m.recuadro("nota", "Al abrirlos no se entrena, no se descarga ni se guarda nada: eso ocurre solo "
               "al pulsar los botones. «Medir» puede tardar uno o dos minutos. Orange abre una copia "
               "sin nombre: cámbiela sin miedo y, si quiere conservarla, guárdela con **File → Save "
               "As…**")


def widgets(m):
    m.h1("3. Los seis widgets, control a control")
    m.p("Cada apartado enseña el widget con sus controles numerados y dice para qué sirve cada uno. "
        "Si prefiere aprender haciendo, vaya directamente a los ejercicios del capítulo 4 y vuelva "
        "aquí cuando lo necesite.")

    m.h2("3.1. Algorithm Recommender")
    m.p("**¿Qué algoritmos merece la pena probar con estos datos?**")
    m.tabla(["Conexión", "Nombre", "Contenido"], [
        ["Entrada", "Data", "Una tabla con un objetivo (una variable de clase, y solo una)."],
        ["Entrada", "Model", "Opcional: un modelo de Recommendation Models. Sin él, usa el modelo "
         "en uso."],
        ["Salida", "First, Second y Third Learner", "Los tres algoritmos, para Test and Score y "
         "otros widgets que admitan un *Learner*."],
        ["Salida", "Recommendation", "La recomendación completa, para Green Evaluation."],
        ["Salida", "Ranking", "Una tabla con todos los algoritmos y sus estimaciones."]],
        [2.0, 5.0, 9.6], 9)
    m.figura("ej1_ar", "Algorithm Recommender con el conjunto heart_disease.", marcas=(
        "metric_combo", "slider", "caja:Algoritmos que se envían", "caja:Qué se puede esperar",
        "strip", "table", "tabs", "_lang_combo"))
    m.leyenda(
        ("«Medida del acierto»", "Qué significa acertar: MCC, exactitud equilibrada, AUC o exactitud "
         "en clasificación; R², RMSE o MAE en regresión."),
        ("«Acierto» – «Ahorro de tiempo»", "Cuánto cuenta el tiempo. Del todo a la izquierda, solo "
         "cuenta el acierto. El orden y los tres cambian al momento."),
        ("«Algoritmos que se envían»", "Los tres recomendados, o los que elija en la tabla (los tres "
         "primeros)."),
        ("«Qué se puede esperar»", "Qué modelo se está usando y cómo le fue con conjuntos que no "
         "había visto."),
        ("Tarjetas", "Los tres recomendados, con su pérdida esperada, su tiempo y su riesgo."),
        ("Tabla", "Todos los algoritmos, del más al menos aconsejable. La estrella marca los tres. "
         "La banda es el intervalo de la pérdida (apartado 5.2)."),
        ("Pestañas", "«Acierto y tiempo»: cada algoritmo según lo que cuesta y lo que pierde. "
         "«Conjuntos parecidos»: los que más han contado en la recomendación."),
        ("Idioma", "Español o inglés, para los seis widgets."))
    m.recuadro("consejo", "En el gráfico, lo mejor está abajo y a la izquierda. La línea discontinua "
               "une los algoritmos que ningún otro supera a la vez en rapidez y en acierto.")

    m.h2("3.2. Green Evaluation")
    m.p("**¿Qué cuestan de verdad los algoritmos, y qué se ahorra al no probarlos todos?**")
    m.tabla(["Conexión", "Nombre", "Contenido"], [
        ["Entrada", "Data", "Una tabla con un objetivo."],
        ["Entrada", "Recommendation", "Opcional: la de Algorithm Recommender. Sin ella, el widget "
         "pregunta al modelo en uso."],
        ["Salida", "Results Table", "Una fila por algoritmo, con lo medido y lo previsto."],
        ["Salida", "Best Learner", "El de mejor acierto de los medidos."]], [2.0, 5.0, 9.6], 9)
    m.figura("ej2_despues", "Green Evaluation después de medir los tres recomendados.", marcas=(
        "caja:Algoritmos que se entrenan", "boton:Medir", "caja:Energía y CO₂",
        "caja:Añadir el resultado a una base", "head", "table", "bars"))
    m.leyenda(
        ("«Algoritmos que se entrenan»", "Los tres recomendados, los elegidos en la tabla o todos. "
         "Debajo, el tiempo de CPU que se prevé, y dos límites: de CPU por algoritmo y de filas."),
        ("«Medir» y «Parar»", "Hasta pulsar «Medir» no se entrena nada: todo son previsiones (≈)."),
        ("«Energía y CO₂»", "Su ordenador y su país. Al cambiarlos se recalcula todo sin volver a "
         "entrenar."),
        ("«Añadir el resultado a una base»", "Guarda lo medido en una base suya, para que su próximo "
         "modelo aprenda de ello."),
        ("Resumen", "El mejor, lo que ha gastado y lo que habría gastado probarlos todos."),
        ("Tabla", "Medido o previsto: acierto, tiempo de CPU, tiempo previsto, memoria, energía y "
         "CO₂."),
        ("Gráfico", "La energía de cada algoritmo. Color pleno: medido. Suave: previsto. Verde: "
         "recomendado."))
    m.recuadro("nota", "Solo mide los algoritmos del add-on, porque solo para ellos hay una previsión "
               "con la que comparar. Para evaluar cualquier otro, use Test and Score.")

    m.h2("3.3. Meta-Features")
    m.p("**¿Cómo es este conjunto, comparado con otros?** Entradas: *Data* y, opcional, *Model*. "
        "Salida: *Meta-Features*, una tabla con una sola fila.", junto=True)
    m.figura("ej5_heart", "Meta-Features con heart_disease.", marcas=(
        "caja:Conjunto", "caja:Comparado con", "caja:Opciones", "table", "map"))
    m.leyenda(
        ("«Conjunto»", "Su tarea, su tamaño y lo que se ha tardado en describirlo."),
        ("«Comparado con»", "El modelo en uso y la rareza. «Más raro que el 0 % de ellos» quiere "
         "decir que es de lo más corriente; un porcentaje alto pide cautela."),
        ("«Incluir modelos rápidos»", "Añade el acierto de cuatro modelos muy sencillos. Es lo más "
         "lento, y el modelo de fábrica no lo necesita."),
        ("Tabla", "Las meta-características, por grupos (30 en clasificación). En la barra, la "
         "banda ancha abarca el 90 % de los conjuntos conocidos; la oscura, la mitad central; y la "
         "marca es el suyo, en rojo si se sale."),
        ("Mapa", "Cada punto es un conjunto conocido y la estrella, el suyo. Los parecidos suelen "
         "caer cerca, pero es solo una aproximación."))

    m.h2("3.4. Dataset Catalog")
    m.p("**¿Dónde encuentro conjuntos de datos?** Salidas: *Data*, el primero de los elegidos que ya "
        "esté en el ordenador, y *Datasets*, todos los elegidos, para Knowledge Base.", junto=True)
    m.figura("ej6_filtrado", "Dataset Catalog con un filtro puesto.", marcas=(
        "source_combo", "caja:Filtro", "caja:Elegidos", "all_button", "table", "map", "details"))
    m.leyenda(
        ("«Fuente»", "De dónde salen los conjuntos (tabla siguiente)."),
        ("«Filtro»", "Nombre, tarea, tamaño y licencia. «Solo uno de cada familia» esconde versiones "
         "y muestras de los mismos datos."),
        ("«Elegidos»", "Cuántos lleva, el tamaño máximo y los botones «Descargar», «Parar» y «No "
         "elegir ninguno»."),
        ("«Elegir todos los que se ven»", "Elige de una vez lo que deja el filtro."),
        ("Tabla", "Un conjunto por fila. Elija varios con Ctrl (Cmd en Mac) o Mayúsculas. Lo que el "
         "filtro esconde sigue elegido."),
        ("Mapa", "Filas y atributos de cada uno. Para una base conviene una elección variada."),
        ("Detalles", "Tarea, tamaño, licencia y enlace a la página del conjunto elegido. Una vez "
         "descargado, también su descripción, si la fuente la da."))
    m.tabla(["Fuente", "Qué ofrece", "¿Usa la red para la lista?"], [
        ["Recomendados", "Los 387 de la base de fábrica, revisados uno a uno.", "No"],
        ["OpenML", "Miles, de todo tipo y calidad. «Colección» deja los de comparativas conocidas.",
         "Sí, al pulsar «Pedir la lista»"],
        ["PMLB", "Conjuntos preparados para comparar algoritmos.",
         "Sí, al pulsar «Pedir la lista»"],
        ["UCI", "El repositorio clásico. Llegan poco a poco y se puede ir eligiendo.",
         "Sí, al pulsar «Pedir la lista»"],
        ["Una carpeta de este ordenador", "Archivos CSV, TSV, TAB, ARFF y XLSX. Si el archivo no lo "
         "dice, el objetivo es la última columna.", "No"]], [4.2, 8.2, 4.2], 9)
    m.recuadro("atencion", "Cada conjunto tiene su licencia, y respetarla corre de su cuenta. En la "
               "columna «Licencia», verde es abierta, naranja es que conviene leer su página y rojo, "
               "que tiene restricciones.")

    m.h2("3.5. Knowledge Base")
    m.p("**¿De qué aprende el add-on?** Entradas: *Datasets* (de Dataset Catalog) y *Data* (tablas "
        "con objetivo, tantas como quiera). Salidas: *Knowledge Base*, *Datasets Table* y *Results "
        "Table*.", junto=True)
    m.figura("ej7_medida", "Knowledge Base con una copia de la base de fábrica ampliada con tres "
             "tablas.", marcas=("base_combo", "caja:Medir los conjuntos conectados", "run_button",
                                "tabs", "family_button"))
    m.leyenda(
        ("«Base de conocimiento»", "La base que se ve. «Nueva…» empieza de cero y «Copiar…» parte de "
         "otra. En «Más» se renombra, une, importa, exporta y borra."),
        ("«Medir los conjuntos conectados»", "Cuántos hay, el límite de CPU por algoritmo, el máximo "
         "de filas y los procesos a la vez."),
        ("«Medir» y «Parar»", "Ejecuta todos los algoritmos con los conjuntos que aún no estén en la "
         "base. Parar no pierde nada: la próxima vez sigue desde ahí."),
        ("Pestañas", "«Conjuntos», «Algoritmos», «Diversidad» y «Casi copias»."),
        ("«Cambiar de familia…» y «Quitar de la base…»", "Para los conjuntos elegidos en la tabla. En "
         "la base de fábrica están apagados: no se puede modificar."))
    m.figura("kb_tab1", "Pestaña «Algoritmos» de la base de fábrica: pérdida media, cuántas veces es "
             "casi el mejor (pierde 0,01 o menos), tiempo y fallos. Ninguno gana siempre: por eso "
             "tiene sentido recomendar.", recorte=("tabs",), margen=4)
    m.recuadro("nota", "**Familias.** Los conjuntos sobre lo mismo (versiones, muestras, varios "
               "objetivos de los mismos datos) deben compartir familia. Al examinar un modelo se deja "
               "fuera la familia entera: si estuvieran separados, se le preguntaría por algo que ya "
               "ha visto y la nota saldría demasiado buena. Se asignan por el nombre; repáselas con "
               "la pestaña «Casi copias».")

    m.h2("3.6. Recommendation Models")
    m.p("**¿Qué modelo de recomendación uso, y es bueno?** Entrada: *Knowledge Base* (opcional, "
        "tantas como quiera). Salida: *Model*, el elegido en la tabla.", junto=True)
    m.figura("ej8_comparar", "Recommendation Models comparando el modelo de fábrica con uno propio.",
             marcas=("base_list", "caja:Guardar como", "train_button", "table",
                     "boton:Usar este", "splitter_abajo"))
    m.leyenda(
        ("«Entrenar con estas bases»", "Las conectadas o, si no hay ninguna, las que marque. Si son "
         "varias, se unen."),
        ("«Guardar como»", "Un modelo nuevo o una versión nueva de uno suyo. «Probarlo cinco veces» "
         "repite el examen: las cifras dependen menos del azar, pero tarda cinco veces más."),
        ("«Entrenar» y «Parar»", "Entrena, examina y guarda el modelo."),
        ("Tabla", "Todos los modelos y versiones, con su pérdida y su veredicto. La marca ✓ señala "
         "el que está en uso."),
        ("Botones", "«Usar este» (o un doble clic) lo pone en uso para los demás widgets. También se "
         "puede renombrar, anotar, exportar, importar y borrar."),
        ("Comparación", "Hasta cuatro modelos, cada uno junto a lo que se lograría sin modelo, en "
         "gris."))
    m.recuadro("consejo", "En los workflows que deban dar siempre el mismo resultado, conecte la "
               "salida *Model* a Algorithm Recommender: así no dependen del modelo que esté en uso "
               "ese día.")


def lectura(m):
    m.h1("5. Cómo leer los resultados")
    m.h2("5.1. Pérdida esperada")
    m.p("Es la diferencia entre el acierto del algoritmo y el del mejor algoritmo para ese conjunto. "
        "Si el mejor llega a un MCC de 0,68 y otro se queda en 0,63, ese otro pierde 0,05. **Cuanto "
        "menor, mejor**, y 0 es ser el mejor. No dice cuánto acertará, sino cuánto se deja por el "
        "camino.")
    m.tabla(["Pérdida", "Lectura práctica"], [
        ["Hasta 0,01", "Prácticamente el mejor: la diferencia suele perderse en el azar de la "
         "validación."],
        ["De 0,01 a 0,05", "Buena opción. Compensa si es más rápido o más fácil de explicar."],
        ["Más de 0,05", "Se deja acierto por el camino, salvo que aporte variedad al trío."]],
        [3.6, 13.0])
    m.h2("5.2. La banda y el respaldo")
    m.p("En cada fila, la marca es la estimación y la banda abarca la pérdida en **8 de cada 10 "
        "conjuntos parecidos**. «Respaldo» es cuántos conjuntos parecidos sostienen la estimación.",
        junto=True)
    m.figura("ej1_ar", "Bandas estrechas y anchas en la misma recomendación.",
             recorte=((616, 212, 1952, 644),), margen=0)
    m.lista("**Banda estrecha**: el algoritmo se porta parecido en todos los conjuntos así. Puede "
            "fiarse.",
            "**Banda ancha**: unas veces es de los mejores y otras de los peores. Es justo el tipo de "
            "algoritmo que conviene *probar*: cuesta poco y puede ganar.",
            "**Respaldo bajo** (10 o menos): hay pocos casos parecidos; tómelo como una pista.")
    m.h2("5.3. Por qué estos tres, y no los tres primeros")
    m.p("Los tres primeros de la tabla suelen parecerse y fallar a la vez. El add-on los elige uno "
        "tras otro: cada vez, el que más mejora **al mejor del grupo** en los conjuntos parecidos. "
        "Por eso puede aparecer un algoritmo sencillo que está abajo en la tabla. En el ejercicio 1, "
        "Naive Bayes es el décimo… y es el que gana.")
    m.h2("5.4. Riesgo y rareza")
    m.lista("«Riesgo de fallo»: que tarde demasiado, se quede sin memoria o dé un error. En los "
            "resultados, un fallo se anota como fallo, nunca como un acierto de 0.",
            "«Más raro que el … de ellos» (Meta-Features): qué parte de los conjuntos conocidos es "
            "más corriente que el suyo. A partir del 80 %, dé menos crédito a la tabla y más a lo que "
            "mida.",
            "Si no se parece a nada conocido, Algorithm Recommender lo avisa: «Este conjunto no se "
            "parece a ninguno de los que conoce el modelo: tome la recomendación con cautela.»")
    m.h2("5.5. Energía y CO₂")
    m.p("Son estimaciones con la fórmula de *Green Algorithms* (Lannelongue, Grealey e Inouye, 2021):",
        junto=True)
    m.codigo("kWh  = (horas de CPU × W por núcleo + horas × GB × 0,3725) × PUE / 1000\n"
             "g de CO₂ = kWh × gramos de CO₂ por kWh del país")
    m.p("**Un ejemplo con los números del ejercicio 2.** CatBoost gastó unos 4,7 segundos de CPU en "
        "un Mac con Apple silicon (6,5 W por núcleo): 4,7 / 3600 × 6,5 ≈ 0,0085 Wh, es decir, 8,5 "
        "mWh; la memoria apenas añade nada. En España (154 g/kWh) son 1,3 mg de CO₂.")
    m.recuadro("nota", "**¿Es mucho o poco?** Con 300 filas, poquísimo: 17 mWh mantienen encendida "
               "una bombilla led de 5 W unos 12 segundos. Lo que importa es la proporción. El mismo "
               "40 % de ahorro con millones de filas, con búsquedas de parámetros o repetido cada "
               "noche, ya son horas de cálculo.")
    m.lista("No se cuentan la pantalla, el ordenador en reposo ni su fabricación.",
            "«Sobrecoste (PUE)» es 1 en un ordenador personal. En un centro de datos, ponga el suyo: "
            "añade la refrigeración y el resto del edificio.",
            "La cifra es la de la validación cruzada completa: entrenar 5, 10 o 15 veces, según el "
            "número de filas.")
    m.h2("5.6. El veredicto de un modelo")
    m.tabla(["Veredicto", "Qué significa", "Qué hacer"], [
        ["«Mejor que siempre lo mismo»", "Mejora a usar siempre los mismos algoritmos, y por un "
         "margen que no se explica por el azar.", "Úselo."],
        ["«Sin diferencia demostrada»", "Puede ser algo mejor o algo peor: no hay pruebas "
         "suficientes.", "Puede usarlo. Para mejorarlo, amplíe la base con conjuntos variados."],
        ["«Peor: no lo use»", "Va peor que usar siempre lo mismo.", "Vuelva a otro modelo; quizá la "
         "base es pequeña."],
        ["«Sin validar»", "No se ha podido examinar.", "No se fíe de él."]], [4.6, 7.0, 5.0], 9)


def problemas(m):
    m.h1("6. Mensajes y problemas frecuentes")
    m.h2("6.1. Mensajes de los widgets")
    m.tabla(["Mensaje", "Causa y solución"], [
        ["«Conecte unos datos con objetivo…»", "La tabla no tiene variable de clase. En File o Select "
         "Columns, ponga el papel *target* a la columna que quiere predecir."],
        ["«Los datos necesitan una variable objetivo, y solo una.»", "Hay varias. Deje una con Select "
         "Columns."],
        ["«Los datos necesitan al menos 10 filas con el objetivo conocido.»", "Hay muy pocas filas, o "
         "casi todas tienen el objetivo vacío."],
        ["«El objetivo tiene un solo valor: no hay nada que aprender.»", "Todas las filas son de la "
         "misma clase. Revise el filtro anterior."],
        ["«Este conjunto no se parece a ninguno…»", "La recomendación tiene poco respaldo. Mida más "
         "de tres algoritmos o amplíe la base con conjuntos como el suyo (ejercicio 7)."],
        ["«Otros programas estaban usando el ordenador: puede que los tiempos salgan largos.»", "El "
         "acierto vale; los tiempos y la energía son dudosos. Cierre lo que pueda y repita."],
        ["«La recomendación es para otros datos: no se tiene en cuenta.»", "*Data* y *Recommendation* "
         "vienen de tablas distintas. Conecte la misma a los dos widgets."],
        ["«La base de fábrica no se puede modificar…»", "Pulse «Copiar…» y trabaje con la copia."],
        ["«Demasiado pocos conjuntos para aprender de…»", "Hacen falta al menos 20 conjuntos de esa "
         "tarea, de 5 familias; en la práctica, cientos."],
        ["«… ha dejado de contestar: faltan … conjuntos.»", "El servidor está saturado. Lo recibido "
         "ya se puede usar; más tarde, «Pedir las que faltan»."],
        ["«No se han descargado: …»", "Entre paréntesis dice el motivo. Si es el tamaño, suba "
         "«Descarga máxima»."],
        ["«Esta base de conocimiento necesita una versión más nueva del add-on.»", "El archivo viene "
         "de una versión posterior: actualice el add-on."]], [6.6, 10.0], 9)
    m.h2("6.2. Preguntas frecuentes")
    for q, *a in (
        ("«Medir» tarda más de lo que decía", "La previsión es tiempo de CPU de los entrenamientos. "
         "El widget, además, espera a que el ordenador esté tranquilo (Knowledge Base, hasta un "
         "minuto; Green Evaluation, unos segundos cada vez) y repite lo que sale dudoso. "
         "Con otros programas abiertos puede tardar uno o dos minutos aunque la previsión sea de "
         "segundos."),
        ("No puedo conectar Best Learner con Predictions", "Es normal: *Best Learner* y los tres "
         "*Learner* son algoritmos **sin entrenar**, y Predictions pide un **modelo ya entrenado**. "
         "Ponga en medio Calibrated Learner sin calibración, como en el ejercicio 9, o use Test and "
         "Score."),
        ("Mis cifras no son iguales a las del manual", "El acierto debería coincidir, o casi, con la "
         "misma versión de Orange. Los tiempos, la energía y el CO₂ dependen de su ordenador, y es lo "
         "que se busca."),
        ("Dos entrenamientos con la misma base dan cifras algo distintas", "Los conjuntos se reparten "
         "al azar para el examen. «Probarlo cinco veces» lo reduce."),
        ("Falta un algoritmo en la tabla", "O no está instalado (XGBoost, CatBoost), o los datos son "
         "demasiado grandes para él. El widget lo dice arriba, tras «Descartados»."),
        ("¿Dónde se guarda todo?", "En la carpeta de datos de Orange, dentro de "
         "`orange_gualbe_green`: conjuntos descargados, bases y modelos. Actualizar Orange o el "
         "add-on no la toca.")):
        m.h3(q)
        for x in a:
            m.p(x)


def apendices(m):
    m.h1("Apéndice A. Los algoritmos")
    m.p("Doce en clasificación y once en regresión, con parámetros fijos. La pérdida media es la de "
        "la base de fábrica; el tiempo, la mediana de entrenar y predecir una vez, traducida al "
        "ordenador de referencia (Apple M4 Max).", junto=True)
    c, r = "Clasificación", "Regresión"
    m.tabla(["Algoritmo", "Familia", "Pérdida y tiempo en " + c.lower(),
             "Pérdida y tiempo en " + r.lower()], [
        ["CatBoost", "Boosting", "0,028 · 1,7 s", "0,024 · 0,50 s"],
        ["XGBoost", "Boosting", "0,033 · 0,14 s", "0,036 · 0,11 s"],
        ["Histogram Gradient Boosting", "Boosting", "0,036 · 0,34 s", "0,032 · 0,14 s"],
        ["Random Forest", "Bosque", "0,051 · 0,35 s", "0,031 · 0,86 s"],
        ["Extra Trees", "Bosque", "0,056 · 0,23 s", "0,048 · 0,85 s"],
        ["Red neuronal", "Red neuronal", "0,061 · 0,44 s", "0,123 · 0,31 s"],
        ["SVM (RBF)", "Vectores soporte", "0,106 · 37 ms", "0,103 · 21 ms"],
        ["Árbol", "Árbol", "0,125 · 16 ms", "0,183 · 21 ms"],
        ["kNN", "Vecinos", "0,125 · 22 ms", "0,131 · 14 ms"],
        ["Regresión logística", "Lineal", "0,128 · 11 ms", "–"],
        ["Análisis discriminante lineal", "Lineal", "0,163 · 9,5 ms", "–"],
        ["Naive Bayes", "Bayesiano", "0,186 · 4,8 ms", "–"],
        ["Elastic Net", "Lineal", "–", "0,165 · 27 ms"],
        ["Regresión Ridge", "Lineal", "–", "0,178 · 8,1 ms"]], [5.2, 3.6, 3.9, 3.9], 9)
    m.recuadro("nota", "Los tiempos son medianas de conjuntos muy distintos, medidas solo "
               "donde el algoritmo se pudo ejecutar: los más limitados (SVM, por ejemplo, llega a "
               "20.000 filas) no cargan con los conjuntos grandes, y eso los favorece.")
    m.h2("Cómo se miden", indice=False)
    m.lista("**Acierto**: validación cruzada de 5 particiones, repetida tres veces con menos de 500 "
            "filas y dos con menos de 1.500. De más de 50.000 filas se toma una muestra.",
            "**Tiempo**: aparte del acierto, con pocos procesos a la vez y el ordenador tranquilo. "
            "Se guarda junto con la velocidad del ordenador, para traducirlo al suyo.",
            "**Medida principal**: MCC (coeficiente de correlación de Matthews) en clasificación y "
            "R² en regresión.")

    m.h1("Apéndice B. Uso desde Python")
    m.p("Todo lo que hacen los widgets se puede hacer con `orangecontrib.orange_gualbe_green.api`, "
        "por ejemplo en el widget *Python Script* o en un cuaderno.")
    m.codigo('''
from Orange.data import Table
from orangecontrib.orange_gualbe_green import api

# Recomendar
store = api.Store()
data = Table("heart_disease")
advice = api.recommend(data, store.load_model(store.active().model))
print(advice.portfolio)                       # los tres
for c in advice.candidates:
    print(c.algorithm, c.cost, c.seconds, c.failure_risk)

# Medir
result = api.evaluate(data, advice.portfolio)
best = result.best()
print(best.algorithm, best.quality, best.kwh(api.EnergyModel()))

# Base y modelo propios
key, base = store.create_knowledge("Mi base")
api.run(base, [api.Item("iris", lambda: Table("iris"))])      # se puede reanudar
# ref = store.save_model(api.train([base]), name="Mi modelo") # 20 conjuntos o más
''')
    m.h1("Apéndice C. Glosario")
    m.tabla(["Término", "Significado"], [
        ["Base de conocimiento", "Lo que acertó, tardó y ocupó cada algoritmo con cada conjunto. "
         "Archivos `.greenkb`. No guarda filas de los datos."],
        ["Conjunto (de datos)", "Una tabla con atributos y un objetivo."],
        ["Familia", "Grupo de conjuntos sobre lo mismo. Se quedan juntos fuera o dentro en cada "
         "examen."],
        ["Learner", "En Orange, un algoritmo listo para entrenar, pero sin entrenar."],
        ["MCC", "Coeficiente de correlación de Matthews: 1 es acertar siempre, y 0, como al azar. No "
         "se deja engañar por clases desequilibradas."],
        ["Meta-aprendizaje", "Aprender qué algoritmo conviene a partir de la experiencia con otros "
         "conjuntos."],
        ["Meta-característica", "Un número que describe un conjunto, como sus filas o el equilibrio "
         "de sus clases."],
        ["Modelo (de recomendación)", "Lo que se aprende de una base. Archivos `.greenmodel`."],
        ["mWh", "Milivatio hora: la milésima parte de un vatio hora."],
        ["Pérdida", "Cuánto peor es un algoritmo que el mejor para ese conjunto."],
        ["PUE", "Energía total de un centro de datos entre la que consumen sus equipos."],
        ["R²", "Parte de la variación del objetivo que explica el modelo: 1 es perfecto."],
        ["Tiempo de CPU", "Lo que trabaja el procesador, sumando sus núcleos. No es lo mismo que el "
         "tiempo de reloj."],
        ["Validación cruzada", "Repartir los datos en partes y examinar con cada una lo aprendido con "
         "las demás."]], [4.4, 12.2], 9)

    m.h1("Apéndice D. Créditos, licencia y referencias")
    m.h2("Autoría y licencia", indice=False)
    m.p("orange_gualbe_green es obra de **Gualberto Asencio Cortés**. Es software libre con licencia "
        "GPL-3.0-or-later, con los términos adicionales que recoge el archivo `NOTICE`.")
    m.p("La idea parte del trabajo fin de grado de **Antonio García Olivero** en la Universidad Pablo "
        "de Olavide (Sevilla, curso 2025-2026), dirigido por Gualberto Asencio Cortés: una "
        "aplicación web que recomienda algoritmos con meta-aprendizaje y estima la energía ahorrada. "
        "El add-on tiene un diseño y una implementación nuevos: no contiene código, datos ni modelos "
        "de aquel trabajo.")
    m.h2("Para saber más", indice=False)
    m.lista("Este manual, desde Orange: menú **Help → Add-on User Manuals → Green Computing**. Se "
            "abre la versión web, así que hace falta conexión.",
            "Código, versiones e incidencias: https://github.com/gualbe/orange_gualbe_green",
            "Paquete: https://pypi.org/project/orange-gualbe-green/",
            "Para citarlo: https://doi.org/10.5281/zenodo.25567384")
    m.h2("Referencias", indice=False)
    m.lista("Demšar, J. et al. (2013). Orange: Data Mining Toolbox in Python. *Journal of Machine "
            "Learning Research*, 14, 2349–2353. https://orangedatamining.com/",
            "Lannelongue, L., Grealey, J. e Inouye, M. (2021). Green Algorithms: Quantifying the "
            "Carbon Footprint of Computation. *Advanced Science*, 8(12), 2100707. "
            "https://doi.org/10.1002/advs.202100707",
            "Ember (2025). Yearly Electricity Data. CC BY 4.0. https://ember-energy.org/",
            "Conjuntos de datos: OpenML (https://www.openml.org), PMLB "
            "(https://epistasislab.github.io/pmlb/) y UCI Machine Learning Repository "
            "(https://archive.ics.uci.edu).")


def contenido(m):
    """Todo el manual, menos la portada y el índice. Lo usan el Word y la web (manual_web.py)."""
    introduccion(m)
    primeros_pasos(m)
    widgets(m)
    ejercicios_texto.escribe(m)
    lectura(m)
    problemas(m)
    apendices(m)


def escribe(capturas, salida, trabajo, paginas):
    m = Manual(capturas, trabajo, paginas)
    portada(m)
    m.titulo(1, "Índice", indice=False)
    hueco = m.doc.add_paragraph()._p
    contenido(m)
    m.pon_indice(hueco)
    m.cabecera_y_pie("Green Computing para Orange · Manual de usuario")
    c = m.doc.core_properties
    c.title, c.author = "Green Computing para Orange: manual de usuario", "Gualberto Asencio Cortés"
    c.subject, c.language = "orange_gualbe_green " + VERSION, "es-ES"
    c.comments = c.keywords = ""
    m.doc.save(salida)
    return m.indice


def a_pdf(docx, carpeta):
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run([SOFFICE, "-env:UserInstallation=file://" + perfil, "--headless",
                        "--convert-to", "pdf", "--outdir", carpeta, docx], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return os.path.join(carpeta, os.path.splitext(os.path.basename(docx))[0] + ".pdf")


def busca_paginas(pdf, indice):
    """En qué página está cada título: las que tienen puntos de relleno son del índice."""
    from pypdf import PdfReader
    textos = ["".join(p.extract_text().split()) for p in PdfReader(pdf).pages]
    i = next(n for n, t in enumerate(textos) if "Índice" in t)
    while textos[i].count("....") > 3 or "Índice" in textos[i][:80]:
        i += 1
    out = {}
    for _, text, _ in indice:
        clave = "".join(text.split())
        i = next(n for n in range(i, len(textos)) if clave in textos[n])
        out[text] = i + 1
    return out, len(textos)


def main():
    capturas, salida = (os.path.abspath(a) for a in sys.argv[1:3])
    docx = os.path.join(salida, NOMBRE + ".docx")
    with tempfile.TemporaryDirectory() as t:
        borrador = os.path.join(t, NOMBRE + ".docx")
        indice = escribe(capturas, borrador, t, {})
        paginas, n = busca_paginas(a_pdf(borrador, t), indice)
        escribe(capturas, docx, t, paginas)
    pdf = a_pdf(docx, salida)
    otra, total = busca_paginas(pdf, indice)
    assert otra == paginas and total == n, "el índice ha movido las páginas"
    print(json.dumps(paginas, ensure_ascii=False, indent=1))
    print("%d páginas, %.1f y %.1f MB" % (total, os.path.getsize(docx) / 1e6,
                                        os.path.getsize(pdf) / 1e6))


if __name__ == "__main__":
    main()
