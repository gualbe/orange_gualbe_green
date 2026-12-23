.. _meta-features:

Meta-Features
=============

.. container:: lang-en

   **What is this dataset like, compared with others?** Describes it with the numbers
   the recommendation uses, and places it among the datasets the model knows.

   .. image:: ../images/metafeatures_en.png
      :alt: Meta-Features: the numbers that describe a dataset and its place among the known ones

   **Inputs**: **Data** (a table with one target) and **Model** (optional, from
   :ref:`recommendation models`; without it, the model in use).

   **Outputs**: **Meta-Features**, a table with one row and one column per
   meta-feature. Join several with Concatenate to compare your own datasets.

   **The table** groups them by size, features, structure, target and relation with the
   target. The bar shows the place of the dataset among the known ones: the wide band
   holds 90 % of them, the dark one the central half, and the mark is this dataset, in
   red if it is out of range. *Higher than* is the share of known datasets with a lower
   value.

   **The map** draws the known datasets in two dimensions (principal components of the
   meta-features), with this one as a star. Those close together are alike, although two
   dimensions only show part of the differences: the axis says how much.

   *More unusual than … of them* sums it up: a high figure means that the model has seen few
   datasets like this one, and that its recommendations deserve caution.

   **Include quick models** also trains four very simple models on a small sample. It is
   the slowest part, and the built-in model does not need it.

   Cost is bounded: at most 5,000 rows and 256 features are looked at, chosen at random
   if there are more.

.. container:: lang-es

   **¿Cómo es este conjunto, comparado con otros?** Lo describe con los números que usa la
   recomendación y lo sitúa entre los conjuntos que conoce el modelo.

   .. image:: ../images/metafeatures_es.png
      :alt: Meta-Features: los números que describen un conjunto y su sitio entre los conocidos

   **Entradas**: **Data** (una tabla con un objetivo) y **Model** (opcional, de
   :ref:`recommendation models`; sin él, el modelo en uso).

   **Salidas**: **Meta-Features**, una tabla con una fila y una columna por
   meta-característica. Una varias con Concatenate para comparar sus propios conjuntos.

   **La tabla** las agrupa por tamaño, atributos, estructura, objetivo y relación con el
   objetivo. La barra enseña el sitio del conjunto entre los conocidos: la banda ancha
   abarca el 90 %, la oscura la mitad central, y la marca es este conjunto, en rojo si se
   sale. *Más alto que* es la parte de los conjuntos conocidos con un valor menor.

   **El mapa** dibuja los conjuntos conocidos en dos dimensiones (componentes principales
   de las meta-características), con este como una estrella. Los que están cerca se
   parecen, aunque dos dimensiones solo enseñan parte de las diferencias: el eje dice
   cuánta.

   *Más raro que el … de ellos* lo resume: una cifra alta indica que el modelo ha visto
   pocos conjuntos como este y que sus recomendaciones merecen cautela.

   **Incluir modelos rápidos** entrena además cuatro modelos muy sencillos con una muestra
   pequeña. Es la parte más lenta, y el modelo de fábrica no la necesita.

   El coste está acotado: se miran como mucho 5.000 filas y 256 atributos, elegidos al
   azar si hay más.
