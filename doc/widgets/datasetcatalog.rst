.. _dataset catalog:

Dataset Catalog
===============

.. container:: lang-en

   **Where do I find datasets?** Searches public repositories, or a folder of your
   computer, and downloads the chosen ones: to work with them, or to measure them in
   :ref:`knowledge base`.

   .. image:: ../images/datasetcatalog_en.png
      :alt: Dataset Catalog: the filter, the table of datasets, the map of sizes and the details of the chosen one

   **Outputs**: **Data**, the first of the chosen datasets that is already on the
   computer, as a table; and **Datasets**, all the chosen ones, for Knowledge Base.
   Knowledge Base downloads by itself those that are missing.

   **Sources**

   - *Recommended*: the 387 datasets of the built-in base, reviewed one by one. Seeing
     the list does not use the network.
   - *OpenML*: thousands of datasets of all kinds and qualities. *Collection* keeps
     those of well-known benchmarks.
   - *PMLB*: datasets prepared to compare algorithms.
   - *UCI*: the classic repository; only those served as a single table.
   - *A folder*: CSV, TSV, TAB, ARFF and XLSX files. If the file does not say which
     column is the target, the last one is used.

   **Get the list** asks the source for its datasets, and **Download** fetches the
   chosen ones. This widget uses the network at no other moment. The list and
   the files are kept, so they are not downloaded again.

   UCI gives its datasets one by one: they appear in the table as they arrive, in about 15
   seconds, and you can already choose among them. If the server stops answering, or
   you press **Stop**, what has arrived stays, and **Get the rest** asks only for what is
   missing.

   **Choosing.** Filter by name, task, size or licence, and choose with
   Ctrl or Shift, or **Choose all shown**. The map shows how varied the choice is: the
   more varied the sizes, the more a model learns. What the filter hides stays chosen.

   - *Only one of each family* hides versions and samples of the same data, which teach
     a model the same thing.
   - *Licence*: green if it is open, orange if you should read its page, red if it has
     restrictions. Each dataset has its own licence: respecting it is up to you.
   - *Largest download* skips the larger ones.

   Below the map are the details of the chosen dataset. Once it is downloaded, they include
   its description, if the source gives one.

.. container:: lang-es

   **¿Dónde encuentro conjuntos de datos?** Busca en repositorios públicos, o en una
   carpeta del ordenador, y descarga los elegidos: para trabajar con ellos o para
   medirlos en :ref:`knowledge base`.

   .. image:: ../images/datasetcatalog_es.png
      :alt: Dataset Catalog: el filtro, la tabla de conjuntos, el mapa de tamaños y los detalles del elegido

   **Salidas**: **Data**, el primero de los elegidos que ya esté en el ordenador, como
   tabla; y **Datasets**, todos los elegidos, para Knowledge Base, que descarga por su
   cuenta los que falten.

   **Fuentes**

   - *Recomendados*: los 387 conjuntos de la base de fábrica, revisados uno a uno. Ver la
     lista no usa la red.
   - *OpenML*: miles de conjuntos de todo tipo y calidad. *Colección* deja los de algunas
     comparativas conocidas.
   - *PMLB*: conjuntos preparados para comparar algoritmos.
   - *UCI*: el repositorio clásico; solo los que se sirven como una única tabla.
   - *Una carpeta*: archivos CSV, TSV, TAB, ARFF y XLSX. Si el archivo no dice qué columna
     es el objetivo, se usa la última.

   **Pedir la lista** consulta a la fuente sus conjuntos y **Descargar** trae los elegidos.
   Este widget no usa la red en ningún otro momento. La lista y los archivos se guardan, así
   que no se vuelven a descargar.

   UCI da sus conjuntos uno a uno: aparecen en la tabla según llegan, en unos 15 segundos,
   y ya se puede elegir entre ellos. Si el servidor deja de contestar, o si pulsa **Parar**,
   queda lo recibido, y **Pedir las que faltan** pregunta solo por el resto.

   **Elegir.** Filtre por nombre, tarea, tamaño o licencia, y elija con Ctrl o
   Mayúsculas, o con **Elegir todos los que se ven**. El mapa enseña lo variada que es la
   elección: cuanto más variados los tamaños, más aprende un modelo. Lo que el filtro
   esconde sigue elegido.

   - *Solo uno de cada familia* esconde las versiones y muestras de los mismos datos, que
     enseñan lo mismo a un modelo.
   - *Licencia*: verde si es abierta, naranja si conviene leer su página, roja si tiene
     restricciones. Cada conjunto tiene la suya: respetarla corre de su cuenta.
   - *Descarga máxima* se salta los más grandes.

   Debajo del mapa están los detalles del conjunto elegido. Una vez descargado, incluyen
   su descripción, si la fuente la da.
