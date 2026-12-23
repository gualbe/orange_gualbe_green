.. _green evaluation:

Green Evaluation
================

.. container:: lang-en

   **What do the algorithms really cost, and what is saved by not trying them all?**
   Trains the chosen ones and measures their accuracy, time and memory, and from them
   estimates energy and CO₂.

   .. image:: ../images/greenevaluation_en.png
      :alt: Green Evaluation: the summary, the table and the plot of the energy of each algorithm

   **Inputs**: **Data** (a table with one target) and **Recommendation** (optional,
   from :ref:`algorithm recommender`; without it, the widget asks the model in use).

   **Outputs**: **Results Table** (one row per algorithm) and **Best Learner**, the
   one with the best accuracy of those measured.

   *Best Learner* is an untrained algorithm, and Predictions needs a trained model. To
   predict with it, put **Calibrated Learner** in between, with your data connected to it
   and the options *No calibration* and *No threshold optimization*; its output **Model**
   goes to Predictions.

   When it opens, everything is a prediction (≈). Nothing is trained until you press
   **Measure**.

   **Algorithms to train**: the three recommended, those chosen in the table, or all of
   them, which shows what following the recommendation would have lost and saved.
   Before measuring, the widget says how much CPU time it expects. *CPU limit per
   algorithm* stops the slow ones; *Rows, at most* samples large data.

   **Energy and CO₂**

   - *Computer*: gives the power of one busy core. Choose *Another value* to write your own.
   - *Electricity of*: gives the CO₂ per kWh of a country (Ember, 2025). It can also be
     written by hand.
   - *Overhead (PUE)*: 1 on a personal computer; in a data centre, what cooling and the
     rest of the building add.

   Changing them recomputes the figures without training again.

   **To bear in mind**

   - Energy and CO₂ are **estimates** with the formula of Green Algorithms, not the
     reading of a meter (see :ref:`methods`).
   - They are those of the whole cross-validation of each algorithm: training it 5, 10
     or 15 times, depending on the number of rows. Measuring properly spends a little
     more, because times are measured apart from accuracy.
   - While other programs are using the computer, the widget waits or repeats the
     measurement. If the times are still doubtful, it says so.
   - It only measures the algorithms of the add-on, because only for them is there a
     prediction to compare with. To evaluate any other learner, use Test & Score.

   **Add the result to a base** stores what was measured in one of your knowledge
   bases, so that your next model learns from it. The rows of the data are not stored.

.. container:: lang-es

   **¿Qué cuestan de verdad los algoritmos, y qué se ahorra al no probarlos todos?**
   Entrena los elegidos y mide su acierto, tiempo y memoria; con ellos estima la energía
   y el CO₂.

   .. image:: ../images/greenevaluation_es.png
      :alt: Green Evaluation: el resumen, la tabla y el gráfico de la energía de cada algoritmo

   **Entradas**: **Data** (una tabla con un objetivo) y **Recommendation** (opcional, de
   :ref:`algorithm recommender`; sin ella, el widget pregunta al modelo en uso).

   **Salidas**: **Results Table** (una fila por algoritmo) y **Best Learner**, el de
   mejor acierto de los medidos.

   *Best Learner* es un algoritmo sin entrenar, y Predictions necesita un modelo ya
   entrenado. Para predecir con él, ponga en medio **Calibrated Learner**, con sus datos
   conectados y las opciones *No calibration* y *No threshold optimization*; su salida
   **Model** va a Predictions.

   Al abrirlo, todo son predicciones (≈). No se entrena nada hasta pulsar **Medir**.

   **Algoritmos que se entrenan**: los tres recomendados, los elegidos en la tabla o
   todos, para ver qué se habría perdido y ahorrado siguiendo la recomendación. Antes de
   medir, el widget dice cuánto tiempo de CPU espera. *Límite de CPU por algoritmo* corta
   los lentos; *Filas, como mucho* toma una muestra de los datos grandes.

   **Energía y CO₂**

   - *Ordenador*: da la potencia de un núcleo ocupado. Elija *Otro valor* para
     escribir la suya.
   - *Electricidad de*: da el CO₂ por kWh de un país (Ember, 2025). También se puede
     escribir a mano.
   - *Sobrecoste (PUE)*: 1 en un ordenador personal; en un centro de datos, lo que añaden
     la refrigeración y el resto del edificio.

   Al cambiarlos se recalculan las cifras sin volver a entrenar.

   **Conviene saber**

   - La energía y el CO₂ son **estimaciones** con la fórmula de Green Algorithms, no la
     lectura de un contador (véase :ref:`methods`).
   - Son los de la validación cruzada completa de cada algoritmo: entrenarlo 5, 10 o 15
     veces, según el número de filas. Medir bien gasta algo más, porque los tiempos se
     miden aparte del acierto.
   - Si otros programas están usando el ordenador, el widget espera o repite la medida. Si
     aun así los tiempos son dudosos, lo dice.
   - Solo mide los algoritmos del add-on, porque solo para ellos hay una predicción con
     que comparar. Para evaluar cualquier otro, use Test & Score.

   **Añadir el resultado a una base** guarda lo medido en una de sus bases de
   conocimiento, para que su próximo modelo aprenda de ello. Las filas de los datos no se
   guardan.
