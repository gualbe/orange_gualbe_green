# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Capítulo 4: los ejercicios. Las cifras son las que imprime ejercicios.py al ejecutarlos."""


def escribe(m):
    m.h1("4. Ejercicios paso a paso")
    m.p("Los nueve ejercicios van de menos a más. Los cinco primeros enseñan el uso diario; del "
        "sexto al octavo, a crear un modelo propio; el noveno lo junta todo. Usan conjuntos que "
        "vienen con Orange (*File → Browse documentation datasets*), salvo el sexto, que descarga "
        "uno pequeño. Si prefiere empezar por un workflow ya montado, vea el apartado 2.5.")
    m.tabla(["N.º", "Ejercicio", "Aprenderá a…"], [
        ["1", "Su primera recomendación", "Elegir entre tres algoritmos y comprobarlo"],
        ["2", "¿Cuánto cuesta?", "Medir tiempo, energía y CO₂"],
        ["3", "¿Y si los hubiera probado todos?", "Saber qué se pierde y qué se ahorra"],
        ["4", "Cuando el tiempo importa", "Equilibrar acierto y rapidez"],
        ["5", "¿Son raros mis datos?", "Decidir cuánto fiarse de la recomendación"],
        ["6", "Encontrar conjuntos de datos", "Filtrar, revisar la licencia y descargar"],
        ["7", "Ampliar la base de conocimiento", "Medir sus propias tablas"],
        ["8", "Entrenar su propio modelo", "Leer el veredicto y gestionar versiones"],
        ["9", "Caso completo", "Ir de los datos a las predicciones"]], [1.1, 6.5, 9.0])
    m.recuadro("nota", "Las pantallas y las cifras son reales, obtenidas en un Mac con Apple silicon. "
               "Los tiempos, la energía y los modelos propios (ejercicios 2, 3 y 7 a 9) se midieron "
               "con la versión 0.1.1, y desde entonces no ha cambiado la forma de calcularlos; el "
               "resto se ha comprobado con la 0.2.0. El acierto que usted obtenga debería ser el "
               "mismo o casi; los tiempos y la energía dependen de su ordenador.")

    # - 1 -
    m.ficha(1, "Su primera recomendación", "Inicial", "10 min",
            "heart_disease (303 pacientes, 13 atributos)")
    m.recuadro("objetivo", "Obtener tres algoritmos para un problema médico (¿tiene el paciente una "
               "arteria estrechada?) y quedarse con el mejor, comprobándolo con validación cruzada.")
    m.figura("wf1", "Workflow del ejercicio 1.", 13, borde=False)
    m.pasos("Añada un **File**. Pulse **Browse documentation datasets** y elija "
            "`heart_disease.tab`.",
            "Añada **Algorithm Recommender** y conéctelo a File. En menos de un segundo verá los "
            "tres recomendados.",
            "Añada **Test and Score** y conéctelo también a File.",
            "Una Algorithm Recommender con Test and Score y haga doble clic en la línea. Lleve "
            "*First Learner*, *Second Learner* y *Third Learner* hasta *Learner*, como en la figura "
            "del apartado 2.4, y pulse OK.",
            "Abra Test and Score, deje «Cross validation» con 5 particiones y mire la columna "
            "**MCC**. Si no aparece, haga clic con el botón derecho en la cabecera y márquela.")
    m.figura("ej1_ar", "Los tres recomendados y, debajo, la tabla completa.",
             recorte=("head", "strip", "table"))
    m.figura("ej1_ts", "Los tres, comprobados en Test and Score.",
             recorte=((530, 20, 1010, 280),), margen=0, ancho=11.5)
    m.recuadro("observa", [
        "**Gana Naive Bayes** (MCC 0,668), seguido de CatBoost (0,661) y la red neuronal (0,627). "
        "Era el *décimo* de la tabla, con una banda muy ancha: unas veces va mal y otras gana. Por "
        "eso está en el trío.",
        "Además, se entrena en milésimas de segundo; CatBoost necesita unas 300 veces más.",
        "Abra la pestaña «Conjuntos parecidos» y verá en qué se ha fijado el modelo."])
    m.figura("ej1_parecidos", "Los conjuntos que más han contado. El primero, "
             "heart_disease_cleveland, trata de lo mismo, y su mejor algoritmo también fue Naive "
             "Bayes.", recorte=("tabs",), margen=2, ancho=14.5)
    m.recuadro("atencion", "`heart_disease` es prácticamente el mismo conjunto que "
               "heart_disease_cleveland, que está en la base de fábrica. Es bueno para aprender a "
               "usar el widget, pero no demuestra lo bien que recomienda: para eso, pruebe con datos "
               "suyos o con los de los ejercicios 4 y 9.")
    m.recuadro("reto", "Cambie el conjunto por `titanic.tab`, sin tocar nada más. ¿Qué tres "
               "algoritmos recomienda ahora?")
    m.recuadro("solucion", "Histogram Gradient Boosting, la red neuronal y CatBoost. No hace falta "
               "rehacer las conexiones: las tres salidas se actualizan solas.")

    # - 2 -
    m.ficha(2, "¿Cuánto cuesta?", "Inicial", "10 min", "heart_disease")
    m.recuadro("objetivo", "Medir el tiempo, la memoria, la energía y el CO₂ de los tres "
               "recomendados, y ver cuánto influye el país.")
    m.figura("wf2", "Workflow del ejercicio 2.", 12, borde=False)
    m.pasos("Parta del ejercicio anterior. Añada **Green Evaluation** y conéctelo a File (*Data*) y a "
            "Algorithm Recommender (*Recommendation*).",
            "Ábralo. Todavía no se ha entrenado nada: todo son previsiones, marcadas con ≈.",
            "En «Ordenador», elija el que más se parezca al suyo; en «Electricidad de», su país.",
            "Cierre los programas que no necesite y pulse «Medir». Son segundos de cálculo, pero el "
            "widget espera a que el ordenador esté tranquilo: puede tardar alrededor de un minuto.",
            "Lea el resumen de arriba y compare las columnas «Tiempo de CPU» y «Previsto».")
    m.figura("ej2_antes", "Antes de medir: previsiones.", recorte=("head", "table"), ancho=15.5)
    m.figura("ej2_despues", "Después de medir los tres recomendados.", recorte=("head", "table"),
             ancho=15.5)
    m.recuadro("observa", [
        "**Naive Bayes** vuelve a ser el mejor (MCC 0,681; no es idéntico al de Test and Score "
        "porque aquí la validación se repite tres veces) y gasta unas **270 veces menos** que "
        "CatBoost.",
        "La previsión se acerca bastante a lo medido, aunque se hizo sin entrenar nada.",
        "Evaluar los tres gasta unos **10 mWh**; probarlos todos habría gastado unos 16: un **36 % "
        "de ahorro**."])
    m.pasos("Cambie «Electricidad de» a Francia y luego a Alemania. Las cifras de CO₂ cambian al "
            "momento, sin volver a entrenar.", desde=6)
    m.tabla(["Electricidad de", "g de CO₂ por kWh", "CO₂ de evaluar los tres"], [
        ["Francia", "41", "0,42 mg"], ["España", "154", "1,6 mg"], ["Alemania", "334", "3,4 mg"]],
        [5, 5, 5])
    m.p("La energía es la misma; el CO₂ se multiplica por ocho según cómo se produzca la "
        "electricidad.")
    m.recuadro("reto", "Suponga que lo ejecuta en un centro de datos con un PUE de 1,5. ¿Cuánto sube "
               "la energía? ¿Y el tiempo?")
    m.recuadro("solucion", "Ponga 1,50 en «Sobrecoste (PUE)»: la energía y el CO₂ suben un 50 % y el "
               "tiempo no cambia. El PUE cuenta lo que gasta el edificio, no el cálculo.")

    # - 3 -
    m.ficha(3, "¿Y si los hubiera probado todos?", "Inicial", "10 min", "heart_disease")
    m.recuadro("objetivo", "Comprobar con sus propios ojos qué se habría perdido, y qué se ha "
               "ahorrado, por hacer caso a la recomendación.")
    m.pasos("Siga en el Green Evaluation del ejercicio 2, otra vez con su país.",
            "En «Algoritmos que se entrenan», marque «Todos, para comparar».",
            "Pulse «Medir» y espere otro minuto, más o menos.",
            "Compare las filas con estrella con las demás.")
    m.figura("ej3_despues", "Los doce algoritmos, medidos.", recorte=("head", "table", "bars"))
    m.recuadro("observa", [
        "El mejor de los doce es **Naive Bayes**, que ya estaba entre los tres: probando los otros "
        "nueve no se gana nada. El resumen lo dice: «el mismo acierto» y un **39 % menos de "
        "energía**.",
        "La mitad de la energía se la lleva un solo algoritmo, **CatBoost**. Con datos pequeños, "
        "el coste está muy concentrado.",
        "La regresión logística queda segunda, y no estaba en el trío. La recomendación no adivina "
        "el orden exacto: busca que *al menos uno* de los tres sea muy bueno."])
    m.recuadro("consejo", "Esta comparación solo tiene sentido para aprender o para comprobar el "
               "add-on: si los prueba todos, ya no ahorra nada. En el trabajo diario, deje «Los tres "
               "recomendados».")
    m.recuadro("reto", "Quiere probar los tres recomendados y, además, la regresión logística, pero "
               "nada más. ¿Cómo lo haría?")
    m.recuadro("solucion", "Marque «Los elegidos en la tabla» y elija las cuatro filas con Ctrl (Cmd "
               "en Mac). Al pulsar «Medir», solo se entrenan esas.")

    # - 4 -
    m.ficha(4, "Cuando el tiempo importa", "Intermedio", "10 min",
            "housing (506 zonas de Boston, 13 atributos; regresión)")
    m.recuadro("objetivo", "Usar la recomendación en un problema de regresión y ver qué cambia "
               "cuando la rapidez también cuenta.")
    m.figura("wf4", "Workflow del ejercicio 4.", 11, borde=False)
    m.pasos("Cargue `housing.tab` en File y conéctelo a **Algorithm Recommender**. La medida pasa a "
            "ser R² y los algoritmos son los de regresión.",
            "Conecte la salida *Ranking* a un **Data Table**, para tener las cifras a mano.",
            "Fíjese en los tres recomendados con el deslizador en «Acierto».",
            "Mueva el deslizador hasta la mitad y mire cómo cambian el orden y los tres.",
            "Llévelo hasta «Ahorro de tiempo».")
    m.figura("ej4_acierto", "Solo cuenta el acierto.", recorte=("head", "strip", "table"), ancho=14.5)
    m.figura("ej4_peso50", "Con el deslizador al 50 %.", recorte=("head", "strip", "table"),
             ancho=14.5)
    m.tabla(["Deslizador", "Los tres recomendados", "Pérdida y tiempo del primero"], [
        ["Acierto (0 %)", "CatBoost, Extra Trees, Elastic Net", "0,022 · 0,19 s"],
        ["50 %", "XGBoost, regresión Ridge, árbol", "0,029 · 44 ms"],
        ["Ahorro de tiempo (100 %)", "Regresión Ridge, árbol, kNN", "0,142 · 2,8 ms"]],
        [4.6, 7.0, 5.0])
    m.recuadro("observa", [
        "A mitad de camino, **XGBoost** pasa a ser el primero: es cuatro veces más rápido que "
        "CatBoost y solo se espera que pierda 0,007 más. Suele ser un buen trato.",
        "En el extremo, se ahorra mucho tiempo a cambio de mucho acierto: 0,142 de R² es bastante.",
        "Las pérdidas de la tabla no cambian al mover el deslizador. Cambia el **orden**, porque "
        "cambia lo que usted prefiere."])
    m.recuadro("consejo", "Con 506 filas da igual tardar 0,19 s o 44 ms. El deslizador interesa con "
               "muchas filas, si va a buscar parámetros o si el modelo se reentrena a menudo.")
    m.recuadro("reto", "Devuelva el deslizador a «Acierto» y elija la medida «1 − MAE normalizado», "
               "que castiga menos los errores grandes. ¿Quién es ahora el primero?")
    m.recuadro("solucion", "Extra Trees (0,025), por delante de CatBoost (0,026). Es una diferencia "
               "mínima: los tres del trío siguen siendo los mismos. Elija la medida por lo que "
               "importa en su problema, no por el resultado.")

    # - 5 -
    m.ficha(5, "¿Son raros mis datos?", "Intermedio", "10 min",
            "heart_disease y brown-selected (186 genes, 79 atributos)")
    m.recuadro("objetivo", "Describir dos conjuntos, compararlos y decidir cuánto fiarse de la "
               "recomendación en cada uno.")
    m.figura("wf5", "Workflow del ejercicio 5.", 15, borde=False)
    m.pasos("Añada dos **File**, uno con `heart_disease.tab` y otro con `brown-selected.tab`, y "
            "conecte cada uno a su propio **Meta-Features**.",
            "Abra los dos y lea la línea «Más raro que el … de ellos».",
            "En la tabla, busque las barras cuya marca quede en un extremo: es lo que distingue a "
            "ese conjunto.",
            "Una las dos salidas con **Concatenate** (entrada *Additional Data*) y llévelas a un "
            "**Data Table**: cada conjunto es una fila que puede comparar.")
    m.figura("ej5_brown", "brown-selected frente a los conjuntos conocidos. La estrella es él.",
             recorte=("caja:Conjunto", "table", "map"), margen=8, ancho=14)
    m.tabla(["", "heart_disease", "brown-selected"], [
        ["Más raro que el…", "0 % de los conocidos", "**84 %** de los conocidos"],
        ["Filas por columna", "17 (más alto que el 27 %)", "2,4 (más alto que el **7 %**)"],
        ["Atributos con desconocidos", "15 % (más alto que el 85 %)", "87 % (más alto que el **96 "
         "%**)"],
        ["Información del mejor atributo", "0,20 (más alto que el 51 %)", "0,68 (más alto que el **95 "
         "%**)"]], [5.0, 5.6, 6.0], 9)
    m.recuadro("observa", [
        "`heart_disease` es de lo más corriente (y, como ya sabe, casi está en la base).",
        "`brown-selected` es raro: muy pocas filas para tantos atributos y muchos huecos. A cambio, "
        "sus atributos dicen mucho del objetivo, así que probablemente será un problema fácil.",
        "En el mapa, su estrella cae entre los demás puntos. No es una contradicción: el dibujo solo "
        "recoge el 35 % de las diferencias, y la rareza se calcula con todas las características. "
        "Fíese del porcentaje."])
    m.recuadro("consejo", "Con un conjunto así, la recomendación sigue sirviendo para empezar, pero "
               "compruebe el resultado y pruebe alguno más. En el ejercicio 9 verá cómo le va.")
    m.recuadro("reto", "¿Cuál de estos es más raro para el modelo: `iris`, `titanic` o `zoo`?")
    m.recuadro("solucion", "`zoo` (más raro que el 32 %), seguido de `titanic` (7 %) e `iris` (1 "
               "%). `iris` está en la base, y de `titanic` hay otra versión.")

    # - 6 -
    m.ficha(6, "Encontrar conjuntos de datos", "Intermedio", "10 min",
            "wine_recognition (178 vinos); hace falta conexión a Internet")
    m.recuadro("objetivo", "Buscar en el catálogo, comprobar la licencia, descargar un conjunto y "
               "usarlo sin salir de Orange.")
    m.figura("wf6", "Workflow del ejercicio 6.", 7.5, borde=False)
    m.pasos("Añada **Dataset Catalog** y ábralo. La fuente «Recomendados» enseña 387 conjuntos sin "
            "usar la red.",
            ("Filtre:", ["«Tarea»: Clasificación.", "«Filas, al menos»: 100; «Filas, como mucho»: "
                         "1000.", "«Atributos, como mucho»: 20.",
                         "Marque «Solo con licencia abierta» y «Solo uno de cada familia»."]),
            "Quedan **60 de 387**. Escriba `wine` en el cuadro de búsqueda y elija "
            "*wine_recognition*.",
            "Lea sus detalles, a la derecha: tarea, tamaño, licencia y enlace a su página.",
            "Pulse «Descargar». Al terminar, la columna «Aquí» lo marca con ✓ y la salida *Data* "
            "envía la tabla.",
            "Conecte *Data* a **Data Table** y a **Algorithm Recommender**.")
    m.figura("ej6_descargado", "El conjunto elegido y descargado.", ancho=15.5)
    m.figura("ej6_ar", "La recomendación para wine_recognition.", recorte=("head", "strip"),
             ancho=14.5)
    m.recuadro("observa", [
        "Lo descargado se guarda: la próxima vez, el conjunto se abre sin usar la red.",
        "A la derecha dice «La fuente no da ninguna descripción.»: muchos conjuntos de PMLB no la "
        "traen.",
        "Si elige varios, *Data* envía solo el primero; *Datasets* los lleva todos a Knowledge "
        "Base."])
    m.recuadro("consejo", "En OpenML, PMLB y UCI, pulse antes «Pedir la lista». UCI los da de uno en "
               "uno: van apareciendo durante unos 15 segundos y puede ir eligiendo mientras tanto.")
    m.recuadro("reto", "Quite los filtros. ¿Cuántos conjuntos recomendados de regresión tienen 10.000 "
               "filas o más?")
    m.recuadro("solucion", "48 de los 125 de regresión: «Tarea», Regresión; «Filas, al menos», 10000; "
               "y lo demás, sin límite.")

    # - 7 -
    m.ficha(7, "Ampliar la base de conocimiento", "Avanzado", "10 min", "zoo, brown-selected y "
            "housing, que no están en la base de fábrica")
    m.recuadro("objetivo", "Enseñar al add-on conjuntos nuevos: medir todos los algoritmos con sus "
               "tablas y guardar los resultados en una base propia.")
    m.figura("wf7", "Workflow del ejercicio 7.", 7.5, borde=False)
    m.pasos("Añada tres **File** con `zoo.tab`, `brown-selected.tab` y `housing.tab`, y conéctelos "
            "los tres a la entrada *Data* de **Knowledge Base**.",
            "Abra Knowledge Base. Dice «Conjuntos conectados: 3», pero «Medir» está apagado: la base "
            "de fábrica no se puede modificar.",
            "Pulse «Copiar…» y llame a la copia `Fábrica + mis datos`.",
            "Cierre los programas que no necesite y pulse «Medir». Primero mide los tiempos, con el "
            "ordenador tranquilo, y luego el acierto.",
            "Mientras trabaja, el recuadro de la izquierda dice por dónde va. Puede pulsar «Parar» "
            "cuando quiera: lo hecho se conserva y «Medir» sigue desde ahí.",
            "Al terminar, ordene la tabla por «Nombre» y busque sus conjuntos.")
    m.figura("ej7_midiendo", "Midiendo: fase, resultados y conjunto en curso.",
             recorte=("caja:Medir los conjuntos conectados",), ancho=6.4)
    m.tabla(["Conjunto", "Tarea", "Resultados", "Mejor algoritmo", "Acierto"], [
        ["zoo", "Clasificación", "12 de 12", "XGBoost", "0,972 (MCC)"],
        ["brown-selected", "Clasificación", "12 de 12", "Random Forest", "0,993 (MCC)"],
        ["housing", "Regresión", "11 de 11", "Extra Trees", "0,893 (R²)"]], [3.8, 3.0, 2.8, 3.8, 3.2])
    m.recuadro("observa", [
        "Dos minutos y pico para probar todos los algoritmos con los tres conjuntos.",
        "«Resultados nuevos: 38»: son 12 + 12 + 11 y, además, uno por conjunto de una referencia "
        "muy sencilla (predecir siempre lo más frecuente, o la media).",
        "El recuento de la base sube a 264 conjuntos de clasificación y 126 de regresión."])
    m.recuadro("consejo", "Tres conjuntos entre 387 apenas cambian el modelo: aquí se trata de "
               "aprender el procedimiento. Para que se note, añada decenas de conjuntos de su campo "
               "(clínicos, sensores, ventas…) con Dataset Catalog o desde una carpeta.")
    m.recuadro("nota", "La base guarda nombres, estadísticas y resultados, pero ninguna fila de sus "
               "datos. Aun así, el nombre de una tabla puede decir algo: repáselo antes de exportar "
               "la base para compartirla.")
    m.recuadro("reto", "Pulse «Medir» otra vez con los mismos conjuntos. ¿Qué ocurre?")
    m.recuadro("solucion", "Termina enseguida: «Nada que medir: ya estaba todo en la base.» "
               "Solo se mide lo que falta.")

    # - 8 -
    m.ficha(8, "Entrenar su propio modelo", "Avanzado", "10 min",
            "la base «Fábrica + mis datos» del ejercicio 7")
    m.recuadro("objetivo", "Entrenar un modelo de recomendación, leer su veredicto, compararlo con el "
               "de fábrica y ponerlo en uso.")
    m.figura("wf8", "Workflow del ejercicio 8.", 8, borde=False)
    m.pasos("Conecte Knowledge Base, con su base elegida, a **Recommendation Models**.",
            "En «Guardar como», deje «Un modelo nuevo», llámelo `Mi modelo` y escriba una nota que "
            "le recuerde qué lleva.",
            "Pulse «Entrenar». Son unos segundos: aprende y, además, se examina.",
            "Mire su fila: la pérdida y el veredicto de clasificación y de regresión.",
            "Elija las dos filas, la suya y la de fábrica, con Ctrl (Cmd en Mac), para compararlas "
            "en los gráficos.",
            "Si le convence, elija solo la suya y pulse «Usar este». La marca ✓ cambia de fila y, "
            "desde ese momento, los demás widgets usan su modelo.")
    m.figura("ej8_rellena", "Antes de entrenar: la base conectada, el nombre y la nota.",
             recorte=("caja:Entrenar con estas bases", "caja:Guardar como"), ancho=6.6)
    m.figura("ej8_en_uso", "Su modelo, en uso.", recorte=((610, 0, 2190, 200),), margen=0)
    m.recuadro("observa", [
        "El veredicto es el mismo que el del modelo de fábrica: «Mejor que siempre lo mismo» en "
        "clasificación y «Sin diferencia demostrada» en regresión.",
        "Las pérdidas apenas cambian (0,011 las dos en clasificación; 0,007 frente a 0,008 en "
        "regresión). Con solo tres conjuntos más, es lo esperable: **no** quiere decir que el suyo "
        "sea mejor.",
        "Cada modelo se examina con los conjuntos de sus propias bases. Por eso lo que se compara es "
        "cada uno con su barra gris, no uno con otro."])
    m.recuadro("consejo", "Para volver al modelo de fábrica, elíjalo y pulse «Usar este»: no se puede "
               "borrar. Si vuelve a entrenar, guárdelo como «Versión nueva de «Mi modelo»» y podrá "
               "volver a la anterior cuando quiera. Si «Mi modelo» está en uso, la versión nueva "
               "pasa a usarse sola.")
    m.recuadro("reto", "Entrene una segunda versión con «Probarlo cinco veces» marcado. ¿Son iguales "
               "las cifras?")
    m.recuadro("solucion", "Casi: en clasificación, 0,011 las dos; en regresión, 0,008 en lugar de 0,007. El examen se repite con cinco repartos "
               "distintos de los conjuntos y se hace la media. Son cifras más estables, y las que "
               "conviene comparar.")

    # - 9 -
    m.ficha(9, "Caso completo: de los datos a las predicciones", "Avanzado", "15 min",
            "brown-selected (186 genes de levadura, 3 funciones)")
    m.recuadro("objetivo", "Hacer el recorrido entero, como en un proyecto real: reservar datos, "
               "pedir la recomendación, medir, comprobar con los datos reservados y predecir. Con un "
               "conjunto que el modelo no conoce y que es raro para él (ejercicio 5).")
    m.figura("wf9", "Primera parte: recomendar, medir y comprobar.", borde=False)
    m.pasos("Cargue `brown-selected.tab` en **File** y conéctelo a **Data Sampler**. En «Fixed "
            "proportion of data» ponga 70 % y pulse «Sample Data»: 131 genes para trabajar y 55 "
            "reservados.",
            "Lleve *Data Sample* a **Algorithm Recommender** y a **Green Evaluation**, y la "
            "recomendación de uno a otro. Los datos reservados no participan en la elección.",
            "En Green Evaluation, deje «Los tres recomendados» y pulse «Medir».")
    m.figura("ej9_ge", "XGBoost, Extra Trees y la regresión logística, medidos.",
             recorte=("head", "table"), ancho=15.5)
    m.recuadro("observa", [
        "Gana **Extra Trees** (MCC 0,986), y la regresión logística se queda muy cerca (0,976) con "
        "la sexta parte de energía.",
        "El ahorro es del **90 %**: la previsión para CatBoost, que no está entre los tres, era de "
        "13 segundos de CPU, más que todos los demás juntos."])
    m.pasos("Añada **Test and Score**. Conéctele *Best Learner* de Green Evaluation y, de Data "
            "Sampler, *Data Sample* a *Data* y *Remaining Data* a *Test Data*.",
            "En Test and Score, marque «Test on test data».", desde=4)
    m.figura("ej9_enlaces", "Las dos conexiones entre Data Sampler y Test and Score.", 9)
    m.p("Con los 55 genes reservados acierta todos (MCC 1,000). Es un problema fácil y son pocos "
        "casos: no lo tome como una promesa de que nunca fallará.")
    m.h3("Segunda parte: predecir")
    m.p("*Best Learner* es un algoritmo sin entrenar, y **Predictions** necesita un modelo ya "
        "entrenado. El widget **Calibrated Learner**, de la categoría Model, sirve de puente:",
        junto=True)
    m.figura("wf9b", "Segunda parte: entrenar el ganador y predecir.", 12, borde=False)
    m.pasos("Conecte *Best Learner* a la entrada *Base Learner* de **Calibrated Learner** y *Data "
            "Sample* a su entrada *Data*.",
            "En él, marque «No calibration» y «No threshold optimization»: así entrena el algoritmo "
            "tal cual, sin cambiarle nada.",
            "Lleve su salida *Model* a **Predictions**, y *Remaining Data* a la entrada *Data*.",
            desde=6)
    m.figura("ej9_cal", "Calibrated Learner, usado solo para entrenar.", 5.2,
             recorte=((0, 122, 484, 364),), margen=0)
    m.figura("ej9_pred", "Predicciones para los genes reservados, con la probabilidad de cada "
             "función.", 15)
    m.recuadro("consejo", "Con datos nuevos de verdad, sin la columna objetivo, conéctelos a "
               "Predictions en lugar de *Remaining Data*. Para guardar el modelo, use **Save "
               "Model**.")
    m.recuadro("reto", "La regresión logística pierde 0,010 y gasta la sexta parte. ¿Cuándo la "
               "elegiría, y cómo la enviaría a Test and Score?")
    m.recuadro("solucion", "Cuando haya que explicar el modelo, reentrenarlo a menudo o ejecutarlo en "
               "equipos modestos: 0,010 de MCC, con 131 filas, cabe en el azar. Para enviarla, "
               "marque «Los elegidos en la tabla» en Algorithm Recommender, elija su fila y conecte "
               "*First Learner* a Test and Score.")
    m.h2("Resumen: la rutina recomendada")
    m.pasos("Reserve una parte de los datos.",
            "Pida la recomendación y mire si sus datos son raros.",
            "Mida los tres y quédese con el mejor, o con uno casi igual de bueno y mucho más barato.",
            "Compruébelo con los datos reservados.",
            "Guarde lo medido en una base suya: su próximo modelo tendrá más de lo que aprender.")
