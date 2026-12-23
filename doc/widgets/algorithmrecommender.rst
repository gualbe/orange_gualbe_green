.. _algorithm recommender:

Algorithm Recommender
=====================

.. container:: lang-en

   **Which algorithms are worth trying with these data?** It answers in less than a
   second, without training any of them.

   .. image:: ../images/algorithmrecommender_en.png
      :alt: Algorithm Recommender: the three recommended algorithms, the table with all of them and the plot of accuracy and time

   **Inputs**: **Data** (a table with one target) and **Model** (optional, from
   :ref:`recommendation models`; without it, the model in use).

   **Outputs**: **First Learner**, **Second Learner** and **Third Learner**, ready for
   Test & Score; **Recommendation**, for :ref:`green evaluation`; and
   **Ranking**, a table with every algorithm and its estimates.

   **How to use it.** Connect the three learners to Test & Score and keep the best.
   They complement each other: when one does badly, another tends to do well. The cards
   at the top show the three; in the table they carry a star.

   **The table**

   - *Expected loss*: how much worse than the best algorithm for these data. The mark
     is the estimate, and the band holds 8 out of 10 similar datasets. A wide band
     means that it depends a lot on the dataset.
   - *Time*: CPU time of one training, on this computer.
   - *Risk of failure*: that it takes too long, runs out of memory or gives an error.
   - *Evidence*: how many similar datasets support the estimate.

   **Options**

   - *Measure of accuracy*: MCC, balanced accuracy, AUC or accuracy in classification;
     R², RMSE or MAE in regression.
   - *Accuracy – Saving time*: how much time counts. All the way to the left, only
     accuracy counts. The three and the order change at once.
   - *Learners to send*: the three recommended, or those you choose in the ranking
     (the first three).

   **Accuracy and time** draws each algorithm by its cost and its loss. The dashed line
   joins those that no other beats in both things. **Similar datasets** lists the known
   datasets that count most in this recommendation, and their best algorithm.

   **What to expect** says how good the model was with datasets it had not seen. For
   the built-in model, see :ref:`methods`. If the data are unlike any known dataset, a
   warning asks for caution.

.. container:: lang-es

   **¿Qué algoritmos merece la pena probar con estos datos?** Responde en menos de un
   segundo, sin entrenar ninguno.

   .. image:: ../images/algorithmrecommender_es.png
      :alt: Algorithm Recommender: los tres algoritmos recomendados, la tabla con todos y el gráfico de acierto y tiempo

   **Entradas**: **Data** (una tabla con un objetivo) y **Model** (opcional, de
   :ref:`recommendation models`; sin él, el modelo en uso).

   **Salidas**: **First Learner**, **Second Learner** y **Third Learner**, listos para
   Test & Score; **Recommendation**, para :ref:`green evaluation`; y
   **Ranking**, una tabla con todos los algoritmos y sus estimaciones.

   **Cómo usarlo.** Conecte los tres algoritmos a Test & Score y quédese con el mejor.
   Se complementan: cuando uno va mal, otro suele ir bien. Las tarjetas de arriba
   enseñan los tres; en la tabla llevan una estrella.

   **La tabla**

   - *Pérdida esperada*: cuánto peor que el mejor algoritmo para estos datos. La marca
     es la estimación, y la banda abarca 8 de cada 10 conjuntos parecidos. Una banda
     ancha indica que depende mucho del conjunto.
   - *Tiempo*: tiempo de CPU de un entrenamiento, en este ordenador.
   - *Riesgo de fallo*: que tarde demasiado, se quede sin memoria o dé un error.
   - *Respaldo*: cuántos conjuntos parecidos sostienen la estimación.

   **Opciones**

   - *Medida del acierto*: MCC, exactitud equilibrada, AUC o exactitud en
     clasificación; R², RMSE o MAE en regresión.
   - *Acierto – Ahorro de tiempo*: cuánto cuenta el tiempo. Del todo a la izquierda,
     solo cuenta el acierto. Los tres y el orden cambian al momento.
   - *Algoritmos que se envían*: los tres recomendados, o los que elija en la tabla (los
     tres primeros).

   **Acierto y tiempo** dibuja cada algoritmo según lo que cuesta y lo que pierde. La
   línea discontinua une los que ningún otro supera en las dos cosas. **Conjuntos
   parecidos** lista los conjuntos conocidos que más cuentan en esta recomendación, con
   su mejor algoritmo.

   **Qué se puede esperar** dice lo bueno que fue el modelo con conjuntos que no había
   visto. Para el modelo de fábrica, véase :ref:`methods`. Si los datos no se parecen a
   ningún conjunto conocido, un aviso pide cautela.
