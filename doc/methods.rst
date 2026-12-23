.. _methods:

How it works / Cómo funciona
============================

.. container:: lang-en

   **In short.** The add-on knows how a set of algorithms did on hundreds of
   datasets (the *knowledge base*). Given new data, it describes them with
   numbers (*meta-features*), looks for the known datasets on which the
   algorithms behave alike, and from their results estimates how much each
   algorithm would lose against the best one, how long it would take and how
   likely it is to fail. Nothing is trained with your data to do that.

   **What to expect from the built-in model**

   It was tested on datasets whose whole family had been left out of the
   training. The *loss* is how much worse the choice is than the best algorithm
   of each dataset: 0 is a perfect choice.

   .. list-table::
      :header-rows: 1

      * - Average loss
        - Classification (MCC, 262 datasets)
        - Regression (R², 125 datasets)
      * - First recommended
        - 0.030
        - 0.023
      * - Always the same algorithm
        - 0.036 (XGBoost)
        - 0.024 (CatBoost)
      * - **Best of the three recommended**
        - **0.011**
        - **0.008**
      * - Best of always the same three
        - 0.014
        - 0.009
      * - One at random
        - 0.092
        - 0.096

   - **Use the three.** The best of the three loses about a third of what the
     first one alone loses, and trying them takes about half the time of trying
     all the algorithms (52 % less in classification and 57 % less in
     regression).
   - **In classification** the three improve on always using the same three by a
     small but clear margin (95 % interval: between 0.001 and 0.005), and they
     take 31 % less time.
   - **The first one alone**, in classification, probably improves on always using
     XGBoost, but that is at the limit of what can be shown: the interval goes from
     0.001 to 0.010 in this test, and practically reaches zero in a second one, made
     separately with other splits of the datasets. It also takes 32 % more time than XGBoost.
   - **In regression** there is no proven difference from always using CatBoost,
     or always the same three.

   These are averages: with a particular dataset it may do better or worse. That
   is why the widgets show an interval for each algorithm, and warn when the data
   are unlike anything known.

   **The algorithms**

   Twelve in classification (Logistic Regression, Linear Discriminant Analysis,
   Naive Bayes, kNN, Tree, Random Forest, Extra Trees, Histogram Gradient
   Boosting, XGBoost, CatBoost, SVM with RBF kernel and Neural Network) and eleven
   in regression (the same without the first three, plus Ridge Regression and
   Elastic Net). They are used with fixed, reasonable parameters: the add-on
   chooses the algorithm, it does not tune it. XGBoost and CatBoost are only
   recommended if they are installed (the Orange application includes them). An
   algorithm is not proposed if the data are too large for it: SVM, for example,
   stops at 20,000 rows.

   **How they are measured**

   - *Accuracy*: 5-fold cross-validation, repeated three times with fewer than
     500 rows and twice with fewer than 1,500. Datasets with more than 50,000
     rows are sampled. The main measure is MCC (Matthews correlation coefficient)
     in classification and R² in regression.
   - *Time*: measured apart from accuracy, with few processes at once and while
     the computer is quiet; if other programs are using it, the measurement is
     repeated. It is CPU time, stored together with the speed of the computer, so
     that the add-on can translate it to yours.
   - A failure (too slow, out of memory, an error) is recorded as a failure, never
     as an accuracy of 0.

   **The three recommended** are not the first three of the ranking, which tend to
   be alike and to fail together. They are chosen one after another: each one is
   that which most improves the best of the group on similar datasets. That is why
   a simple algorithm from far down the ranking may appear among them.

   **Energy and CO₂** are estimates, not the reading of a meter. They use the
   formula of Green Algorithms (Lannelongue, Grealey and Inouye, 2021,
   `doi:10.1002/advs.202100707 <https://doi.org/10.1002/advs.202100707>`_)::

      kWh = (CPU hours × W per core + hours × GB × 0.3725 W/GB) × PUE / 1000
      g CO₂ = kWh × carbon intensity of the electricity

   The power per core depends on the kind of computer and the carbon intensity on
   the country (Ember, 2025, CC BY 4.0); both can be changed in
   :ref:`green evaluation`. The screen, the idle computer and its manufacture are
   not counted.

   **Privacy and safety.** Bases (``.greenkb``) and models (``.greenmodel``) can be
   exchanged as files. They hold names, statistics and results of the datasets, but
   none of their rows. Imported files are checked value by value and cannot run
   code.

