.. _knowledge base:

Knowledge Base
==============

.. container:: lang-en

   **What does the add-on learn from?** From knowledge bases: how accurate and how fast
   each algorithm was on each dataset. Here you look at the built-in one and create,
   extend and join your own.

   .. image:: ../images/knowledgebase_en.png
      :alt: Knowledge Base: the datasets of the built-in base

   **Inputs**: **Datasets** (from :ref:`dataset catalog`) and **Data** (tables with one
   target, as many as you like).

   **Outputs**: **Knowledge Base**, for :ref:`recommendation models`; **Datasets Table**
   (one row per dataset, with its meta-features) and **Results Table** (one row per
   dataset and algorithm).

   **Bases.** The built-in one cannot be changed: press **Copy…** to extend a copy, or
   **New…** to start from scratch. *More* lets you rename, join, import, export and
   delete them. Imported files are checked before being used.

   **Measure** runs every algorithm on the connected datasets that are not yet in the
   base. First come the times, with few processes and waiting for the computer to be
   quiet, and then the accuracy, with several processes at once. It may take from minutes
   to hours. **Stop** loses nothing: next time it goes on from there. For the times to be
   good, use the computer as little as possible meanwhile.

   - *CPU limit per algorithm*: for the whole cross-validation on a dataset. An algorithm
     that exceeds it is recorded as too slow.
   - *Rows, at most*: larger datasets are sampled. Results with another value of this
     limit are kept apart, because they cannot be compared.
   - *Try again what failed*: for example, with a higher limit.

   **Views**

   - *Datasets*: what has been measured, and the best algorithm of each one.
   - *Algorithms*: their average loss, how often they are almost the best (they lose 0.01
     or less), their time and their failures.
   - *Diversity*: rows and features of each dataset. A base with gaps recommends worse
     there.
   - *Near copies*: datasets that share most of their columns.

   .. image:: ../images/knowledgebase_algorithms_en.png
      :alt: The Algorithms tab: loss, time and failures of each algorithm

   **Families.** Datasets about the same thing (versions, samples, several targets of
   the same data) must share a family. When a model is tested, the whole family is left
   out: if they were split, the model would be examined on what it has already seen.
   Families are assigned by name when measuring; review them with **Change family…** and
   the *Near copies* tab.

   A model needs at least 20 datasets of a task, from 5 families. With so few it will
   hardly do better than always using the same algorithm: hundreds are better.

.. container:: lang-es

   **¿De qué aprende el add-on?** De las bases de conocimiento: lo que acertó y lo que
   tardó cada algoritmo con cada conjunto. Aquí se examina la de fábrica y se crean,
   amplían y unen las propias.

   .. image:: ../images/knowledgebase_es.png
      :alt: Knowledge Base: los conjuntos de la base de fábrica

   **Entradas**: **Datasets** (de :ref:`dataset catalog`) y **Data** (tablas con un
   objetivo, tantas como quiera).

   **Salidas**: **Knowledge Base**, para :ref:`recommendation models`; **Datasets Table**
   (una fila por conjunto, con sus meta-características) y **Results Table** (una fila por
   conjunto y algoritmo).

   **Bases.** La de fábrica no se puede cambiar: pulse **Copiar…** para ampliar una copia,
   o **Nueva…** para empezar de cero. En *Más* se pueden renombrar, unir, importar,
   exportar y borrar. Los archivos importados se comprueban antes de usarlos.

   **Medir** ejecuta todos los algoritmos con los conjuntos conectados que aún no estén en
   la base. Primero van los tiempos, con pocos procesos y esperando a que el ordenador esté
   tranquilo, y luego el acierto, con varios procesos a la vez. Puede tardar de minutos a
   horas. **Parar** no pierde nada: la próxima vez sigue desde ahí. Para que los tiempos
   salgan bien, use el ordenador lo menos posible mientras tanto.

   - *Límite de CPU por algoritmo*: para toda la validación cruzada con un conjunto. El
     algoritmo que lo supera se anota como demasiado lento.
   - *Filas, como mucho*: de los conjuntos mayores se toma una muestra. Los resultados con
     otro valor de este límite se guardan aparte, porque no se pueden comparar.
   - *Volver a probar lo que falló*: por ejemplo, con un límite mayor.

   **Vistas**

   - *Conjuntos*: lo que se ha medido y el mejor algoritmo de cada uno.
   - *Algoritmos*: su pérdida media, cuántas veces son casi el mejor (pierden 0,01 o menos),
     su tiempo y sus fallos.
   - *Diversidad*: filas y atributos de cada conjunto. Una base con huecos recomienda peor
     en ellos.
   - *Casi copias*: conjuntos que comparten la mayoría de sus columnas.

   .. image:: ../images/knowledgebase_algorithms_es.png
      :alt: La pestaña «Algoritmos»: pérdida, tiempo y fallos de cada algoritmo

   **Familias.** Los conjuntos sobre lo mismo (versiones, muestras, varios objetivos de los
   mismos datos) deben compartir familia. Al probar un modelo se deja fuera la familia
   entera: si estuvieran separados, se examinaría al modelo de lo que ya ha visto. Las
   familias se asignan por el nombre al medir; repáselas con **Cambiar de familia…** y la
   pestaña *Casi copias*.

   Un modelo necesita al menos 20 conjuntos de una tarea, de 5 familias. Con tan pocos,
   difícilmente irá mejor que usar siempre el mismo algoritmo: son preferibles cientos.
