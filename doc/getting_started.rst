.. _getting started:

Getting started / Primeros pasos
================================

.. container:: lang-en

   **Which algorithm do I use with my data?**

   1. Connect **File** (or any table with a target) to **Algorithm Recommender**.
      In less than a second it names three algorithms.
   2. Connect its three *Learner* outputs to **Test & Score**, as with any other
      learner, and keep the best. That is the way to use the recommendation: the
      three complement each other, and the best of them is usually very close to
      the best of all.
   3. If you want to know what they cost, connect the *Recommendation* output and
      the data to **Green Evaluation** and press **Measure**.

   **How do I get a better recommendation model?**

   The built-in model learned from public datasets of all kinds. If yours are
   always of the same kind (clinical data, sensors, sales…), a model that has
   also learned from datasets like them may do better.

   1. In **Knowledge Base**, press **Copy…** to start from a copy of the built-in
      base, or **New…** to start from scratch.
   2. Connect to it the datasets to add: your own tables (*Data* input, as many as
      you like) or those chosen in **Dataset Catalog**. Press **Measure**. It can
      take minutes or hours; you can stop and go on another day.
   3. Connect the base to **Recommendation Models**, give the model a name and
      press **Train**. It takes a few seconds, and the widget tells you whether
      the new model is any better than always using the same algorithms.
   4. If you like it, press **Use this one**: from then on, the other widgets use
      it.

   Datasets that are related to each other must share a *family* (see
   :ref:`knowledge base`): otherwise the test of the model would be too
   optimistic.

   **What uses the network, and when**

   Only **Dataset Catalog**, when you press **Get the list** or **Download**, and
   **Knowledge Base**, when you press **Measure** with chosen datasets that have
   not been downloaded yet. They only visit OpenML, PMLB (GitHub) and the UCI
   repository, to ask for those lists and datasets. Your own datasets, bases and
   models stay on your computer, in Orange's data folder. Updating Orange or the add-on does
   not delete them.

.. container:: lang-es

   **¿Qué algoritmo uso con mis datos?**

   1. Conecte **File** (o cualquier tabla con un objetivo) a **Algorithm
      Recommender**. En menos de un segundo propone tres algoritmos.
   2. Conecte sus tres salidas *Learner* a **Test & Score**, como cualquier otro
      algoritmo, y quédese con el mejor. Así es como conviene usar la
      recomendación: los tres se complementan, y el mejor de ellos suele quedar
      muy cerca del mejor de todos.
   3. Si quiere saber lo que cuestan, conecte la salida *Recommendation* y los
      datos a **Green Evaluation** y pulse **Medir**.

   **¿Cómo consigo un modelo de recomendación mejor?**

   El modelo de fábrica ha aprendido de conjuntos públicos de todo tipo. Si los
   suyos son siempre de la misma clase (datos clínicos, sensores, ventas…), puede
   ir mejor un modelo que también haya aprendido de conjuntos así.

   1. En **Knowledge Base**, pulse **Copiar…** para partir de una copia de la base
      de fábrica, o **Nueva…** para empezar de cero.
   2. Conéctele los conjuntos que quiera añadir: tablas propias (entrada *Data*,
      tantas como quiera) o los elegidos en **Dataset Catalog**. Pulse **Medir**.
      Puede tardar minutos u horas; se puede parar y seguir otro día.
   3. Conecte la base a **Recommendation Models**, dé un nombre al modelo y pulse
      **Entrenar**. Tarda unos segundos, y el widget dice si el modelo nuevo es
      mejor que usar siempre los mismos algoritmos.
   4. Si le convence, pulse **Usar este**: desde ese momento lo usan los demás
      widgets.

   Los conjuntos emparentados deben compartir *familia* (véase
   :ref:`knowledge base`): si no, la prueba del modelo sería demasiado optimista.

   **Qué usa la red, y cuándo**

   Solo **Dataset Catalog**, al pulsar **Pedir la lista** o **Descargar**, y
   **Knowledge Base**, al pulsar **Medir** con conjuntos elegidos que aún no se han
   descargado. Únicamente visitan OpenML, PMLB (GitHub) y el repositorio UCI, para
   pedir esas listas y conjuntos. Sus propios conjuntos, bases y modelos se quedan
   en su ordenador, en la carpeta de datos de Orange. Actualizar Orange o el add-on no
   los borra.
