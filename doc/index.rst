orange_gualbe_green
===================

.. container:: lang-en

   **Green Computing** add-on for Orange Data Mining: it recommends which
   learning algorithms to try on a dataset **before training any of them**, and
   tells what they cost in time, energy and CO₂. Trying three algorithms
   instead of all of them saves about half of the computing time.

   .. image:: images/workflow.svg
      :alt: Typical workflow

   - **Algorithm Recommender** says which three algorithms to try, and what to
     expect from each one.
   - **Green Evaluation** trains them, measures their accuracy, time and memory,
     and estimates their energy and CO₂.
   - **Meta-Features** describes a dataset with numbers and places it among the
     known ones.
   - **Dataset Catalog**, **Knowledge Base** and **Recommendation Models** build
     your own recommendation models with the datasets you choose.

   It works from the first minute: it includes a recommendation model trained
   with 387 public datasets. Every widget has a language selector (English /
   Español) in its status bar; this help follows it, and also has its own
   buttons at the top of each page.

   To start with a ready-made case, open **Help → Example Workflows** in the
   menu of Orange: the examples of this add-on start with “Green Computing”.

.. container:: lang-es

   Add-on **Green Computing** para Orange Data Mining: recomienda qué algoritmos
   de aprendizaje probar con unos datos **antes de entrenar ninguno**, y dice lo
   que cuestan en tiempo, energía y CO₂. Probar tres algoritmos en vez de todos
   ahorra alrededor de la mitad del tiempo de cálculo.

   .. image:: images/workflow.svg
      :alt: Workflow típico

   - **Algorithm Recommender** dice qué tres algoritmos conviene probar y qué se
     puede esperar de cada uno.
   - **Green Evaluation** los entrena, mide su acierto, tiempo y memoria, y estima
     su energía y su CO₂.
   - **Meta-Features** describe un conjunto de datos con números y lo sitúa entre
     los conocidos.
   - **Dataset Catalog**, **Knowledge Base** y **Recommendation Models** sirven
     para crear modelos de recomendación propios con los conjuntos que se elijan.

   Funciona desde el primer momento: trae un modelo de recomendación entrenado
   con 387 conjuntos públicos. Cada widget tiene un selector de idioma (English /
   Español) en su barra de estado; esta ayuda lo sigue, y además tiene sus propios
   botones arriba de cada página.

   Para empezar con un caso resuelto, abra **Help → Example Workflows** en el menú
   de Orange: los ejemplos de este add-on empiezan por «Green Computing».

.. toctree::
   :maxdepth: 1
   :caption: Guide / Guía

   getting_started
   methods

.. toctree::
   :maxdepth: 1
   :caption: Widgets

   widgets/algorithmrecommender
   widgets/greenevaluation
   widgets/metafeatures
   widgets/datasetcatalog
   widgets/knowledgebase
   widgets/recommendationmodels

.. toctree::
   :maxdepth: 1
   :caption: Reference / Referencia

   api
   licencia
