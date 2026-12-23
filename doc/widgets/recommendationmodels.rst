.. _recommendation models:

Recommendation Models
=====================

.. container:: lang-en

   **Which recommendation model do I use, and is it any good?** Trains models with your
   knowledge bases, tests them, and keeps them all with their versions.

   .. image:: ../images/recommendationmodels_en.png
      :alt: Recommendation Models: the table of models and their comparison

   **Inputs**: **Knowledge Base** (optional, as many as you like, from
   :ref:`knowledge base`).

   **Outputs**: **Model**, the one chosen in the table, for :ref:`algorithm recommender`
   and :ref:`meta-features`.

   **Train.** Connect bases or tick them in the list; if there are several, they are
   joined. Choose whether to save the result as a new model or as a new version of one
   you already have, and press **Train**. It takes a few seconds.

   **The test.** Every model is tested on datasets whose family it has not seen, and
   compared with what would be achieved without a model:

   - *First recommended* against *Always* the same algorithm.
   - *Best of the three* against *Always the same three*.
   - *One at random*, to have the scale.

   The **verdict** takes chance into account: *Better than always the same* only appears
   if the improvement is clear. That of the first one alone depends more on how the
   datasets are split, so it needs a wider margin; without it, the widget only calls it
   likely. If the model does worse, the widget says so: do not use it.

   Training twice with the same base can give slightly different figures, because the
   datasets are split at random for the test. **Test it five times** repeats it with other
   splits: the figures depend less on chance, and it takes five times longer.

   **Versions.** **Use this one** (or a double click) makes a version the one the other
   widgets use if no other is connected to them. It is a good idea to connect the model
   in workflows that must always give the same result. You can go back to an earlier
   version whenever you like. The built-in model cannot be deleted.

   **Comparing.** Choose up to four in the table. Each one was tested with the datasets of
   its own bases, so two models can only be compared directly if they come from the same
   ones: look at how each one does against its grey bar.

   **Export…** and **Import…** exchange models as ``.greenmodel`` files, without any data
   of the datasets.

.. container:: lang-es

   **¿Qué modelo de recomendación uso, y es bueno?** Entrena modelos con sus bases de
   conocimiento, los prueba y los guarda todos con sus versiones.

   .. image:: ../images/recommendationmodels_es.png
      :alt: Recommendation Models: la tabla de modelos y su comparación

   **Entradas**: **Knowledge Base** (opcional, tantas como quiera, de
   :ref:`knowledge base`).

   **Salidas**: **Model**, el elegido en la tabla, para :ref:`algorithm recommender` y
   :ref:`meta-features`.

   **Entrenar.** Conecte bases o márquelas en la lista; si son varias, se unen. Elija si el
   resultado se guarda como un modelo nuevo o como una versión nueva de uno que ya tenga, y
   pulse **Entrenar**. Tarda unos segundos.

   **La prueba.** Cada modelo se prueba con conjuntos cuya familia no ha visto, y se compara
   con lo que se lograría sin modelo:

   - *El primero recomendado* frente a *Siempre* el mismo algoritmo.
   - *El mejor de los tres* frente a *Siempre los mismos tres*.
   - *Uno al azar*, para tener la escala.

   El **veredicto** tiene en cuenta el azar: *Mejor que siempre lo mismo* solo aparece si la
   mejora es clara. La del primero solo depende más de cómo se repartan los conjuntos, así
   que se le exige más margen; si no lo tiene, el widget solo la llama probable. Si el modelo
   va peor, el widget lo dice: no lo use.

   Entrenar dos veces con la misma base puede dar cifras algo distintas, porque los
   conjuntos se reparten al azar para la prueba. **Probarlo cinco veces** la repite con
   otros repartos: las cifras dependen menos del azar, y tarda cinco veces más.

   **Versiones.** **Usar este** (o un doble clic) hace que una versión sea la que usan los
   demás widgets si no tienen otro modelo conectado. En los workflows que deban dar siempre
   el mismo resultado conviene conectar el modelo. Se puede volver a una versión anterior
   cuando se quiera. El modelo de fábrica no se puede borrar.

   **Comparar.** Elija hasta cuatro en la tabla. Cada uno se probó con los conjuntos de sus
   propias bases, así que dos modelos solo se pueden comparar directamente si salen de las
   mismas: mire cómo queda cada uno frente a su barra gris.

   **Exportar…** e **Importar…** intercambian modelos como archivos ``.greenmodel``, sin
   ningún dato de los conjuntos.