.. container:: lang-es

   **En pocas palabras.** El add-on sabe cómo le fue a un grupo de algoritmos con
   cientos de conjuntos de datos (la *base de conocimiento*). Ante unos datos
   nuevos, los describe con números (*meta-características*), busca los conjuntos
   conocidos en los que los algoritmos se comportan igual y, con sus resultados,
   estima cuánto perdería cada algoritmo frente al mejor, cuánto tardaría y qué
   riesgo tiene de fallar. Para eso no se entrena nada con sus datos.

   **Qué se puede esperar del modelo de fábrica**

   Se ha probado con conjuntos cuya familia entera había quedado fuera del
   entrenamiento. La *pérdida* es cuánto peor es lo elegido que el mejor algoritmo
   de cada conjunto: 0 es una elección perfecta.

   .. list-table::
      :header-rows: 1

      * - Pérdida media
        - Clasificación (MCC, 262 conjuntos)
        - Regresión (R², 125 conjuntos)
      * - El primero recomendado
        - 0,030
        - 0,023
      * - Siempre el mismo algoritmo
        - 0,036 (XGBoost)
        - 0,024 (CatBoost)
      * - **El mejor de los tres recomendados**
        - **0,011**
        - **0,008**
      * - El mejor de siempre los mismos tres
        - 0,014
        - 0,009
      * - Uno al azar
        - 0,092
        - 0,096

   - **Use los tres.** El mejor de los tres pierde alrededor de un tercio que el
     primero solo, y probarlos lleva cerca de la mitad de tiempo que probar todos
     los algoritmos (un 52 % menos en clasificación y un 57 % menos en regresión).
   - **En clasificación**, los tres mejoran a usar siempre los mismos tres por un
     margen pequeño, pero claro (intervalo del 95 %: entre 0,001 y 0,005), y tardan
     un 31 % menos.
   - **El primero solo**, en clasificación, probablemente mejora a usar siempre
     XGBoost, pero queda en el límite de lo que se puede demostrar: el intervalo va
     de 0,001 a 0,010 en esta prueba y prácticamente llega a cero en una segunda, hecha
     aparte con otros repartos de los conjuntos. Además, tarda un 32 % más que XGBoost.
   - **En regresión** no hay una diferencia demostrada con usar siempre CatBoost, o
     siempre los mismos tres.

   Son medias: con unos datos concretos puede ir mejor o peor. Por eso los widgets
   enseñan un intervalo para cada algoritmo y avisan cuando los datos no se parecen
   a nada conocido.

   **Los algoritmos**

   Doce en clasificación (regresión logística, análisis discriminante lineal, Naive
   Bayes, kNN, árbol, Random Forest, Extra Trees, Histogram Gradient Boosting,
   XGBoost, CatBoost, SVM con núcleo RBF y red neuronal) y once en regresión (los
   mismos sin los tres primeros, más la regresión Ridge y Elastic Net). Se usan con
   unos parámetros fijos y razonables: el add-on elige el algoritmo, no lo ajusta.
   XGBoost y CatBoost solo se recomiendan si están instalados (la aplicación Orange
   los trae). Un algoritmo no se propone si los datos son demasiado grandes para él:
   SVM, por ejemplo, llega a 20.000 filas.

   **Cómo se miden**

   - *Acierto*: validación cruzada de 5 particiones, repetida tres veces con menos
     de 500 filas y dos con menos de 1.500. De los conjuntos con más de 50.000 filas
     se toma una muestra. La medida principal es el MCC (coeficiente de correlación
     de Matthews) en clasificación y R² en regresión.
   - *Tiempo*: se mide aparte del acierto, con pocos procesos a la vez y con el
     ordenador tranquilo; si otros programas lo están usando, se repite. Es tiempo de
     CPU, y se guarda junto con la velocidad del ordenador para poder traducirlo al
     suyo.
   - Un fallo (demasiado lento, sin memoria, un error) se anota como fallo, nunca como
     un acierto de 0.

   **Los tres recomendados** no son los tres primeros de la tabla, que suelen
   parecerse y fallar a la vez. Se eligen uno tras otro: cada vez, el que más mejora
   al mejor del grupo en los conjuntos parecidos. Por eso puede aparecer entre ellos
   un algoritmo sencillo que está abajo en la tabla.

   **La energía y el CO₂** son estimaciones, no la lectura de un contador. Siguen la
   fórmula de Green Algorithms (Lannelongue, Grealey e Inouye, 2021,
   `doi:10.1002/advs.202100707 <https://doi.org/10.1002/advs.202100707>`_)::

      kWh = (horas de CPU × W por núcleo + horas × GB × 0,3725 W/GB) × PUE / 1000
      g de CO₂ = kWh × intensidad de carbono de la electricidad

   La potencia por núcleo depende del tipo de ordenador, y la intensidad de carbono,
   del país (Ember, 2025, CC BY 4.0); las dos se pueden cambiar en
   :ref:`green evaluation`. No se cuentan la pantalla, el ordenador en reposo ni su
   fabricación.

   **Privacidad y seguridad.** Las bases (``.greenkb``) y los modelos
   (``.greenmodel``) se pueden intercambiar como archivos. Llevan nombres,
   estadísticas y resultados de los conjuntos, pero ninguna de sus filas. Los archivos
   importados se comprueban valor por valor y no pueden ejecutar código.
