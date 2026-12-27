# Cambios

Cada versión se publica a la vez en GitHub (release `vX.Y.Z`) y en
[PyPI](https://pypi.org/project/orange-gualbe-green/).

## 0.3.0 (2026-12-27)

- Nuevo: el manual de usuario se abre desde Orange, en **Help → Add-on User Manuals → Green
  Computing**. En ese submenú aparecen los manuales de todos los add-ons `orange_gualbe` instalados
  que ya incluyan esta novedad.
- La página del add-on en GitHub y en PyPI tiene las mismas secciones que la de los demás add-ons
  `orange_gualbe`, en inglés y en español. Cómo usarlo desde Python está en la ayuda (F1) y en el
  apéndice B del manual.
- El manual se publica en PDF y en la web; ya no en Word.
- Los seis widgets no cambian: ni las recomendaciones, ni las bases y modelos guardados.

## 0.2.0 (2026-12-23)

- Nuevo: cuatro workflows de ejemplo en **Help → Example Workflows**, con datos que ya trae Orange y
  notas en inglés y en español:
  1. qué tres algoritmos conviene probar, sin entrenar ninguno, con **Algorithm Recommender**;
  2. si unos datos se parecen a los conocidos, con **Meta-Features**;
  3. medir acierto, tiempo, energía y CO₂ con **Green Evaluation**, y comprobar el mejor con filas
     apartadas;
  4. un modelo de recomendación con datos propios, con **Dataset Catalog**, **Knowledge Base** y
     **Recommendation Models**.

  Al abrirlos no se entrena, no se descarga y no se guarda nada: eso ocurre al pulsar los botones que
  indican las notas.
- Corregido: **Dataset Catalog** enseñaba como descripción de muchos conjuntos de PMLB un texto de
  relleno, «None yet. See our contributing guide…». Ahora dice que la fuente no da ninguna
  descripción, también en los ya descargados y en los de OpenML y UCI que la traen vacía.
- El manual de usuario se ha puesto al día, con un apartado sobre los ejemplos, y tiene una nueva
  [versión web](https://gualbe.github.io/orange_gualbe_green/), con buscador y con la ayuda completa de cada widget.

## 0.1.2 (2026-12-23)

- Corregido: la ayuda y el esquema de los widgets unían **Green Evaluation** y **Algorithm Recommender**
  directamente con Predictions, y Orange no lo permite: Predictions necesita un modelo ya entrenado. Ahora
  explican cómo hacerlo, con Calibrated Learner en medio. Los widgets no cambian.

## 0.1.1 (2026-12-23)

- Lo que se dice del modelo de fábrica en clasificación, más preciso en la ayuda, el README y los
  widgets: la mejora de los tres recomendados juntos está clara; la del primero solo es probable, pero
  queda en el límite de lo que se puede demostrar. Las cifras y las recomendaciones no cambian.
- **Recommendation Models**: para dar por clara la mejora del primero solo, y que baste para el
  veredicto «Mejor que siempre lo mismo», se exige más margen que antes.
- **Algorithm Recommender**: los textos del panel izquierdo ya no salen cortados por la derecha, y la tabla
  deja ver entera su última columna.

## 0.1.0 (2026-12-23)

Primera versión. Seis widgets, con interfaz y ayuda en inglés y español:

- **Algorithm Recommender**: tres algoritmos que se complementan, con su pérdida esperada, su
  intervalo, su tiempo y su riesgo de fallo, sin entrenar ninguno.
- **Green Evaluation**: acierto, tiempo y memoria medidos; energía y CO₂ estimados; ahorro frente a
  probarlos todos.
- **Meta-Features**: descripción de un conjunto y su sitio entre los conocidos.
- **Dataset Catalog**: búsqueda y descarga de OpenML, PMLB, UCI o una carpeta. Los conjuntos de UCI
  aparecen según llegan; si el servidor deja de contestar, queda lo recibido y después se pide solo
  el resto.
- **Knowledge Base**: bases de conocimiento propias; medición que se puede parar y reanudar.
- **Recommendation Models**: entrenamiento, prueba y versiones de los modelos.

Motor (`orange_gualbe_green.api`), que también se puede usar sin interfaz:

- Meta-características propias, invariantes a la escala y con coste acotado.
- 12 algoritmos de clasificación y 11 de regresión, como Learner de Orange.
- Experimentos en subprocesos aislados y reanudables, con límites de tiempo y memoria. Los
  tiempos se miden aparte, vigilando la carga de otros programas.
- Bases de conocimiento (SQLite) y modelos de recomendación con versiones, sin pickle.
- Recomendación validada por familias, con incertidumbre y aviso de datos poco corrientes.
- Base de conocimiento de fábrica con 387 conjuntos públicos (4.661 validaciones completas) y un modelo
  entrenado con ella. En clasificación pierde menos que usar siempre el mismo algoritmo (0,030
  frente a 0,036 de MCC) y su trío, menos que los tres mejores fijos (0,011 frente a 0,014). En
  regresión no hay una diferencia clara con las referencias.
- Conectores para OpenML, PMLB, UCI, carpetas y tablas de Orange.
- Estimación documentada de energía y CO₂.
